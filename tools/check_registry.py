"""Validate registry/features.json against registry/SCHEMA.md; optionally check sources with read-only git."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    import _bootstrap

from app.tools.registry import CATALOG_KINDS, ID_PATTERN, INPUT_NAME, LANGUAGES, normalize  # noqa: E402

WORKSPACE = ROOT.parent
STATUSES = {"discovered", "wired", "verified"}
SURFACES = {"map", "asset", "terrain", "sunlight", "visibility", "management"}
SAFETY = {"readOnly"}  # "mutating" is not registered in P4 (design W4-5)
TYPE_FIELDS = {"string": set(), "catalogKey": {"catalog"}, "enum": {"values"}, "number": {"min", "max"},
               "date": set(), "time": set()}
INTENTS = {"SHOW_LAYER", "HIDE_LAYER", "FLY_TO_LAYER", "SELECT_BASEMAP", "OPEN_SERVICE", "SET_ASSET_TYPE"}
REQUIRED = ("id", "status", "surface", "title", "aliases", "arabicReviewed", "input", "result", "preconditions",
            "handler", "sources", "safety")
SECRET_HINTS = ("password", "secret", "token", "apikey", "api_key", "bearer ")


def string_list(value):
    return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)


def valid_input(item):
    if not isinstance(item, dict) or not isinstance(item.get("type"), str):
        return False
    kind = item["type"]
    if kind not in TYPE_FIELDS or set(item) != {"name", "type", "required", "description"} | TYPE_FIELDS[kind]:
        return False
    if not isinstance(item["name"], str) or not INPUT_NAME.fullmatch(item["name"]) \
            or not isinstance(item["required"], bool) or not isinstance(item["description"], str) \
            or not item["description"].strip():
        return False
    if kind == "catalogKey":
        return isinstance(item["catalog"], str) and item["catalog"] in CATALOG_KINDS
    if kind == "enum":
        return string_list(item["values"]) and bool(item["values"]) and len(item["values"]) == len(set(item["values"]))
    if kind == "number":
        low, high = item["min"], item["max"]
        return all(type(value) is int or type(value) is float and math.isfinite(value) for value in (low, high)) and low <= high
    return True


def check_feature(feature, problems):
    name = feature.get("id", "?")

    def fail(message):
        problems.append(f"{name}: {message}")

    for field in REQUIRED:
        if field not in feature:
            fail(f"필수 필드 {field}가 없습니다.")
    if problems and any(p.startswith(f"{name}: 필수") for p in problems):
        return
    if not isinstance(feature["id"], str) or not ID_PATTERN.match(feature["id"]):
        fail("id는 영역.동작 형식이어야 합니다.")
    if feature["status"] not in STATUSES:
        fail(f"status는 {sorted(STATUSES)} 중 하나여야 합니다.")
    if feature["surface"] not in SURFACES:
        fail(f"surface는 {sorted(SURFACES)} 중 하나여야 합니다.")
    if feature["safety"] not in SAFETY:
        fail("safety는 readOnly만 허용됩니다(mutating은 P4에서 등록하지 않음).")
    if not isinstance(feature["arabicReviewed"], bool):
        fail("arabicReviewed는 true/false여야 합니다.")
    if feature.get("intent") is not None and feature["intent"] not in INTENTS:
        fail("intent가 알려진 단일 명령 의도가 아닙니다.")
    for field in ("title", "aliases"):
        if not isinstance(feature[field], dict) or set(feature[field]) != set(LANGUAGES):
            fail(f"{field}는 ko·en·ar 세 언어가 모두 필요합니다.")
            continue
        for language in LANGUAGES:
            value = feature[field][language]
            if field == "title" and not (isinstance(value, str) and value.strip()):
                fail(f"title.{language}가 비어 있습니다.")
            if field == "aliases" and not (string_list(value) and value):
                fail(f"aliases.{language}에 별칭이 하나 이상 필요합니다.")
    if not string_list(feature["preconditions"]):
        fail("preconditions는 문장 목록이어야 합니다.")
    if not string_list(feature["result"]) or not feature["result"]:
        fail("result는 상태 이름 목록이어야 합니다.")
    if not isinstance(feature["input"], list) or len(feature["input"]) > 3:
        fail("input은 인자 0~3개의 목록이어야 합니다.")
    else:
        names = set()
        for item in feature["input"]:
            if not valid_input(item):
                fail(f"input 항목 형식이 잘못됐습니다: {item!r}")
                continue
            if item["name"] in names:
                fail(f"input 이름이 중복됩니다: {item['name']}")
            names.add(item["name"])
    refs = [feature["handler"], *feature["sources"]]
    for ref in refs:
        if not isinstance(ref, dict) or not all(isinstance(ref.get(key), str) and ref[key] for key in ("repo", "ref", "path")):
            fail(f"handler/sources 항목에 repo, ref, path가 필요합니다: {ref!r}")
    if not isinstance(feature["handler"].get("symbol"), str) or not feature["handler"]["symbol"]:
        fail("handler.symbol이 필요합니다.")
    dump = json.dumps(feature, ensure_ascii=False).casefold()
    for hint in SECRET_HINTS:
        if hint in dump:
            fail(f"민감 정보로 보이는 단어({hint})가 있습니다.")


def check_sources(features, problems):
    seen = {}
    for feature in features:
        for ref in [feature["handler"], *feature["sources"]]:
            key = (ref["repo"], ref["ref"], ref["path"])
            if key not in seen:
                if ref["ref"] == "worktree":
                    # Uncommitted work in progress: read the checked-out file directly.
                    file = WORKSPACE / ref["repo"] / ref["path"]
                    seen[key] = file.read_text(encoding="utf-8", errors="replace") if file.is_file() else None
                else:
                    result = subprocess.run(["git", "-C", str(WORKSPACE / ref["repo"]), "show", f"{ref['ref']}:{ref['path']}"],
                                            capture_output=True, text=True, encoding="utf-8", errors="replace")
                    seen[key] = result.stdout if result.returncode == 0 else None
            content = seen[key]
            if content is None:
                problems.append(f"{feature['id']}: 소스를 읽을 수 없습니다 {ref['repo']}@{ref['ref']}:{ref['path']}")
            elif ref.get("symbol") and ref["symbol"] not in content:
                problems.append(f"{feature['id']}: {ref['path']}에 symbol '{ref['symbol']}'이 없습니다.")
    return len(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "registry" / "features.json")
    parser.add_argument("--check-sources", action="store_true", help="git show로 소스 파일과 symbol 존재를 확인한다(읽기 전용)")
    args = parser.parse_args()
    data = json.loads(args.registry.read_text(encoding="utf-8"))
    problems = []
    features = data.get("features", [])
    if data.get("version") != 1 or not features:
        problems.append("version 1과 features 목록이 필요합니다.")
    ids, names, aliases = set(), set(), {}
    for feature in features:
        check_feature(feature, problems)
        if feature.get("id") in ids:
            problems.append(f"{feature['id']}: id가 중복됩니다.")
        ids.add(feature.get("id"))
        title = normalize(feature.get("title", {}).get("ko", ""))
        if title in names:
            problems.append(f"{feature.get('id')}: title.ko가 중복됩니다.")
        names.add(title)
        for language in LANGUAGES:
            for alias in feature.get("aliases", {}).get(language, []):
                owner = aliases.setdefault((language, normalize(alias)), feature.get("id"))
                if owner != feature.get("id"):
                    problems.append(f"{feature.get('id')}: 별칭 '{alias}'가 {owner}와 중복됩니다.")
    sources = check_sources(features, problems) if args.check_sources and not problems else 0
    if problems:
        print("\n".join(problems))
        parser.exit(1, f"레지스트리 검사 실패 ({len(problems)}건)\n")
    by_status = {status: sum(f["status"] == status for f in features) for status in sorted(STATUSES)}
    print(f"레지스트리 검사 통과: 기능 {len(features)}개 {by_status}" + (f", 소스 {sources}개 확인" if args.check_sources else ""))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
