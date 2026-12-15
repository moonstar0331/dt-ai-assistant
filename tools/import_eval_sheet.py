"""Convert a multilingual evaluation CSV to the v2 JSONL format."""

import argparse
import csv
from datetime import date
import json
from pathlib import Path
import sys

if not __package__:
    import _bootstrap

from tools.score_map_assistant import (
    DEFAULT_CATALOG, ID_PREFIXES, read_catalog, validate_gold, validate_target, validate_v2_row, write_output,
)


LANGUAGES = ("ko", "en", "ar")
COLUMNS = {
    "category", "ko", "en", "ar", "intent", "target_key", "catalog_ref", "outcome",
    "candidates", "last_shown", "phrase_ko", "phrase_en", "phrase_ar", "tags", "note",
}


def catalog_names(path):
    fixture = json.loads(path.read_text(encoding="utf-8"))
    base = {item["key"]: item["names"] for entries in fixture["base"].values() for item in entries}
    additions = {
        state: {item["key"]: item["names"] for entries in changes.get("add", {}).values() for item in entries}
        for state, changes in fixture["states"].items()
    }
    return base, additions


def pipe_values(cell):
    return [part.strip() for part in cell.split("|")] if cell.strip() else []


def csv_rows(path, errors):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        try:
            header = next(reader, [])
        except csv.Error as error:
            raise ValueError(f"{path}:1: CSV 머리글 오류 ({error}).") from error
        if len(header) != len(COLUMNS) or set(header) != COLUMNS:
            raise ValueError(f"{path}:1: 열 이름이 양식과 일치해야 합니다. "
                             f"누락 {sorted(COLUMNS - set(header))}, 추가 {sorted(set(header) - COLUMNS)}. "
                             "열 이름은 중복될 수 없습니다.")
        while True:
            line = reader.line_num + 1
            try:
                cells = next(reader)
            except StopIteration:
                break
            except csv.Error as error:
                errors.append(f"{path}:{line}: CSV 형식 오류 ({error}).")
                continue
            if not cells:
                continue
            if len(cells) != len(header):
                errors.append(f"{path}:{line}: 열이 {len(header)}개여야 합니다(현재 {len(cells)}개).")
                continue
            yield line, dict(zip(header, cells))


def resolve_target(text, intent, key, phrase, choosing, candidates, names_by_key, language):
    if key == "PREV":
        if not phrase:
            raise ValueError(f"PREV에는 phrase_{language}를 적으세요.")
        return {"kind": "previous_layer", "text": phrase}
    if key and key not in names_by_key:
        raise ValueError(f"target_key {key}의 이름을 카탈로그에서 찾을 수 없습니다.")
    if not key and not choosing:
        if phrase:
            raise ValueError(f"phrase_{language}를 쓰려면 target_key도 적으세요.")
        return {"kind": "none"}
    if phrase:
        return {"kind": "named", "text": phrase}

    if key:
        names = set(names_by_key[key])
    else:
        candidate_names = [set(names_by_key.get(candidate, ())) for candidate in candidates]
        names = set.intersection(*candidate_names) if candidate_names else set()
    for name in sorted(names, key=lambda name: (-len(name), name)):
        try:
            return validate_target(text, intent, {"kind": "named", "text": name}, fill=True)
        except ValueError:
            continue
    raise ValueError(f"문장에 정확히 한 번 나오는 대상 이름을 찾지 못했습니다. "
                     f"카탈로그 이름으로 바꾸거나 phrase_{language} 열에 적으세요.")


def convert_sheet(args, catalog, base_names, state_names):
    errors, rows = [], []
    author = {"type": args.author_type, "id": args.author_id}
    if args.reviewed_by is not None:
        author["reviewedBy"] = args.reviewed_by
    review = {"by": args.translator_label, "date": date.today().isoformat()}
    for row_number, (line, cells) in enumerate(csv_rows(args.sheet, errors), 1):
        key = cells["target_key"].strip()
        state = cells["catalog_ref"].strip()
        status = cells["outcome"].strip()
        candidates = pipe_values(cells["candidates"])
        last_shown = cells["last_shown"].strip()
        names_by_key = base_names | state_names.get(state or "default", {})
        common = {
            "groupId": f"{args.group_prefix}-{line - 1:03}",
            "category": cells["category"].strip(),
            "intent": cells["intent"].strip(),
            "author": author,
        }
        if state:
            common["catalogRef"] = state
        if status or candidates:
            outcome = {"status": status}
            if status == "ready":
                outcome["targetKey"] = last_shown if key == "PREV" else key
            if candidates:
                outcome["candidates"] = candidates
            common["expectedOutcome"] = outcome
        if last_shown:
            common["session"] = {"lastShownLayer": last_shown}
        if cells["tags"].strip():
            common["tags"] = pipe_values(cells["tags"])
        if cells["note"]:
            common["note"] = cells["note"]
        for index, language in enumerate(LANGUAGES):
            text = cells[language]
            id_number = args.id_start + (row_number - 1) * len(LANGUAGES) + index
            row = {
                **common,
                "id": f"{ID_PREFIXES[args.split]}-{id_number:03}",
                "text": text,
                "language": language,
                "target": {"kind": "none"},
            }
            if language != "ko":
                row["review"] = review
            try:
                # Check the source text before attempting to find a catalog name in it.
                row = validate_gold(row, v2=True)
                row["target"] = resolve_target(text, common["intent"], key, cells[f"phrase_{language}"],
                                               status == "choose", candidates, names_by_key, language)
                row = validate_gold(row, fill=True, v2=True)
                validate_v2_row(row, args.split, catalog)
                rows.append(row)
            except ValueError as error:
                errors.append(f"{args.sheet}:{line} [{language}]: {error}")
    if errors:
        raise ValueError("\n".join(errors))
    if not rows:
        raise ValueError(f"{args.sheet}:2: 변환할 데이터 행이 없습니다.")
    return rows


def main():
    parser = argparse.ArgumentParser(description="한국어·영어·아랍어 작성 시트(UTF-8 CSV)를 v2 평가셋 JSONL로 변환합니다.")
    parser.add_argument("--sheet", type=Path, required=True, help="입력 CSV")
    parser.add_argument("--split", choices=("validation", "test"), required=True)
    parser.add_argument("--author-type", choices=("human", "generated"), required=True)
    parser.add_argument("--author-id", required=True, help="한국어 원문의 작성자 식별자")
    parser.add_argument("--reviewed-by", help="검수자 식별자 (test의 generated 작성자에는 필수)")
    parser.add_argument("--translator-label", required=True, help="번역기 또는 작성 모델 표시(MT:이름, LLM:이름)")
    parser.add_argument("--id-start", type=int, default=1, help="첫 JSONL 행의 ID 번호 (기본값 1)")
    parser.add_argument("--group-prefix", help="그룹 ID 접두어 (기본값은 분할 이름의 첫 글자)")
    parser.add_argument("--output", type=Path, required=True, help="새 JSONL 파일 경로")
    args = parser.parse_args()
    if args.reviewed_by is not None:
        args.reviewed_by = args.reviewed_by.strip()
        if not args.reviewed_by:
            parser.error("--reviewed-by에는 비어 있지 않은 검수자 ID를 적으세요.")
    if args.split == "test" and args.author_type == "generated" and args.reviewed_by is None:
        parser.error("--split test의 generated 작성자에는 --reviewed-by가 필요합니다.")
    args.translator_label = args.translator_label.strip()
    translator_prefix, _, translator_name = args.translator_label.partition(":")
    if translator_prefix not in ("MT", "LLM") or not translator_name.strip():
        parser.error("--translator-label은 MT: 또는 LLM: 뒤에 이름을 적어야 합니다.")
    if args.id_start < 1:
        parser.error("--id-start는 1 이상이어야 합니다.")
    args.group_prefix = args.split[0] if args.group_prefix is None else args.group_prefix.strip()
    if not args.group_prefix:
        parser.error("--group-prefix에는 비어 있지 않은 접두어를 적으세요.")
    try:
        catalog = read_catalog(DEFAULT_CATALOG)
        rows = convert_sheet(args, catalog, *catalog_names(DEFAULT_CATALOG))
        write_output(args.output, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{len(rows)}행을 생성했습니다. {args.output}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
