"""Validate knowledge cards and refresh their registry-owned Markdown blocks."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path, PurePosixPath
import re
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "registry"))
from registry import Registry, valid_date  # noqa: E402

CARDS = ROOT / "knowledge/cards"
REVIEW = ROOT / "knowledge/REVIEW.md"
REGISTRY = ROOT / "registry/features.json"
WORKSPACE = ROOT.parent
FIELDS = {"id", "kind", "title", "service", "related_tools", "reviewed", "reviewed_by", "reviewed_at", "sources"}
CARD_ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
SECTION = re.compile(r"#{1,6} ")
TODO = "TODO(감수):"
START = "<!-- generated:start facts -->"
END = "<!-- generated:end facts -->"
SECTIONS = {
    "ko": ("한국어", "무엇을 알려 주나", "언제 쓰나", "사용 순서", "입력과 제한", "결과 읽기", "한계", "이렇게 물어볼 수 있다"),
    "en": ("English", "What it shows", "When to use it", "How to use it", "Inputs and limits",
           "Reading the result", "Limitations", "Questions you can ask"),
}
# 사람이 쓴 본문 상한(자). 임시값 600/800을 실제 프롬프트 토큰 여유(카드 3장 최대 1,257토큰, 목표 2,800 이하)에 맞춰 올렸다.
LIMITS = {"ko": 700, "en": 1200}
CONDITIONS = {
    "로그인한 사용자의 레이어 목록에 대상이 있어야 한다":
        ("사용 가능한 레이어 목록에 대상이 있어야 한다.", "The layer must be in the available layer list."),
    "레이어에 위치 정보가 있어야 한다":
        ("레이어에 위치 정보가 있어야 한다.", "The layer must have location information."),
    "서비스가 로그인한 사용자의 권한 목록에 있어야 한다":
        ("사용 가능한 서비스 목록에 대상이 있어야 한다.", "The service must be in the available service list."),
    "Asset Analysis 서비스가 열려 있어야 한다":
        ("자산 분석 서비스가 열려 있어야 한다.", "The Asset Analysis panel must be open."),
    "도시(아마나)가 선택되어 있어야 한다(없으면 assetServiceChooseCity)":
        ("도시가 선택되어 있어야 한다.", "A city must be selected."),
    "사용자 도시 범위(effectiveCity)에 해당 도시가 포함되어야 한다":
        ("선택할 수 있는 도시여야 한다.", "The city must be available for selection."),
    "로그인 세션과 현재 지도 Viewer를 사용할 수 있어야 한다.":
        ("현재 지도를 사용할 수 있어야 한다.", "The current map must be available."),
    "현재 열려 있는 권한 있는 Terrain 메뉴에 해당 도구가 등록되어 있어야 한다.":
        ("해당 도구가 제공되는 지형 분석 메뉴가 열려 있어야 한다.",
         "The Terrain panel that provides this tool must be open."),
    "현재 열려 있는 권한 있는 일조 분석 메뉴에 도구가 등록되어 있어야 한다.":
        ("해당 도구가 제공되는 일조 분석 메뉴가 열려 있어야 한다.",
         "The Sunlight Analysis panel that provides this tool must be open."),
    "사용자가 지도에서 분석 영역을 지정하고 시작 시각이 종료 시각보다 빨라야 한다.":
        ("지도에서 분석 영역을 지정하고 시작 시각을 종료 시각보다 이르게 설정해야 한다.",
         "Select the analysis area on the map and set the start time before the end time."),
    "권한 있는 가시권 메뉴가 열려 있고 도구가 등록되어 있어야 한다.":
        ("해당 도구가 제공되는 가시권 메뉴가 열려 있어야 한다.",
         "The Viewshed panel that provides this tool must be open."),
    "권한 있는 스카이라인 메뉴가 열려 있고 도구가 등록되어 있어야 한다.":
        ("해당 도구가 제공되는 스카이라인 메뉴가 열려 있어야 한다.",
         "The Skyline panel that provides this tool must be open."),
    "관측점을 지도에서 먼저 지정해야 한다.":
        ("지도에서 관측점을 먼저 지정해야 한다.", "Set an observer point on the map first."),
    "권한 있는 가시권 또는 스카이라인 메뉴가 열려 있고 도구가 등록되어 있어야 한다.":
        ("해당 도구가 제공되는 가시권 또는 스카이라인 메뉴가 열려 있어야 한다.",
         "The Viewshed or Skyline panel that provides this tool must be open."),
}


@dataclass(frozen=True)
class Card:
    path: Path
    metadata: dict
    questions: tuple[str, ...]
    original: bytes
    rendered: bytes


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("머리글에 중복된 키가 있습니다.")
    return result


def single_line(value):
    return isinstance(value, str) and bool(value.strip()) and value.splitlines() == [value]


def unique_strings(values):
    return (isinstance(values, list) and all(single_line(value) for value in values)
            and len(values) == len(set(values)))


def check_metadata(meta, path, registry, workspace):
    if not isinstance(meta, dict) or meta.keys() != FIELDS:
        raise ValueError("머리글의 필수 필드가 정확히 한 번씩 있어야 합니다.")
    card_id = meta["id"]
    if not isinstance(card_id, str) or not CARD_ID.fullmatch(card_id) or card_id != path.stem:
        raise ValueError("id는 소문자 하이픈 형식이며 파일명과 일치해야 합니다.")
    kind, service = meta["kind"], meta["service"]
    if kind not in ("service", "map", "assistant"):
        raise ValueError("kind는 service, map, assistant 중 하나여야 합니다.")
    if (kind == "service" and not single_line(service)) or (kind != "service" and service is not None):
        raise ValueError("service 카드에는 서비스 이름이 필요하며 다른 카드는 null을 사용합니다.")
    title = meta["title"]
    if not isinstance(title, dict) or title.keys() != SECTIONS.keys() or not all(map(single_line, title.values())):
        raise ValueError("title에 한 줄짜리 한국어·영어 제목이 필요합니다.")
    if type(meta["reviewed"]) is not bool:
        raise ValueError("reviewed에는 true 또는 false가 필요합니다.")
    if meta["reviewed"]:
        if not single_line(meta["reviewed_by"]) or not valid_date(meta["reviewed_at"]):
            raise ValueError("감수한 카드에는 감수자와 유효한 YYYY-MM-DD 날짜가 필요합니다.")
    elif meta["reviewed_by"] is not None or meta["reviewed_at"] is not None:
        raise ValueError("감수 대기 카드의 reviewed_by와 reviewed_at은 null이어야 합니다.")
    if not unique_strings(meta["related_tools"]):
        raise ValueError("related_tools는 중복 없는 도구 이름 목록이어야 합니다.")
    for tool in meta["related_tools"]:
        try:
            registry.get(tool)
        except KeyError:
            raise ValueError(f"레지스트리에 없는 도구 {tool}") from None
    if not unique_strings(meta["sources"]) or not meta["sources"]:
        raise ValueError("sources에는 중복 없는 출처 경로가 하나 이상 필요합니다.")
    for source in meta["sources"]:
        relative = PurePosixPath(source)
        if relative.is_absolute() or ".." in relative.parts or ":" in source or "\\" in source:
            raise ValueError("sources에는 공용 작업 폴더 기준의 상대 경로를 사용합니다.")
        resolved = (workspace / relative).resolve()
        if not resolved.is_relative_to(workspace) or not resolved.is_file():
            raise ValueError(f"출처 파일을 찾을 수 없습니다. {source}")


def format_input(field, language):
    korean = language == "ko"
    kind = field["type"]
    label = {"ko": {"catalogKey": "목록 선택", "enum": "허용값", "number": "숫자", "date": "날짜",
                    "time": "시각", "string": "문자열"},
             "en": {"catalogKey": "catalog choice", "enum": "allowed values", "number": "number", "date": "date",
                    "time": "time", "string": "text"}}[language][kind]
    if kind == "catalogKey":
        limit = {"ko": {"layer": "사용 가능한 레이어", "basemap": "사용 가능한 배경 지도",
                        "service": "사용 가능한 서비스", "city": "선택 가능한 도시"},
                 "en": {"layer": "available layers", "basemap": "available basemaps",
                        "service": "available services", "city": "selectable cities"}}[language][field["catalog"]]
    elif kind == "enum":
        limit = ", ".join(f"`{value}`" for value in field["values"])
    elif kind == "number":
        description = field["description"].casefold()
        if "percent" in description:
            unit = "%"
        elif "degrees" in description:
            unit = "°"
        elif "meters" in description:
            unit = "m"
        else:
            unit = ""
        limit = f"{field['min']}~{field['max']}{unit}"
        if "integer" in description:
            limit += " 정수" if korean else " integers"
        if "half-angle" in description:
            limit += " 반각" if korean else " half-angle"
        if "both width and height" in description:
            limit += ", 가로·세로에 같은 값 적용" if korean else ", used for both width and height"
    elif kind == "date":
        limit = "YYYY-MM-DD"
    elif kind == "time":
        limit = "HH:mm"
        for keyword, ko, en in (("before end", "종료보다 이른 시작", "start before end"),
                                ("after start", "시작보다 늦은 종료", "end after start"),
                                ("Riyadh local time", "리야드 현지 시각", "Riyadh local time")):
            if keyword in field["description"]:
                limit += f", {ko if korean else en}"
    else:
        limit = "빈 값 제외" if korean else "non-empty"
        if length := re.search(r"up to (\d+) characters", field["description"]):
            limit += f", 최대 {length[1]}자" if korean else f", up to {length[1]} characters"
    required = ("필수" if field["required"] else "선택") if korean else (
        "required" if field["required"] else "optional")
    return f"`{field['name']}` ({required}, {label} · {limit})"


def render_facts(registry, tools, language):
    korean = language == "ko"
    lines = []
    for tool in tools:
        feature = registry.get(tool)
        inputs = " / ".join(format_input(field, language) for field in feature["input"])
        if not inputs:
            inputs = "없음" if korean else "none"
        conditions = " ".join(CONDITIONS.get(value, (value, value))[0 if korean else 1]
                              for value in feature["preconditions"])
        if not conditions:
            conditions = "레지스트리에 명시된 조건 없음." if korean else "None listed in the registry."
        input_label, condition_label = ("입력", "사전 조건") if korean else ("Inputs", "Prerequisites")
        lines.append(f"- **{feature['title'][language]}** (`{tool}`)")
        lines.append(f"  - {input_label} · {inputs}")
        lines.append(f"  - {condition_label} · {conditions}")
    return lines or (["- 레지스트리에 연결된 설정 도구가 없는 안내 카드입니다."] if korean else
                     ["- This guidance card has no linked registry tools."])


def read_card(path, registry, workspace):
    original = path.read_bytes()
    raw = original.splitlines(keepends=True)
    lines = [line.decode("utf-8").rstrip("\r\n") for line in raw]
    if not lines or lines[0].removeprefix("\ufeff") != "---" or "---" not in lines[1:]:
        raise ValueError("첫 줄부터 ---로 구분한 JSON 머리글이 필요합니다.")
    boundary = lines.index("---", 1)
    metadata = json.loads("\n".join(lines[1:boundary]), object_pairs_hook=unique_object)
    check_metadata(metadata, path, registry, workspace)

    headings = [(index, line) for index, line in enumerate(lines[boundary + 1:], boundary + 1)
                if SECTION.match(line)]
    expected = [heading for names in SECTIONS.values()
                for heading in [f"## {names[0]}", *(f"### {name}" for name in names[1:])]]
    if [text for _, text in headings] != expected:
        raise ValueError("언어 제목 및 필수 하위 섹션의 이름과 순서를 확인하세요.")
    if any(line.strip() for line in lines[boundary + 1:headings[0][0]]):
        raise ValueError("머리글 뒤에는 언어 섹션부터 시작해야 합니다.")
    positions = [index for index, _ in headings] + [len(lines)]
    replacements = []
    questions = []
    for language_index, (language, names) in enumerate(SECTIONS.items()):
        offset = language_index * len(names)
        if any(line.strip() for line in lines[positions[offset] + 1:positions[offset + 1]]):
            raise ValueError("언어 제목 뒤에는 하위 섹션부터 시작해야 합니다.")
        prose = []
        for index in range(1, len(names)):
            start, end = positions[offset + index:offset + index + 2]
            content = lines[start + 1:end]
            if index == 4:
                if content.count(START) != 1 or content.count(END) != 1 or content.index(START) > content.index(END):
                    raise ValueError(f"{language} 입력과 제한에는 생성 블록 한 개가 필요합니다.")
                first = content.index(START)
                last = content.index(END)
                begin = start + 1 + first
                newline = raw[begin][len(START):]
                generated = [line.encode("utf-8") + newline
                             for line in render_facts(registry, metadata["related_tools"], language)]
                replacements.append((begin + 1, start + 1 + last, generated))
                content = content[:first] + content[last + 1:]
            elif index == 7:
                examples = [line for line in content if line.strip()]
                if not 3 <= len(examples) <= 5 or not all(line.startswith("- ") and line[2:].strip() and TODO not in line
                                                         for line in examples):
                    raise ValueError(f"{language} 질문 표현은 목록으로 세 개에서 다섯 개가 필요합니다.")
                continue
            elif not any(line.strip() for line in content):
                raise ValueError(f"{language} {names[index]} 섹션이 비어 있습니다.")
            prose.extend(content)
        if len("\n".join(prose).strip()) > LIMITS[language]:
            raise ValueError(f"{language} 사람이 쓴 본문이 {LIMITS[language]}자를 넘습니다.")
        for line in prose:
            if TODO in line:
                question = line.partition(TODO)[2].strip()
                if not question:
                    raise ValueError("TODO(감수) 뒤에 확인할 질문이 필요합니다.")
                questions.append(question)
    if lines.count(START) != 2 or lines.count(END) != 2:
        raise ValueError("생성 표시는 각 언어의 입력과 제한에만 한 쌍씩 사용할 수 있습니다.")
    if metadata["reviewed"] and any(TODO in line for line in lines):
        raise ValueError("reviewed: true 카드에 감수 질문이 남아 있습니다.")
    for start, end, generated in reversed(replacements):
        raw[start:end] = generated
    return Card(path, metadata, tuple(questions), original, b"".join(raw))


def review_text(cards):
    todo_count = sum(len(card.questions) for card in cards)
    lines = ["# 지식 카드 감수 목록", "",
             "카드와 레지스트리를 바탕으로 생성한 감수용 문서입니다.", "",
             f"카드 {len(cards)}장 · 감수 질문 {todo_count}개", "",
             "| 카드 | 종류 | reviewed | 출처 수 | 남은 질문 |", "| --- | --- | --- | ---: | ---: |"]
    for card in cards:
        meta = card.metadata
        lines.append(f"| [{meta['id']}](cards/{card.path.name}) | {meta['kind']} | "
                     f"{str(meta['reviewed']).lower()} | {len(meta['sources'])} | {len(card.questions)} |")
    for card in cards:
        if card.questions:
            lines.extend(["", f"## {card.metadata['id']}", "",
                          *(f"- [ ] {question}" for question in card.questions)])
    return "\n".join(lines) + "\n"


def write_atomic(path, payload):
    file = NamedTemporaryFile(suffix=".tmp", dir=path.parent, delete=False)
    temporary = Path(file.name)
    try:
        with file:
            file.write(payload)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None, *, cards_dir=CARDS, review_path=REVIEW, registry_path=REGISTRY, workspace=WORKSPACE):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="레지스트리에서 자동 생성 블록을 갱신합니다.")
    mode.add_argument("--check", action="store_true", help="카드와 자동 생성 블록을 읽기 전용으로 검사합니다.")
    mode.add_argument("--review", action="store_true", help="지식 카드 감수 목록을 생성합니다.")
    args = parser.parse_args(argv)
    try:
        registry = Registry.load(registry_path)
        files = sorted(cards_dir.glob("*.md"))
        if not files:
            raise ValueError("검사할 지식 카드가 없습니다.")
        cards, errors = [], []
        source_root = workspace.resolve()
        for path in files:
            try:
                cards.append(read_card(path, registry, source_root))
            except (ValueError, OSError) as error:
                errors.append(f"{path.name} — {error}")
        if errors:
            raise ValueError("\n".join(errors))
        ids = {card.metadata["id"] for card in cards}
        if len(ids) != len(cards):
            raise ValueError("중복된 카드 ID가 있습니다.")
        stale = [card for card in cards if card.original != card.rendered]
        if args.check and stale:
            raise ValueError("레지스트리와 다른 생성 블록 — " + ", ".join(card.path.name for card in stale))
        if args.write:
            for card in stale:
                write_atomic(card.path, card.rendered)
            print(f"카드 {len(cards)}장 · 갱신 {len(stale)}장")
        elif args.review:
            write_atomic(review_path, review_text(cards).encode("utf-8"))
            print(f"감수 목록 생성 · 카드 {len(cards)}장 · 질문 {sum(len(card.questions) for card in cards)}개")
        else:
            print(f"카드 {len(cards)}장 · 형식과 레지스트리 일치")
    except (KeyError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
