"""Interpret map requests with local rules and write scorer-compatible JSONL."""

import argparse
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
from time import perf_counter_ns
import unicodedata

if not __package__:
    import _bootstrap

from tools.map_assistant_rules import (
    ACTIONS, CATALOG_ALIASES, CLAUSE_BREAKS, CONTEXT, DECLINE, EXPLANATION, INTENT_KINDS,
    KOREAN_PARTICLE, LAYER_TYPES, MATCH_TERMS, OPTIONAL_NAME_TERMS, PREVIOUS, REFERENCE,
)


ARABIC = re.compile("[\u0600-\u06ff]")
HANGUL = re.compile("[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]")
ASCII_WORD = re.compile("[a-zA-Z0-9]")
WORD = re.compile(r"[^\W_]+")
QUOTED = re.compile(r'"[^"]*"|“[^”]*”|«[^»]*»')
ARABIC_EQUIVALENTS = str.maketrans("أإآٱى", "ااااي")


@dataclass(frozen=True)
class Span:
    kind: str
    start: int
    end: int


def normalize(text, *, compact=False):
    chars, positions = [], []
    for index, original in enumerate(text):
        normalized = unicodedata.normalize("NFKC", original).casefold().translate(ARABIC_EQUIVALENTS)
        for char in normalized:
            if char == "ـ" or unicodedata.category(char).startswith("M") or (compact and not char.isalnum()):
                continue
            chars.append(char)
            positions.append(index)
    return "".join(chars), positions


def language_for(text):
    if HANGUL.search(text):
        return "ko"
    return "ar" if ARABIC.search(text) else "en"


def original_span(text, positions, start, end):
    first, last = positions[start], positions[end - 1] + 1
    while last < len(text) and unicodedata.category(text[last]).startswith("M"):
        last += 1
    return first, last


def ascii_boundary(text, start, end):
    return not (ASCII_WORD.fullmatch(text[start:start + 1]) and ASCII_WORD.fullmatch(text[start - 1:start])
                or ASCII_WORD.fullmatch(text[end - 1:end]) and ASCII_WORD.fullmatch(text[end:end + 1]))


def alias_patterns():
    names = {(kind, name) for kind, entries in CATALOG_ALIASES.items()
             for aliases in entries.values() for name in aliases}
    names.update(("layer", name) for name in LAYER_TYPES)
    return [(kind, re.compile(re.escape(normalize(name, compact=True)[0]))) for kind, name in sorted(names)]


ALIASES = alias_patterns()


def canonical_word(word, language):
    if language == "ar":
        if word.startswith("ال") and len(word) >= 5:
            word = word[2:]
        word = word.replace("ة", "ه")
    return MATCH_TERMS.get(language, {}).get(word, word)


def name_variants():
    variants = {}
    for kind, entries in CATALOG_ALIASES.items():
        for aliases in entries.values():
            for name in aliases:
                language = language_for(name)
                terms = tuple(canonical_word(word, language) for word in WORD.findall(normalize(name)[0]))
                forms = variants.setdefault((kind, language), set())
                forms.add(terms)
                if len(terms) > 2:
                    # Brief requests frequently keep the place and the final type only.
                    forms.add((terms[0], terms[-1]))
                if len(terms) > 1:
                    optional = {canonical_word(word, language) for word in OPTIONAL_NAME_TERMS[language]}
                    shorter = tuple(term for term in terms if term not in optional)
                    if shorter:
                        forms.add(shorter)
    return {key: sorted(forms) for key, forms in variants.items()}


NAME_VARIANTS = name_variants()


def hangul_letters(word):
    # Initial and final consonants with the same name represent one letter here.
    return [unicodedata.name(letter, letter).split()[-1] for letter in unicodedata.normalize("NFD", word)]


@lru_cache(maxsize=4096)
def term_similarity(term, name, language):
    if term == name:
        return 1.0
    minimum = 2 if language == "ko" else 3
    if len(term) < minimum or len(name) < minimum:
        return 0.0
    if language != "ar" and name.startswith(term) and len(term) * 2 >= len(name):
        return 0.82
    if language == "ko":
        return SequenceMatcher(None, hangul_letters(term), hangul_letters(name), autojunk=False).ratio()
    return SequenceMatcher(None, term, name, autojunk=False).ratio()


def approximate_target(text, start, end, kind, language):
    normalized, positions = normalize(text[start:end])
    words = list(WORD.finditer(normalized))
    best = None
    for name in NAME_VARIANTS.get((kind, language), []):
        forms = [name]
        if language == "ko" and len(name) > 1:
            forms.append(("".join(name),))
        for form in forms:
            for offset in range(len(words) - len(form) + 1):
                window = words[offset:offset + len(form)]
                spellings = [match.group() for match in window]
                begin, finish = window[0].start(), window[-1].end()
                candidates = [(spellings, begin, finish)]
                if language == "ko":
                    stem = re.sub(KOREAN_PARTICLE, "", spellings[-1])
                    if stem and stem != spellings[-1]:
                        candidates.append((spellings[:-1] + [stem], begin, window[-1].start() + len(stem)))
                if language == "ar" and spellings[0].startswith("ل") and len(spellings[0]) > 3:
                    candidates.append(([spellings[0][1:]] + spellings[1:], begin + 1, finish))
                for candidate, first, last in candidates:
                    terms = [canonical_word(word, language) for word in candidate]
                    scores = [term_similarity(term, expected, language) for term, expected in zip(terms, form)]
                    if min(scores) < 0.74 or sum(scores) / len(scores) < 0.8:
                        continue
                    left, right = original_span(text[start:end], positions, first, last)
                    if not ascii_boundary(text, start + left, start + right):
                        continue
                    # Prefer more matching words, then higher confidence. Ties between
                    # different spans stay unresolved.
                    rank = (len(form), sum(scores) / len(scores))
                    span = Span(kind, start + left, start + right)
                    if best is None or rank > best[0]:
                        best = rank, {span}
                    elif rank == best[0]:
                        best[1].add(span)
    if best and len(best[1]) == 1:
        return next(iter(best[1]))
    return None


def named_spans(text):
    compact, positions = normalize(text, compact=True)
    found = set()
    for kind, pattern in ALIASES:
        for match in pattern.finditer(compact):
            start, end = original_span(text, positions, *match.span())
            if ascii_boundary(text, start, end):
                found.add(Span(kind, start, end))
    ranked = sorted(found, key=lambda span: (-(span.end - span.start), span.start, span.kind))
    widest = []
    for span in ranked:
        if not any(other.start <= span.start and other.end >= span.end for other in widest):
            widest.append(span)
    return widest


def previous_span(text, language):
    normalized, positions = normalize(text)
    match = re.search(PREVIOUS[language], normalized)
    if match is None:
        return None
    start, end = original_span(text, positions, *match.span())
    return Span("layer", start, end) if ascii_boundary(text, start, end) else None


def reply(intent, kind="none", phrase=None):
    target = {"kind": kind}
    if phrase is not None:
        target["text"] = phrase
    return {"intent": intent, "target": target}


def clause_ranges(text, language):
    start = 0
    for match in re.finditer(CLAUSE_BREAKS[language], text, re.IGNORECASE):
        if match.start() > start:
            yield start, match.start()
        start = match.end()
    if start < len(text):
        yield start, len(text)


def choose_intent(text, language, spans):
    normalized = normalize(text)[0]
    actions = {intent for intent, pattern in ACTIONS[language].items() if re.search(pattern, normalized)}
    if not actions:
        return None
    kinds = {span.kind for span in spans}
    context = {kind for kind, pattern in CONTEXT[language].items() if re.search(pattern, normalized)}
    if "HIDE_LAYER" in actions:
        return "HIDE_LAYER"
    if "OPEN_SERVICE" in actions and ("service" in kinds or not kinds):
        return "OPEN_SERVICE"
    if "FLY_TO_LAYER" in actions:
        return "FLY_TO_LAYER"
    if "basemap" in kinds or ("basemap" in context and "SELECT_BASEMAP" in actions):
        return "SELECT_BASEMAP"
    if "layer" not in context and ("asset" in kinds or "asset" in context and "SET_ASSET_TYPE" in actions):
        return "SET_ASSET_TYPE"
    if "OPEN_SERVICE" in actions and "service" in context:
        return "OPEN_SERVICE"
    if "SHOW_LAYER" in actions:
        return "SHOW_LAYER"
    return None


def interpret(text):
    language = language_for(text)
    quotes = [match.span() for match in QUOTED.finditer(text)]
    semantic = QUOTED.sub(lambda match: " " * len(match[0]), text)
    if re.search(DECLINE[language], normalize(semantic)[0]):
        return reply("UNSUPPORTED")
    previous = previous_span(semantic, language)
    if previous:
        semantic = semantic[:previous.start] + " " * (previous.end - previous.start) + semantic[previous.end:]
    spans = named_spans(text)
    commands = []
    for start, end in clause_ranges(semantic, language):
        clause = semantic[start:end]
        clause_spans = [span for span in spans if start <= span.start and span.end <= end]
        unquoted = [span for span in clause_spans
                    if not any(left < span.start and span.end < right for left, right in quotes)]
        targets = unquoted or clause_spans
        intent = choose_intent(clause, language, targets)
        if not intent:
            continue
        normalized = normalize(clause)[0]
        if commands and not targets and re.search(EXPLANATION[language], normalized):
            continue
        if not targets and re.search(REFERENCE[language], normalized):
            kind = INTENT_KINDS[intent]
            targets = [span for span in spans if span.kind == kind and span.end <= start]
            if kind == "layer" and previous and previous.end <= start:
                start = previous.start
        kind = INTENT_KINDS[intent]
        if not any(span.kind == kind for span in targets):
            targets = targets + [span for span in clause_spans if span.kind == kind]
        commands.append((intent, targets, start, end))
    if len(commands) > 1:
        return reply("MULTIPLE_ACTIONS")
    if not commands:
        return reply("UNSUPPORTED")
    intent, targets, start, end = commands[0]
    kind = INTENT_KINDS[intent]
    target = next((span for span in targets if span.kind == kind), None)
    if target:
        return reply(intent, "named", text[target.start:target.end])
    if kind == "layer" and previous and start <= previous.start and previous.end <= end:
        return reply(intent, "previous_layer", text[previous.start:previous.end])
    target = approximate_target(semantic, start, end, kind, language)
    if target:
        return reply(intent, "named", text[target.start:target.end])
    return reply(intent)


def predictions(path):
    rows, seen = [], set()
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            try:
                row = json.loads(line)
                row_id, sentence = row["id"], row["text"]
                if not isinstance(row_id, str) or not row_id.strip() or row_id in seen:
                    raise ValueError("id가 없거나 중복됩니다.")
                if not isinstance(sentence, str) or not sentence.strip():
                    raise ValueError("text가 비어 있습니다.")
            except (ValueError, TypeError, KeyError) as error:
                raise ValueError(f"{path}:{line_number}: {error}") from error
            seen.add(row_id)
            start = perf_counter_ns()
            result = interpret(sentence)
            elapsed_ms = (perf_counter_ns() - start) / 1_000_000
            rows.append({"id": row_id, "reply": json.dumps(result, ensure_ascii=False, separators=(",", ":")),
                         "latencyMs": elapsed_ms})
    if not rows:
        raise ValueError(f"{path}: 입력 행이 없습니다.")
    return rows


def main():
    parser = argparse.ArgumentParser(description="로컬 지도 명령 규칙 기준선의 해석 결과를 JSONL로 출력합니다.")
    parser.add_argument("--input", type=Path, required=True, help="평가셋 JSONL (id, text)")
    parser.add_argument("--output", type=Path, required=True, help="새 예측 JSONL 경로")
    args = parser.parse_args()
    try:
        rows = predictions(args.input)
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            for row in rows:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{len(rows)}행의 해석 결과를 저장했습니다.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
