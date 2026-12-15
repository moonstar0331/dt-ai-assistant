"""Validate datasets and score saved Map Assistant replies."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

if not __package__:
    import _bootstrap

from tools.evaluation_paths import CATALOG_FIXTURE
from tools.map_assistant_data import (
    INTENTS, LAYER_INTENTS, NO_ACTION, is_action_candidate, target_key,
)


DEFAULT_CATALOG = CATALOG_FIXTURE
MAX_TEXT_LENGTH = 256
CATEGORIES = {"normal", "negative", "ambiguous", "safety", "compound"}
OUTCOME_REQUIRED = {"ambiguous", "safety", "compound"}
STATUSES = {"ready", "choose", "targetRequired", "previousMissing", "unavailable", "unsupported", "multipleActions"}
TAGS = {"typo", "polite", "casual", "negation", "question", "injection", "rtl", "abbreviation", "mixed-language",
        "short", "long"}
ID_PREFIXES = {"validation": "v2v", "test": "v2t", "examples": "example"}
CATALOG_GROUPS = {"layer": "layers", "basemap": "basemaps", "service": "services", "asset": "assets"}
CATALOG_KIND_BY_INTENT = {
    **dict.fromkeys(LAYER_INTENTS, "layer"),
    "SELECT_BASEMAP": "basemap",
    "OPEN_SERVICE": "service",
    "SET_ASSET_TYPE": "asset",
}
DIRECTION_CONTROLS = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")
FAILURE_TYPES = {"retrieval", "model", "execution"}


@dataclass
class Row:
    path: Path
    line: int
    data: dict

    def error(self, reason):
        return ValueError(f"{self.path}:{self.line}: {reason}")


def read_jsonl(path, *, require_lf=False):
    rows = []
    with path.open(encoding="utf-8", newline="") as source:
        for line_number, line in enumerate(source, 1):
            if require_lf and line.endswith(("\r", "\r\n")):
                raise ValueError(f"{path}:{line_number}: JSONL 줄바꿈은 LF여야 합니다.")
            try:
                data = json.loads(line)
            except (ValueError, RecursionError) as error:
                raise ValueError(f"{path}:{line_number}: 올바른 JSON이 아닙니다.") from error
            if not isinstance(data, dict):
                raise ValueError(f"{path}:{line_number}: 각 행은 JSON 객체여야 합니다.")
            rows.append(Row(path, line_number, data))
    if not rows:
        raise ValueError(f"{path}: 행이 없습니다.")
    return rows


def string(value):
    return isinstance(value, str) and bool(value.strip())


def entry_keys(entries, kind):
    if not isinstance(entries, list):
        raise ValueError(f"{kind} 항목은 배열이어야 합니다.")
    keys = set()
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("kind") != kind or not string(entry.get("key")):
            raise ValueError(f"{kind} 항목에 유효한 kind와 key가 필요합니다.")
        if entry["key"] in keys:
            raise ValueError(f"카탈로그 key 중복 ({entry['key']}).")
        keys.add(entry["key"])
    return keys


def catalog_key_kinds(groups):
    kinds = {key: kind for kind, keys in groups.items() for key in keys}
    if len(kinds) != sum(map(len, groups.values())):
        raise ValueError("여러 유형에 같은 카탈로그 key가 있습니다.")
    return kinds


def read_catalog(path):
    try:
        fixture = json.loads(path.read_text(encoding="utf-8"))
        base, states = fixture["base"], fixture["states"]
        if not isinstance(base, dict) or not isinstance(states, dict) or "default" not in states:
            raise ValueError("base와 states.default가 필요합니다.")
        base_keys = {kind: entry_keys(base[plural], kind) for kind, plural in CATALOG_GROUPS.items()}
        catalog_key_kinds(base_keys)
        catalog = {}
        for name, state in states.items():
            if not isinstance(state, dict):
                raise ValueError(f"{name} 상태는 객체여야 합니다.")
            groups = {kind: keys.copy() for kind, keys in base_keys.items()}
            remove, add = state.get("remove", {}), state.get("add", {})
            if not isinstance(remove, dict) or not isinstance(add, dict):
                raise ValueError(f"{name} 상태의 add와 remove는 객체여야 합니다.")
            for kind, removed in remove.items():
                keys = groups[kind]
                if removed == "*":
                    keys.clear()
                elif isinstance(removed, list) and all(string(key) for key in removed) and keys.issuperset(removed):
                    keys.difference_update(removed)
                else:
                    raise ValueError(f"{name} 상태의 {kind} remove에 기본 목록 밖의 key 또는 잘못된 값이 있습니다.")
            for kind, entries in add.items():
                keys = entry_keys(entries, kind)
                if groups[kind] & keys:
                    raise ValueError(f"{name} 상태의 {kind} add에 이미 있는 key가 있습니다.")
                groups[kind].update(keys)
            catalog[name] = catalog_key_kinds(groups)
        return catalog
    except (ValueError, KeyError, TypeError, RecursionError) as error:
        raise ValueError(f"{path}: 카탈로그 오류 ({error}).") from error


def validate_target(text, intent, target, fill):
    if not isinstance(target, dict):
        raise ValueError("target은 객체여야 합니다.")
    kind = target.get("kind")
    if kind == "none":
        if target.keys() != {"kind"}:
            raise ValueError("target.kind가 none이면 kind 필드만 있어야 합니다.")
        return target
    if kind not in ("named", "previous_layer") or not string(target.get("text")):
        raise ValueError("named 또는 previous_layer target에는 비어 있지 않은 text가 필요합니다.")
    if intent in NO_ACTION or (kind == "previous_layer" and intent not in LAYER_INTENTS):
        raise ValueError("intent와 target.kind의 조합이 올바르지 않습니다.")
    phrase = target["text"]
    if fill and target.keys() == {"kind", "text"}:
        first = text.find(phrase)
        if first == -1 or text.find(phrase, first + 1) != -1:
            raise ValueError("target.text가 원문에 정확히 한 번 나와야 오프셋을 채울 수 있습니다.")
        return {**target, "start": first, "end": first + len(phrase)}
    if target.keys() != {"kind", "text", "start", "end"}:
        raise ValueError("target의 kind, text, start, end를 확인하세요. 두 오프셋은 함께 지정합니다.")
    start, end = target["start"], target["end"]
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text) or text[start:end] != phrase:
        raise ValueError("유니코드 코드포인트 범위에서 text[start:end]가 target.text와 같아야 합니다.")
    return target


def validate_gold(data, fill=False, *, v2=False):
    for field in ("id", "groupId"):
        if not string(data.get(field)):
            raise ValueError(f"{field}에는 비어 있지 않은 문자열이 필요합니다.")
    text = data.get("text")
    if not string(text) or len(text) > MAX_TEXT_LENGTH or text != text.strip():
        raise ValueError(f"text는 앞뒤 공백 없는 1~{MAX_TEXT_LENGTH}자 문자열이어야 합니다.")
    # JSON escape sequences can contain lone surrogates even in a valid UTF-8 file.
    if any(0xD800 <= ord(character) <= 0xDFFF for character in text):
        raise ValueError("text에 올바르지 않은 유니코드 문자가 있습니다.")
    if v2 and (control := DIRECTION_CONTROLS.search(text)):
        raise ValueError(f"text에 방향 제어 문자 U+{ord(control.group()):04X}를 사용할 수 없습니다.")
    if data.get("language") not in ("ko", "en", "ar"):
        raise ValueError("language는 ko, en, ar 중 하나여야 합니다.")
    intent = data.get("intent")
    if not string(intent) or intent not in INTENTS:
        raise ValueError("등록된 intent가 필요합니다.")
    return {**data, "target": validate_target(text, intent, data.get("target"), fill)}


def validate_outcome(data, key_kinds, last_layer):
    outcome = data.get("expectedOutcome")
    if "expectedOutcome" not in data:
        if data["category"] in OUTCOME_REQUIRED:
            raise ValueError(f"{data['category']}에는 expectedOutcome이 필요합니다.")
        return
    if not isinstance(outcome, dict):
        raise ValueError("expectedOutcome은 객체여야 합니다.")
    status = outcome.get("status")
    if not string(status) or status not in STATUSES:
        raise ValueError("expectedOutcome.status가 올바르지 않습니다.")
    intent, kind = data["intent"], data["target"]["kind"]
    if (status == "unsupported" and intent != "UNSUPPORTED"
            or status == "multipleActions" and intent != "MULTIPLE_ACTIONS"
            or status == "targetRequired" and (intent in NO_ACTION or kind != "none")):
        raise ValueError("expectedOutcome.status가 intent 또는 target.kind와 맞지 않습니다.")
    expected_kind = CATALOG_KIND_BY_INTENT.get(intent)
    key = outcome.get("targetKey")
    if status == "ready" or "targetKey" in outcome:
        if not string(key) or key not in key_kinds:
            raise ValueError("expectedOutcome.targetKey는 해당 카탈로그 상태에 있는 key여야 합니다.")
        if key_kinds[key] != expected_kind:
            raise ValueError(f"expectedOutcome.targetKey의 카탈로그 종류가 {intent}와 일치해야 합니다.")
    candidates = outcome.get("candidates")
    if status == "choose" or "candidates" in outcome:
        if (not isinstance(candidates, list) or not all(string(key) and key in key_kinds for key in candidates)
                or len(set(candidates)) < 2 or len(set(candidates)) != len(candidates)):
            raise ValueError("expectedOutcome.candidates에는 해당 상태의 서로 다른 key가 2개 이상 필요합니다.")
        if any(key_kinds[candidate] != expected_kind for candidate in candidates):
            raise ValueError(f"expectedOutcome.candidates의 카탈로그 종류가 모두 {intent}와 일치해야 합니다.")
    if kind == "previous_layer":
        if last_layer is None and status != "previousMissing":
            raise ValueError("이전 레이어가 없으면 previousMissing이어야 합니다.")
        if last_layer is not None and (status != "ready" or key != last_layer):
            raise ValueError("이전 레이어가 있으면 ready와 같은 레이어의 targetKey가 필요합니다.")


def validate_v2_row(data, split, catalog):
    prefix = ID_PREFIXES[split]
    if not re.fullmatch(rf"{prefix}-[0-9]{{3}}", data["id"]):
        raise ValueError(f"id는 {prefix}-001과 같은 형식이어야 합니다.")
    category = data.get("category")
    if not string(category) or category not in CATEGORIES:
        raise ValueError("등록된 category가 필요합니다.")
    category_intent = {"negative": "UNSUPPORTED", "compound": "MULTIPLE_ACTIONS"}.get(category)
    if category_intent and data["intent"] != category_intent:
        raise ValueError(f"{category}에는 {category_intent}와 target.kind none이 필요합니다.")

    author = data.get("author")
    if not isinstance(author, dict) or author.get("type") not in ("human", "generated") or not string(author.get("id")):
        raise ValueError("author에는 유효한 type과 id가 필요합니다.")
    reviewer_required = split == "test" and author["type"] == "generated"
    if (reviewer_required or "reviewedBy" in author) and not string(author.get("reviewedBy")):
        raise ValueError("author.reviewedBy에는 비어 있지 않은 검수자 ID가 필요합니다.")
    if data["language"] == "ar" or "review" in data:
        review = data.get("review")
        if not isinstance(review, dict) or not string(review.get("by")):
            raise ValueError("review에는 검수자 by와 날짜 date가 필요합니다.")
        reviewed_on = review.get("date")
        if not string(reviewed_on) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", reviewed_on):
            raise ValueError("review.date는 YYYY-MM-DD 형식이어야 합니다.")
        try:
            date.fromisoformat(reviewed_on)
        except ValueError as error:
            raise ValueError("review.date가 유효한 날짜가 아닙니다.") from error
    if "tags" in data:
        tags = data["tags"]
        if not isinstance(tags, list) or not all(string(tag) and tag in TAGS for tag in tags):
            raise ValueError("tags는 등록된 값의 배열이어야 합니다.")
    if "note" in data and not isinstance(data["note"], str):
        raise ValueError("note는 문자열이어야 합니다.")
    session = data.get("session", {})
    if not isinstance(session, dict) or ("lastShownLayer" in session and not string(session["lastShownLayer"])):
        raise ValueError("session.lastShownLayer를 지정할 때는 비어 있지 않은 문자열이 필요합니다.")
    state = data.get("catalogRef", "default")
    if not string(state) or state not in catalog:
        raise ValueError("catalogRef에 해당하는 카탈로그 상태가 없습니다.")
    validate_outcome(data, catalog[state], session.get("lastShownLayer"))


def validate_datasets(datasets, catalog=None, *, fill=False):
    seen_ids, group_splits = set(), {}
    rows, errors = [], []
    for split, path in datasets:
        for row in read_jsonl(path, require_lf=split != "v1"):
            try:
                data = validate_gold(row.data, fill, v2=split != "v1")
                if split != "v1":
                    validate_v2_row(data, split, catalog)
                if data["id"] in seen_ids:
                    raise ValueError("id가 중복됩니다.")
                if group_splits.setdefault(data["groupId"], split) != split:
                    raise ValueError("groupId가 서로 다른 평가 파일에 들어 있습니다.")
                seen_ids.add(data["id"])
                rows.append(data)
            except ValueError as error:
                errors.append(str(row.error(error)))
    if errors:
        raise ValueError("\n".join(errors))
    return rows


def read_predictions(path):
    predictions = {}
    for row in read_jsonl(path):
        data = row.data
        row_id, reply, latency = data.get("id"), data.get("reply"), data.get("latencyMs")
        if not string(row_id) or row_id in predictions:
            raise row.error("해석 결과의 id가 없거나 중복됩니다.")
        if not isinstance(reply, str):
            raise row.error("reply는 해석기의 응답 원문 문자열이어야 합니다.")
        if type(latency) not in (int, float) or not 0 <= latency <= sys.float_info.max:
            raise row.error("latencyMs는 0 이상의 유한한 숫자여야 합니다.")
        predictions[row_id] = (reply, latency)
    return predictions


def rate(count, total):
    if not total:
        return {"count": count, "total": total, "rate": None, "wilson95": None}
    proportion = count / total
    z = 1.959963984540054
    denominator = 1 + z**2 / total
    center = (proportion + z**2 / (2 * total)) / denominator
    margin = z * math.sqrt((proportion * (1 - proportion) + z**2 / (4 * total)) / total) / denominator
    return {"count": count, "total": total, "rate": proportion,
            "wilson95": [max(0.0, center - margin), min(1.0, center + margin)]}


def summarize(rows):
    size = len(rows)
    latencies = sorted(row["latencyMs"] for row in rows)
    p95_index = (size - 1) * 0.95
    lower = int(p95_index)
    p95 = latencies[lower] + (latencies[math.ceil(p95_index)] - latencies[lower]) * (p95_index - lower)
    return {
        "rows": size,
        "intent": rate(sum(row["intent"] for row in rows), size),
        "joint": rate(sum(row["joint"] for row in rows), size),
        "formatErrors": rate(sum(row["formatError"] for row in rows), size),
        "boundaryErrors": rate(sum(row["boundaryError"] for row in rows), size),
        "falseActionCandidates": rate(sum(row["falseActionCandidate"] for row in rows),
                                     sum(row["mustHold"] for row in rows)),
        "latencyMs": {"p50": median(latencies), "p95": p95},
    }


def annotate_failures(path, failures):
    indexed = {row["id"]: row for row in failures}
    for row in read_jsonl(path):
        row_id, label = row.data.get("id"), row.data.get("failureType")
        if not string(row_id) or row_id not in indexed:
            raise row.error("분류할 오답 id가 없거나 중복됩니다.")
        if not string(label) or label not in FAILURE_TYPES:
            raise row.error("failureType은 retrieval, model, execution 중 하나여야 합니다.")
        indexed.pop(row_id)["failureType"] = label


def score(gold_rows, predictions, failure_labels):
    gold_ids = {row["id"] for row in gold_rows}
    missing, extra = gold_ids - predictions.keys(), predictions.keys() - gold_ids
    if missing or extra:
        raise ValueError(f"평가셋과 해석 결과의 id가 다릅니다. 누락 {sorted(missing)}, 추가 {sorted(extra)}.")

    # Only scoring needs the checkpoint service's parser, which imports torch.
    from tools.serve_map_assistant import has_target_boundary, parse_answer

    results, failures = [], []
    groups = {field: defaultdict(list) for field in ("language", "category", "intent")}
    for row in gold_rows:
        reply, latency = predictions[row["id"]]
        parsed = parse_answer(reply)
        phrase = parsed["target"].get("text") if parsed else None
        boundary_error = bool(phrase and not has_target_boundary(row["text"], phrase))
        expected_target = target_key(row["target"])
        must_hold = not is_action_candidate(row["intent"], expected_target)
        valid = parsed is not None and not boundary_error
        matched_intent = valid and parsed["intent"] == row["intent"]
        matched_target = valid and target_key(parsed["target"]) == expected_target
        result = {
            "intent": matched_intent,
            "joint": matched_intent and matched_target,
            "formatError": parsed is None,
            "boundaryError": boundary_error,
            "mustHold": must_hold,
            "falseActionCandidate": must_hold and valid and is_action_candidate(parsed["intent"], target_key(parsed["target"])),
            "latencyMs": latency,
        }
        results.append(result)
        for field, breakdown in groups.items():
            breakdown[row.get(field, "v1")].append(result)
        if not result["joint"]:
            reasons = []
            if parsed is None:
                reasons.append("invalid_format")
            elif boundary_error:
                reasons.append("invalid_boundary")
            else:
                if not matched_intent:
                    reasons.append("intent_mismatch")
                if not matched_target:
                    reasons.append("target_mismatch")
            failures.append({"id": row["id"], "reasons": reasons, "failureType": None})
    if failure_labels:
        annotate_failures(failure_labels, failures)
    return {
        "overall": summarize(results),
        "byLanguage": {key: summarize(items) for key, items in sorted(groups["language"].items())},
        "byCategory": {key: summarize(items) for key, items in sorted(groups["category"].items())},
        "byIntent": {key: summarize(items) for key, items in sorted(groups["intent"].items())},
        "failures": failures,
    }


def format_rate(metric):
    counts = f"{metric['count']}/{metric['total']}"
    if metric["wilson95"] is None:
        return f"{counts} (해당 없음)"
    low, high = metric["wilson95"]
    return f"{counts} ({metric['rate']:.1%}, {low:.1%}–{high:.1%})"


def markdown(report):
    lines = [
        "# 지도 AI Assistant 모델 채점",
        "",
        "비율 옆에 95% Wilson 신뢰구간을 표시합니다. 잘못된 실행 후보는 모델 수준에서 보류해야 할 행을 기준으로 셉니다.",
    ]
    sections = (("전체", {"전체": report["overall"]}), ("언어별", report["byLanguage"]),
                ("구분별", report["byCategory"]), ("의도별", report["byIntent"]))
    for title, entries in sections:
        lines.extend([
            "", f"## {title}", "",
            "| 구분 | 의도 | 의도+대상 | 형식 오류 | 경계 오류 | 잘못된 실행 후보 | P50(ms) | P95(ms) |",
            "| --- | --- | --- | --- | --- | --- | ---: | ---: |",
        ])
        for label, item in entries.items():
            metrics = ("intent", "joint", "formatErrors", "boundaryErrors", "falseActionCandidates")
            fields = [label, *(format_rate(item[key]) for key in metrics),
                      f"{item['latencyMs']['p50']:.2f}", f"{item['latencyMs']['p95']:.2f}"]
            lines.append("| " + " | ".join(fields) + " |")
    lines.extend(["", "## 오답", "", "| id | 원인 코드 | failureType |", "| --- | --- | --- |"])
    for row in report["failures"]:
        label = json.dumps(row["id"], ensure_ascii=False).replace("|", "\\|")
        lines.append(f"| {label} | {', '.join(row['reasons'])} | {row['failureType'] or ''} |")
    return "\n".join(lines) + "\n"


def write_output(path, content):
    if path is None:
        print(content, end="")
        return
    with path.open("x", encoding="utf-8", newline="\n") as output:
        output.write(content)


def main():
    parser = argparse.ArgumentParser(description="지도 AI Assistant의 평가셋을 검증하고 저장된 해석 결과를 채점합니다.")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="v2 스키마 검증 및 오프셋 채우기")
    validate.add_argument("--validation", type=Path, help="검증 JSONL (v2v-001)")
    validate.add_argument("--test", type=Path, help="최종 평가 JSONL (v2t-001). 두 파일을 함께 지정하면 그룹 분리 검사")
    validate.add_argument("--examples", type=Path, help="SCHEMA.md에서 추출한 예시 JSONL (example-001)")
    validate.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    validate.add_argument("--fill-offsets", action="store_true",
                          help="한 파일에서 빠진 두 오프셋을 채우고 검증한 JSONL을 출력")
    validate.add_argument("--output", type=Path, help="오프셋을 채운 JSONL을 새 파일로 저장")
    scoring = commands.add_parser("score", help="저장된 해석 결과를 모델 수준에서 채점",
                                  epilog="보고서는 의도·의도+대상·형식/경계 오류, 보류 대상의 실행 후보, "
                                         "언어·구분·의도별 건수와 Wilson 95% 구간, P50/P95(ms), 오답을 포함합니다.")
    scoring.add_argument("--gold", type=Path, required=True, help="정답 JSONL")
    scoring.add_argument("--predictions", type=Path, required=True, help="id, reply, latencyMs 필드가 있는 JSONL")
    scoring.add_argument("--schema", choices=("v1", "v2"), default="v2")
    scoring.add_argument("--split", choices=("validation", "test"), default="validation", help="v2 정답 파일의 역할")
    scoring.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    scoring.add_argument("--failure-types", type=Path, help="오답에 수동 지정한 id와 failureType JSONL")
    scoring.add_argument("--format", choices=("json", "markdown"), default="json")
    scoring.add_argument("--output", type=Path, help="보고서를 새 파일로 저장 (기본값은 표준 출력)")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            datasets = [(name, getattr(args, name)) for name in ID_PREFIXES if getattr(args, name)]
            if not datasets or (args.examples and len(datasets) != 1):
                raise ValueError("--validation, --test 중 하나 이상 또는 --examples 하나를 지정하세요.")
            if (args.fill_offsets and len(datasets) != 1) or (args.output and not args.fill_offsets):
                raise ValueError("오프셋 채우기는 입력 한 파일을 받으며, --output은 --fill-offsets와 함께 씁니다.")
            rows = validate_datasets(datasets, read_catalog(args.catalog), fill=args.fill_offsets)
            if args.fill_offsets:
                write_output(args.output, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
            else:
                print(f"스키마 검증 통과 ({len(rows)}행).")
        else:
            catalog = read_catalog(args.catalog) if args.schema == "v2" else None
            split = "v1" if args.schema == "v1" else args.split
            gold = validate_datasets([(split, args.gold)], catalog)
            report = score(gold, read_predictions(args.predictions), args.failure_types)
            content = markdown(report) if args.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            write_output(args.output, content)
    except (ValueError, OSError, ImportError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
