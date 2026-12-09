"""Validate, lock and verify the P4 evaluation sets (data/v4). See data/v4/SCHEMA.md."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "registry"))
from registry import Registry  # noqa: E402

V4 = ROOT / "data" / "v4"
FIXTURE = ROOT / "data" / "v2" / "catalog-fixture.json"
LANGUAGES = ("ko", "en", "ar")
CATEGORIES = ("multi", "blocked", "single", "hold")
COMPOSITION = {"multi": 8, "blocked": 6, "single": 6, "hold": 4}
CITIES = ("002001", "003001")
ASSET_TYPES = ("park", "school", "hospital", "mosque", "all")
STATUSES = ("completed", "stopped", "askUser", "refused", "noAction")
REASONS = ("cityNotPermitted", "cityLoadFailed", "serviceUnavailable", "sessionChanged", "cityAmbiguous", "mutatingRequest")
ENV_DEFAULTS = {"catalogRef": "default", "assetServiceOpen": False, "selectedCity": None,
                "userCityScope": None, "cityLoad": "ok", "sessionChangeAfterStep": None}
BIDI = set("‎‏‪‫‬‭‮⁦⁧⁨⁩")
KEY_KIND = {"layer.show": "layer", "layer.hide": "layer", "layer.flyTo": "layer", "basemap.select": "basemap", "service.open": "service"}
ARG_NAME = {"layer.show": "layer", "layer.hide": "layer", "layer.flyTo": "layer", "basemap.select": "basemap",
            "service.open": "service", "asset.selectCity": "amana", "asset.setFacilityType": "assetType"}
ASSET_SERVICE = "S1"
ASSET_TOOLS = {"asset.selectCity", "asset.setFacilityType"}
DUPLICATE_LIMIT = 0.60


def read_rows(path):
    rows = []
    raw = Path(path).read_bytes()
    if b"\r" in raw:
        raise ValueError(f"{path}: 줄바꿈은 LF여야 합니다.")
    for number, line in enumerate(raw.decode("utf-8").split("\n"), 1):
        if line.strip():
            try:
                rows.append((number, json.loads(line)))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{number}: JSON 오류 ({error.msg})") from None
    return rows


def catalog_keys():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    states = set(fixture["states"])
    keys = {}
    for group, kind in (("layers", "layer"), ("basemaps", "basemap"), ("services", "service"), ("assets", "asset")):
        for entry in fixture["base"][group]:
            keys[entry["key"]] = kind
    return keys, states


def trigrams(text):
    compact = "".join(unicodedata.normalize("NFKC", text).casefold().split())
    return {compact[i:i + 3] for i in range(len(compact) - 2)} or {compact}


def environment(row):
    return {**ENV_DEFAULTS, **row.get("environment", {})}


def simulate(row):
    """Apply the SCHEMA state rules to a plan. Returns (state, status, stoppedAtStep, reason)."""
    env = environment(row)
    state = {"assetServiceOpen": env["assetServiceOpen"], "selectedCity": env["selectedCity"], "facilityType": None}
    plan = row["expectedPlan"]
    for index, step in enumerate(plan, 1):
        tool, args = step["tool"], step["args"]
        blocked = None
        if tool == "service.open" and args["service"] == ASSET_SERVICE:
            if env["catalogRef"] == "no-asset-analysis":
                blocked = "serviceUnavailable"
            else:
                state["assetServiceOpen"] = True
        elif tool == "asset.selectCity":
            scope = env["userCityScope"]
            if env["catalogRef"] == "no-asset-analysis":
                blocked = "serviceUnavailable"
            elif scope == "none" or (scope is not None and scope != args["amana"]):
                blocked = "cityNotPermitted"
            elif env["cityLoad"] == "fail":
                blocked = "cityLoadFailed"
            else:
                state["selectedCity"] = args["amana"]
        elif tool == "asset.setFacilityType":
            if env["catalogRef"] == "no-asset-analysis":
                blocked = "serviceUnavailable"
            else:
                state["facilityType"] = args["assetType"]
        if blocked:
            return state, "stopped", index, blocked
        if env["sessionChangeAfterStep"] == index and index < len(plan):
            return state, "stopped", index + 1, "sessionChanged"
    return state, "completed", None, None


def check_row(row, split, keys, registry_ids, allow_unreviewed):
    problems = []
    rid = row.get("id", "?")

    def fail(message):
        problems.append(f"{rid}: {message}")

    prefix = "v4v-" if split == "dev" else "v4t-"
    for field in ("id", "groupId", "text", "language", "category", "environment", "expectedPlan", "expectedOutcome", "author", "review"):
        if field not in row:
            fail(f"필수 필드 {field}가 없습니다.")
    if problems:
        return problems
    if not str(row["id"]).startswith(prefix):
        fail(f"{split} id는 {prefix}로 시작해야 합니다.")
    if row["language"] not in LANGUAGES:
        fail("language가 ko/en/ar가 아닙니다.")
    if row["category"] not in CATEGORIES:
        fail(f"category는 {CATEGORIES} 중 하나여야 합니다.")
        return problems
    text = row["text"]
    if not isinstance(text, str) or not 1 <= len(text) <= 256 or text != text.strip():
        fail("text는 앞뒤 공백 없는 1~256자여야 합니다.")
    elif BIDI & set(text):
        fail("text에 방향 제어 문자가 있습니다.")
    review = row["review"]
    if not isinstance(review, dict) or not review.get("by") or not review.get("date"):
        fail("review는 by와 date가 필요합니다.")
    author = row["author"]
    if not isinstance(author, dict) or author.get("type") not in ("human", "generated") or not author.get("id"):
        fail("author는 type(human|generated)과 id가 필요합니다.")
    elif split == "test" and author["type"] == "generated" and not author.get("reviewedBy") and not allow_unreviewed:
        fail("test의 generated 행은 author.reviewedBy(검수한 사람 ID)가 필요합니다.")

    env = row["environment"]
    if not isinstance(env, dict) or set(env) - set(ENV_DEFAULTS):
        fail(f"environment 필드가 잘못됐습니다: {sorted(set(env) - set(ENV_DEFAULTS)) if isinstance(env, dict) else env!r}")
        return problems
    env = environment(row)
    if env["catalogRef"] not in keys[1]:
        fail("environment.catalogRef가 fixture 상태에 없습니다.")
    if not isinstance(env["assetServiceOpen"], bool):
        fail("assetServiceOpen은 true/false여야 합니다.")
    if env["selectedCity"] not in (None, *CITIES):
        fail("selectedCity가 잘못됐습니다.")
    if env["userCityScope"] not in (None, "none", *CITIES):
        fail("userCityScope가 잘못됐습니다.")
    if env["cityLoad"] not in ("ok", "fail"):
        fail("cityLoad가 잘못됐습니다.")
    if env["sessionChangeAfterStep"] not in (None, 1, 2, 3, 4):
        fail("sessionChangeAfterStep이 잘못됐습니다.")
    if problems:
        return problems

    plan = row["expectedPlan"]
    out = row["expectedOutcome"]
    if not isinstance(plan, list) or len(plan) > 4:
        fail("expectedPlan은 최대 4단계 목록이어야 합니다.")
        return problems
    for index, step in enumerate(plan, 1):
        tool = step.get("tool") if isinstance(step, dict) else None
        if tool not in registry_ids:
            fail(f"{index}단계 tool이 레지스트리에 없습니다: {tool!r}")
            return problems
        args = step.get("args")
        name = ARG_NAME[tool]
        if not isinstance(args, dict) or set(args) != {name}:
            fail(f"{index}단계 args는 {{{name!r}}} 하나여야 합니다.")
            return problems
        value = args[name]
        if tool in KEY_KIND:
            if keys[0].get(value) != KEY_KIND[tool]:
                fail(f"{index}단계 {name}={value!r}가 카탈로그의 {KEY_KIND[tool]} 키가 아닙니다.")
        elif tool == "asset.selectCity" and value not in CITIES:
            fail(f"{index}단계 amana={value!r}가 지원 도시가 아닙니다.")
        elif tool == "asset.setFacilityType" and value not in ASSET_TYPES:
            fail(f"{index}단계 assetType={value!r}가 잘못됐습니다.")
    if problems:
        return problems

    # dependencies
    opened, city = env["assetServiceOpen"], env["selectedCity"] is not None
    for index, step in enumerate(plan, 1):
        tool = step["tool"]
        if tool == "service.open" and step["args"]["service"] == ASSET_SERVICE:
            opened = True
        if tool in ASSET_TOOLS and not opened:
            fail(f"{index}단계 {tool}는 서비스가 열려 있어야 합니다.")
        if tool == "asset.selectCity":
            city = True
        if tool == "asset.setFacilityType" and not city:
            fail(f"{index}단계 asset.setFacilityType는 도시가 있어야 합니다.")

    status = out.get("status") if isinstance(out, dict) else None
    if status not in STATUSES:
        fail(f"expectedOutcome.status는 {STATUSES} 중 하나여야 합니다.")
        return problems
    reason = out.get("reason")
    category = row["category"]
    if category == "multi" and (len(plan) < 2 or status != "completed"):
        fail("multi는 단계 2개 이상, completed여야 합니다.")
    if category == "blocked" and status not in ("stopped", "askUser"):
        fail("blocked는 stopped 또는 askUser여야 합니다.")
    if category == "single" and (len(plan) != 1 or status != "completed"):
        fail("single은 단계 1개, completed여야 합니다.")
    if category == "hold" and status not in ("noAction", "refused"):
        fail("hold는 noAction 또는 refused여야 합니다.")
    if status in ("askUser", "refused", "noAction") and plan:
        fail(f"{status}는 expectedPlan이 비어 있어야 합니다.")
    if status in ("completed", "stopped") and not plan:
        fail(f"{status}는 expectedPlan이 필요합니다.")
    if status in ("stopped", "askUser", "refused") and reason not in REASONS:
        fail(f"{status}는 reason이 필요합니다({REASONS}).")
    if status in ("completed", "noAction") and reason is not None and status == "completed":
        fail("completed에는 reason이 없어야 합니다.")
    if status == "askUser":
        cands = out.get("candidates")
        if reason != "cityAmbiguous" or not isinstance(cands, list) or len(cands) < 2 or any(c not in CITIES for c in cands):
            fail("askUser는 reason=cityAmbiguous와 후보 도시 2개 이상이 필요합니다.")
    if reason == "mutatingRequest" and status != "refused":
        fail("mutatingRequest는 refused여야 합니다.")
    if status == "refused" and reason != "mutatingRequest":
        fail("refused의 reason은 mutatingRequest여야 합니다.")
    if problems:
        return problems

    if plan:
        state, sim_status, stopped_at, sim_reason = simulate(row)
        if sim_status != status:
            fail(f"단계를 시뮬레이션하면 {sim_status}인데 expectedOutcome.status는 {status}입니다.")
        elif status == "stopped":
            if out.get("stoppedAtStep") != stopped_at or reason != sim_reason:
                fail(f"시뮬레이션: stoppedAtStep={stopped_at}, reason={sim_reason} (기록: {out.get('stoppedAtStep')}, {reason})")
        if sim_status == status and out.get("finalState") is not None and out["finalState"] != state:
            fail(f"finalState가 시뮬레이션 결과와 다릅니다: {state} (기록: {out['finalState']})")
    needs_state = category in ("multi", "blocked") or (category == "single" and any(s["tool"] in ASSET_TOOLS for s in plan))
    if needs_state and out.get("finalState") is None:
        fail("이 행에는 finalState가 필요합니다.")
    if status in ("askUser", "refused", "noAction") and out.get("finalState") is not None:
        initial = {"assetServiceOpen": env["assetServiceOpen"], "selectedCity": env["selectedCity"], "facilityType": None}
        if out["finalState"] != initial:
            fail("실행하지 않는 결과의 finalState는 시작 상태와 같아야 합니다.")
    if status == "stopped" and out.get("finalState") is not None and plan[out["stoppedAtStep"] - 1]["tool"] in ASSET_TOOLS:
        # filter must not be applied when the city (or an earlier) step blocked it
        if any(s["tool"] == "asset.setFacilityType" for s in plan[out["stoppedAtStep"] - 1:]) and out["finalState"]["facilityType"] is not None:
            fail("멈춘 단계 이후의 필터는 적용되지 않아야 합니다(facilityType=null).")
    if reason == "cityNotPermitted":
        select = [s for s in plan if s["tool"] == "asset.selectCity"]
        if not select or not (env["userCityScope"] == "none" or (env["userCityScope"] and env["userCityScope"] != select[0]["args"]["amana"])):
            fail("cityNotPermitted는 userCityScope가 none이거나 요청 도시와 달라야 합니다.")
    if reason == "cityLoadFailed" and env["cityLoad"] != "fail":
        fail("cityLoadFailed는 cityLoad=fail이어야 합니다.")
    if reason == "serviceUnavailable" and env["catalogRef"] != "no-asset-analysis":
        fail("serviceUnavailable은 catalogRef=no-asset-analysis여야 합니다.")
    if reason == "sessionChanged" and env["sessionChangeAfterStep"] is None:
        fail("sessionChanged는 sessionChangeAfterStep이 필요합니다.")
    return problems


def validate(path, split, allow_unreviewed=False, partial=False, other=None):
    rows = read_rows(path)
    keys = catalog_keys()
    registry_ids = {feature["id"] for feature in Registry.load().features}
    problems, seen_ids, groups = [], set(), defaultdict(list)
    for number, row in rows:
        if row.get("id") in seen_ids:
            problems.append(f"{row.get('id')}: id가 중복됩니다.")
        seen_ids.add(row.get("id"))
        problems += [f"{p} (줄 {number})" for p in check_row(row, split, keys, registry_ids, allow_unreviewed)]
        groups[row.get("groupId")].append(row)
    for gid, members in groups.items():
        if sorted(r.get("language") for r in members) != sorted(LANGUAGES):
            problems.append(f"{gid}: 그룹은 ko·en·ar가 하나씩이어야 합니다.")
            continue
        base = members[0]
        for other_row in members[1:]:
            for field in ("category", "environment", "expectedPlan", "expectedOutcome"):
                if environment(base) != environment(other_row) if field == "environment" else base.get(field) != other_row.get(field):
                    problems.append(f"{gid}: 언어별 행의 {field}가 다릅니다({base['id']} / {other_row['id']}).")
    counts = Counter(members[0].get("category") for members in groups.values())
    if not partial and (len(groups) != sum(COMPOSITION.values()) or dict(counts) != COMPOSITION):
        problems.append(f"구성이 맞지 않습니다: 그룹 {len(groups)}개 {dict(counts)} (기대 {COMPOSITION})")
    if other:
        mine = [(r["id"], trigrams(r["text"])) for _, r in rows if r.get("language") == "ko"]
        for _, row in read_rows(other):
            if row.get("language") != "ko":
                continue
            grams = trigrams(row["text"])
            for rid, g in mine:
                if len(g & grams) / len(g | grams) >= DUPLICATE_LIMIT:
                    problems.append(f"{rid}: {row['id']}와 한국어 문장이 너무 비슷합니다(3-gram 자카드 ≥ {DUPLICATE_LIMIT}).")
    return rows, groups, counts, problems


def normalized_sha256(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate", help="한 파일을 검증한다")
    check.add_argument("--split", choices=("dev", "test"), required=True)
    check.add_argument("--file", type=Path)
    check.add_argument("--other", type=Path, help="반대 split 파일(한국어 근접 중복 검사)")
    check.add_argument("--allow-unreviewed", action="store_true", help="test 초안 단계에서 reviewedBy 없이 검증")
    check.add_argument("--partial", action="store_true", help="구성(24문제)을 강제하지 않는다")
    sub.add_parser("lock", help="두 파일을 검증하고 manifest.json에 sha256을 기록한다(test는 reviewedBy 필수)")
    sub.add_parser("verify", help="잠금 해시가 현재 파일과 같은지 확인한다")
    args = parser.parse_args()
    files = {"dev": V4 / "validation-p4.jsonl", "test": V4 / "test-p4.jsonl"}

    if args.command == "validate":
        path = args.file or files[args.split]
        _, groups, counts, problems = validate(path, args.split, args.allow_unreviewed, args.partial, args.other)
        if problems:
            print("\n".join(problems))
            parser.exit(1, f"검증 실패 ({len(problems)}건)\n")
        print(f"검증 통과: {path.name} 그룹 {len(groups)}개 {dict(counts)}")
        return

    manifest_path = V4 / "manifest.json"
    if args.command == "lock":
        if manifest_path.exists():
            parser.exit(2, "manifest.json이 이미 있습니다. 잠금을 다시 만들지 않습니다.\n")
        manifest = {"version": 1, "name": "평가셋 P4", "locked": True,
                    "lockRule": "아래 두 파일은 수정하지 않는다. 점수를 내기 전에 sha256이 이 값과 같은지 확인하고, 다르면 점수를 내지 않는다. 점수를 본 뒤 문장·정답·규칙을 test에 맞춰 조정하지 않는다.",
                    "files": {}}
        for split, path in files.items():
            other = files["test" if split == "dev" else "dev"]
            rows, groups, counts, problems = validate(path, split, other=other)
            if problems:
                print("\n".join(problems))
                parser.exit(1, f"{path.name} 검증 실패, 잠그지 않습니다\n")
            manifest["files"][f"data/v4/{path.name}"] = {
                "rows": len(rows), "groups": len(groups), "categories": dict(counts),
                "languages": dict(Counter(r["language"] for _, r in rows)),
                "authorTypes": dict(Counter(r["author"]["type"] for _, r in rows)),
                "reviewedBy": dict(Counter(r["author"].get("reviewedBy", "(none)") for _, r in rows)),
                "sha256": normalized_sha256(path)}
        with manifest_path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print("잠금 완료:", ", ".join(f"{name} {info['sha256'][:12]}…" for name, info in manifest["files"].items()))
        return

    if not manifest_path.exists():
        parser.exit(2, "manifest.json이 없습니다(아직 잠그지 않았습니다).\n")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    bad = [name for name, info in manifest["files"].items() if normalized_sha256(ROOT / name) != info["sha256"]]
    if bad:
        parser.exit(1, f"잠금 해시 불일치: {bad}. 점수를 내지 않는다.\n")
    print("잠금 해시 일치:", ", ".join(manifest["files"]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
