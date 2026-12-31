"""Search the local bilingual knowledge cards with lexical and E5 scores."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from threading import Lock

from app.retrieval.card_format import CARD_ID, CARDS, END, SECTIONS, START, unique_object
from app.llm.embeddings import E5Encoder
from app.retrieval.catalog import CatalogRetriever, combine, ranked

INDEXED_SECTIONS = (1, 2, 7)
HEADINGS = {f"### {names[index]}": (language, index)
            for language, names in SECTIONS.items() for index in INDEXED_SECTIONS}
LANGUAGE_HEADERS = {f"## {names[0]}": language for language, names in SECTIONS.items()}


class CardParseError(ValueError):
    """A card has invalid metadata or missing search sections."""


@dataclass(frozen=True)
class KnowledgeCard:
    id: str
    reviewed: bool
    title: dict[str, str]
    parts: tuple[str, ...]
    examples: tuple[tuple[str, str], ...]

    def search_parts(self, include_examples):
        if include_examples:
            return (*self.parts, *(example for _, example in self.examples))
        return self.parts


def parse_card(path: Path, raw: bytes) -> KnowledgeCard:
    try:
        lines = raw.decode("utf-8-sig").splitlines()
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            raise ValueError("첫 줄에 ---로 구분한 JSON 머리글이 필요합니다.")
        header_end = lines.index("---", 1)
        header = json.loads("\n".join(lines[1:header_end]), object_pairs_hook=unique_object)
        if not isinstance(header, dict):
            raise ValueError("머리글은 JSON 객체여야 합니다.")
        card_id = header.get("id")
        if not isinstance(card_id, str) or not CARD_ID.fullmatch(card_id) or card_id != path.stem:
            raise ValueError("id는 카드 파일명과 같은 소문자 하이픈 형식이어야 합니다.")
        title, reviewed = header.get("title"), header.get("reviewed")
        if (not isinstance(title, dict) or title.keys() != SECTIONS.keys()
                or any(not isinstance(value, str) or not value.strip() for value in title.values())):
            raise ValueError("한국어와 영어 title이 필요합니다.")
        if not isinstance(reviewed, bool):
            raise ValueError("reviewed는 true 또는 false여야 합니다.")

        sections, languages = {}, set()
        language = section = None
        generated = False
        for line in lines[header_end + 1:]:
            line = line.strip()
            if line in (START, END):
                if generated == (line == START):
                    raise ValueError("자동 생성 블록 표지가 짝을 이루어야 합니다.")
                generated = line == START
                continue
            if generated:
                continue
            if line.startswith("## "):
                language, section = LANGUAGE_HEADERS.get(line), None
                if language in languages:
                    raise ValueError("언어 섹션이 중복됩니다.")
                if language:
                    languages.add(language)
            elif line.startswith("### "):
                section = HEADINGS.get(line)
                if section is not None:
                    if section[0] != language or section in sections:
                        raise ValueError(f"검색 섹션의 언어 또는 중복을 확인하세요. {line}")
                    sections[section] = []
            elif line and section is not None:
                if section[1] == 7 and (not line.startswith("- ") or not line[2:].strip()):
                    raise ValueError("질문 표현은 목록 항목이어야 합니다.")
                sections[section].append(line.removeprefix("- "))

        if generated:
            raise ValueError("자동 생성 블록의 닫는 표지가 필요합니다.")
        if any(not sections.get(key) for key in HEADINGS.values()):
            raise ValueError("한국어·영어 설명, 사용 상황, 질문 예시 섹션이 필요합니다.")
        parts = tuple(value for lang in SECTIONS
                      for value in (title[lang].strip(), *sections[lang, 1], *sections[lang, 2]))
        examples = tuple((lang, example) for lang in SECTIONS for example in sections[lang, 7])
        return KnowledgeCard(card_id, reviewed, title, parts, examples)
    except ValueError as error:
        raise CardParseError(f"{path.name} — {error}") from error


def card_payloads(cards_dir: Path):
    if not cards_dir.is_dir():
        raise FileNotFoundError(f"지식 카드 폴더를 찾을 수 없습니다. {cards_dir}")
    return [(path, path.read_bytes()) for path in sorted(cards_dir.glob("*.md"))]


class KnowledgeIndex:
    """Keep a card snapshot in memory, rebuilding it on a file-content change."""

    def __init__(self, cards_dir=CARDS, *, lexical_weight=0.25, include_examples=True,
                 only_reviewed=False, encoder=None):
        if not 0 <= lexical_weight <= 1:
            raise ValueError("lexical_weight는 0 이상 1 이하여야 합니다.")
        self.cards_dir = Path(cards_dir)
        self.lexical_weight = lexical_weight
        self.include_examples = include_examples
        self.only_reviewed = only_reviewed
        self._encoder = encoder
        self._lock = Lock()
        self._signature = None
        self._refresh()

    def _refresh(self):
        source = card_payloads(self.cards_dir)
        signature = tuple((path.name, sha256(raw).digest()) for path, raw in source)
        if signature == self._signature:
            return
        cards = [parse_card(path, raw) for path, raw in source]
        entries = {card.id: card.search_parts(self.include_examples)
                   for card in cards if card.reviewed or not self.only_reviewed}
        lexical = CatalogRetriever(entries, method="lexical") if entries else None
        passages = None
        if entries:
            if self._encoder is None:
                self._encoder = E5Encoder("cpu")
            passages = self._encoder.encode(tuple("\n".join(parts) for parts in entries.values()), "passage: ")
        self._ids = tuple(entries)
        self._lexical = lexical
        self._passages = passages
        self._signature = signature

    @property
    def encoder(self):
        return self._encoder

    def review_status(self):
        """Read card headers without rebuilding embeddings or exposing the searchable text."""
        cards = [parse_card(path, raw) for path, raw in card_payloads(self.cards_dir)]
        return {"reviewed": sum(card.reviewed for card in cards),
                "pending": [{"id": card.id, "title": card.title} for card in cards if not card.reviewed]}

    def search(self, query: str, k: int = 3) -> list[tuple[str, float, dict[str, float]]]:
        """Return (card ID, combined score, lexical/E5/cosine scores) for the top k cards."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("검색어는 빈 문자열일 수 없습니다.")
        if type(k) is not int or k < 0:
            raise ValueError("k는 0 이상의 정수여야 합니다.")
        with self._lock:
            self._refresh()
            if not self._ids or k == 0:
                return []
            lexical = self._lexical.lexical_scores(query)
            cosine = dict(zip(self._ids, (round(value, 6) for value in
                                          self._encoder.scores(query, self._passages)), strict=True))
            total = combine(lexical, cosine, self.lexical_weight)
            return [(key, score, {"lexical": lexical[key], "e5": (cosine[key] + 1) / 2, "cosine": cosine[key]})
                    for key, score in ranked(total)[:k]]
