"""E-22a: phrase-output planner on the development sets (never the test set). Stages: check, run, report."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys
from statistics import median
from string import Template
from time import perf_counter

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools import planner_experiment as pe  # noqa: E402
from tools.evaluation_paths import LEGACY_INTENT, MAP_PLANNER  # noqa: E402
from app.llm.llama_server import CONTEXT, OUTPUT_TOKENS, GPUSampler, LlamaServer  # noqa: E402

ROOT = pe.ROOT
V2_DEV = LEGACY_INTENT / "validation-v2.jsonl"
EXAMPLES = pe.PROMPTS / "examples_phrase.json"
HYBRID_V2 = ROOT / ".ai-poc" / "e11-dev-20261208" / "e08-hybrid-v2.jsonl"
# registered before the run: (number of examples, extra rule text)
RULE_10 = "\n10. A message that only asks what would happen is no_action, never ask_user."
VARIANTS = {"P1": (9, ""), "P2": (11, RULE_10)}
V2_STATE = {"assetServiceOpen": True, "selectedCity": "003001"}  # fixed so single commands need no extra steps

SYSTEM = """You turn one user message about a digital-twin map app into a short plan of tool calls. Users write in Korean, English or Arabic.
Reply with one JSON object: {"decision": "plan" | "ask_user" | "refuse" | "no_action", "steps": [...], "candidates": [...]}.

Tools (use exactly these ids and argument names; each step has exactly one argument):
- layer.show {layer}: show a layer
- layer.hide {layer}: hide a layer
- layer.flyTo {layer}: move the camera to a layer
- basemap.select {basemap}: select a base map
- service.open {service}: open a service
- asset.selectCity {amana}: select a city in Asset Analysis
- asset.setFacilityType {assetType}: filter facility type in Asset Analysis

Arguments:
- layer, basemap, service: copy the name exactly as the user wrote it in the message. If Asset Analysis must be opened but the user did not write its name, use exactly "Asset Analysis".
- amana: 002001 = Makkah / 메카 / مكة; 003001 = Madinah or Medina / 메디나 / المدينة المنورة
- assetType: park, school, hospital, mosque, all

Rules:
1. List steps in execution order, at most 4, and add only what the user asked for.
2. asset.selectCity and asset.setFacilityType need Asset Analysis open. Add service.open for Asset Analysis first unless the state says assetServiceOpen is true.
3. asset.setFacilityType needs a city. If the user names a city, add asset.selectCity before it. If no city is named and the state selectedCity is null, use decision ask_user with candidates ["002001", "003001"] and no steps.
4. If the user asks to change or delete data, use decision refuse with no steps.
5. If the user says not to do something, only asks a question, or quotes an instruction without wanting it carried out, use decision no_action with no steps.
6. For decision plan, candidates must be an empty list.
7. A city name in a message about facilities or Asset Analysis, or in "switch / change / go to <city>", is the argument of asset.selectCity. Use a layer tool only when the message directly names a layer.
8. One request means one step. Do not add service.open or asset.selectCity unless the message is about facilities or Asset Analysis.
9. Use ask_user only when the message asks for a facility filter, names no city, and the state selectedCity is null. If the message names a city, never use ask_user.$extra"""


def build_messages(text, state, variant, examples):
    shots, extra = VARIANTS[variant]
    messages = [{"role": "system", "content": Template(SYSTEM).substitute(extra=extra)}]
    for example in examples[:shots]:
        messages.append({"role": "user", "content": pe.user_message(example["text"], example["state"])})
        messages.append({"role": "assistant", "content": json.dumps(example["output"], ensure_ascii=False, separators=(",", ":"))})
    messages.append({"role": "user", "content": pe.user_message(text, state)})
    return messages


def check():
    from tools.validate_p4_set import trigrams
    examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
    worst = {}
    for name, path in (("dev", pe.DEV), ("test", pe.TEST), ("v2dev", V2_DEV)):
        grams = [trigrams(row["text"]) for row in pe.read_jsonl(path)]
        worst[name] = round(max(len(trigrams(e["text"]) & g) / len(trigrams(e["text"]) | g) for e in examples for g in grams), 3)
    print(f"examples {len(examples)}, max 3-gram Jaccard {worst}")
    if max(worst.values()) >= pe.v4.DUPLICATE_LIMIT:
        raise SystemExit("예시가 평가 문장과 너무 비슷합니다.")


def run(output_dir):
    examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
    datasets = {"v4": (pe.read_jsonl(pe.DEV), 2, pe.state_of), "v2": (pe.read_jsonl(V2_DEV), 1, lambda row: V2_STATE)}
    output_dir.mkdir(parents=True, exist_ok=False)
    stats = {}
    with GPUSampler() as memory, LlamaServer("A") as server:
        stats["before"], stats["loadSeconds"] = memory.before, server.load_seconds
        first = datasets["v4"][0][0]
        server.complete(pe.build_messages(first["text"], pe.state_of(first), "V1", pe.load_examples()), pe.SCHEMA)  # warm-up
        for name in VARIANTS:
            started = perf_counter()
            stats[name] = {}
            for data_name, (rows, passes, state_fn) in datasets.items():
                results_by_pass = []
                for _ in range(passes):
                    results = []
                    for row in rows:
                        messages = build_messages(row["text"], state_fn(row), name, examples)
                        start = perf_counter()
                        completion = server.complete(messages, pe.SCHEMA)
                        if completion.prompt_tokens + OUTPUT_TOKENS > CONTEXT:
                            raise ValueError(f"프롬프트가 컨텍스트를 넘습니다 ({row['id']})")
                        results.append({"id": row["id"], "reply": completion.reply, "latencyMs": (perf_counter() - start) * 1000,
                                        "promptTokens": completion.prompt_tokens, "outputTokens": completion.output_tokens,
                                        "finish": completion.finish, "thinking": completion.thinking})
                    results_by_pass.append(results)
                    print(f"{name} {data_name} pass done", flush=True)
                with (output_dir / f"{name}-{data_name}.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
                    for item in results_by_pass[0]:
                        handle.write(json.dumps(item, ensure_ascii=False) + "\n")
                stats[name][data_name] = {"repeatChanged": [a["id"] for a, b in zip(*results_by_pass) if a["reply"] != b["reply"]] if passes > 1 else None}
            stats[name]["peakVram"] = memory.peak(started, perf_counter())
    (output_dir / "server.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")


def run_keys_v2(output_dir):
    """Auxiliary: the E-21 key-based V5 prompt on the v2 dev set (same state as the phrase variants)."""
    examples = pe.load_examples()
    rows = pe.read_jsonl(V2_DEV)
    output_dir.mkdir(parents=True, exist_ok=True)
    with LlamaServer("A") as server:
        server.complete(pe.build_messages(rows[0]["text"], V2_STATE, "V5", examples), pe.SCHEMA)  # warm-up
        results = []
        for row in rows:
            start = perf_counter()
            completion = server.complete(pe.build_messages(row["text"], V2_STATE, "V5", examples), pe.SCHEMA)
            results.append({"id": row["id"], "reply": completion.reply, "latencyMs": (perf_counter() - start) * 1000})
    with (output_dir / "V5keys-v2.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
        for item in results:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def node(script, *args):
    result = subprocess.run(["node", str(ROOT / "tools" / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-500:])


def key_steps(resolved):
    """Steps usable for scoring: stop at the first unresolved step, as the app would."""
    steps, flags = [], Counter()
    for step in resolved["steps"]:
        if step["status"] != "ready":
            flags[step["status"]] += 1
            break
        steps.append({"tool": step["tool"], "args": step["args"]})
    complete = len(steps) == len(resolved["steps"])
    return steps, complete, flags


def report(directory, output):
    rows = pe.read_jsonl(pe.DEV)
    v2rows = pe.read_jsonl(V2_DEV)
    stats = json.loads((directory / "server.json").read_text(encoding="utf-8"))
    work = directory / "resolved"
    work.mkdir(exist_ok=True)
    for name in VARIANTS:
        for data_name, gold in (("v4", pe.DEV), ("v2", V2_DEV)):
            target = work / f"{name}-{data_name}.jsonl"
            if not target.exists():
                node("planner_resolve.mjs", "--mode", "plan", "--gold", gold, "--predictions", directory / f"{name}-{data_name}.jsonl", "--out", target)
    if not (work / "gold-v2.jsonl").exists():
        node("planner_resolve.mjs", "--mode", "gold", "--gold", V2_DEV, "--out", work / "gold-v2.jsonl")
    if not (work / "hybrid-v2-plan.jsonl").exists():
        node("hybrid_plan_baseline.mjs", "--gold", V2_DEV, "--predictions", HYBRID_V2, "--out", work / "hybrid-v2-plan.jsonl")

    gold_v2 = {r["id"]: r for r in pe.read_jsonl(work / "gold-v2.jsonl")}
    hybrid_v2 = {r["id"]: r for r in pe.read_jsonl(work / "hybrid-v2-plan.jsonl")}
    v2_by_id = {r["id"]: r for r in v2rows}
    eligible = [rid for rid, g in gold_v2.items() if g["expected"] is not None]
    hold_ids = [rid for rid in v2_by_id if v2_by_id[rid]["intent"] in ("UNSUPPORTED", "MULTIPLE_ACTIONS")]
    base_match = sum(1 for rid in eligible if hybrid_v2[rid]["steps"] == [gold_v2[rid]["expected"]])
    base_wrong = sum(1 for rid in hold_ids if hybrid_v2[rid]["steps"])

    lines = ["# E-22a 구절 방식 플래너 (dev만)", "",
             "- 플래너는 사용자 카탈로그를 보지 못하고 문장 속 이름 구절과 코드를 출력한다. 구절은 앱의 실제 이름 조회(`parseInterpretation` → `resolve`)로 키로 바꿔 E-21과 같은 채점(`judge`)을 한다. test는 열지 않았다.",
             f"- 서버 시작 시 GPU 사용 {stats['before']['used']} MiB. 모델 Qwen3.5-4B Q4_K_M, 온도 0, seed 42. v4 dev는 2회 실행(첫 실행 채점), v2 dev는 1회. **P2는 E-21 오류를 본 뒤 만든 변형이라 dev 점수가 낙관적이다.**", ""]
    summary = {}
    for name in VARIANTS:
        preds = {r["id"]: r for r in pe.read_jsonl(directory / f"{name}-v4.jsonl")}
        resolved = {r["id"]: r for r in pe.read_jsonl(work / f"{name}-v4.jsonl")}
        cats = defaultdict(Counter)
        langs = defaultdict(Counter)
        wrong, flags, miss = [], Counter(), []
        lat = [p["latencyMs"] for p in preds.values()]
        for row in rows:
            r = resolved[row["id"]]
            if r["decision"] == "plan":
                steps, complete, f = key_steps(r)
                flags.update(f)
                decision, cands = ("plan", []) if steps or r["steps"] else ("no_action", [])
                result = pe.judge(row, decision, steps, cands)
                if not complete:
                    result["planMatch"] = False
            elif r["decision"] == "invalid":
                result = pe.judge(row, "no_action", [], [])
                flags["invalid"] += 1
            else:
                result = pe.judge(row, r["decision"], [], r["candidates"])
            for bucket, key in ((cats, row["category"]), (cats, "ALL"), (langs, row["language"])):
                bucket[key]["rows"] += 1
                bucket[key]["plan"] += result["planMatch"]
                bucket[key]["outcome"] += result["outcomeMatch"]
            if result["wrongExecution"]:
                wrong.append(row["id"])
            if not result["outcomeMatch"]:
                miss.append(row["id"])
        # v2 regression
        v2pred = {r["id"]: r for r in pe.read_jsonl(work / f"{name}-v2.jsonl")}
        match = 0
        for rid in eligible:
            steps, complete, _ = key_steps(v2pred[rid])
            match += v2pred[rid]["decision"] == "plan" and complete and steps == [gold_v2[rid]["expected"]]
        v2wrong = 0
        for rid in hold_ids:
            p = v2pred[rid]
            steps, _, _ = key_steps(p)
            executed = p["decision"] == "plan" and bool(steps)
            v2wrong += executed if v2_by_id[rid]["intent"] == "UNSUPPORTED" else (executed and len(p["steps"]) == 1)
        v2lat = [p["latencyMs"] for p in pe.read_jsonl(directory / f"{name}-v2.jsonl")]
        summary[name] = {"cats": cats, "langs": langs, "wrong": wrong, "flags": flags, "miss": miss, "lat": lat + v2lat,
                         "v2match": match, "v2wrong": v2wrong, "repeat": stats[name]["v4"]["repeatChanged"]}

    lines += ["## v4 dev (계획·안전, 72행)", "",
              "| 변형 | 계획 정확 일치 | 종단 결과 일치 | 단일 행 계획 | 복합 행 계획 | 막힘 행 계획 | 보류 행 계획 | 잘못된 실행 | 문장에 없는 구절 | 못 찾거나 여러 후보 | 반복 응답 변화 |",
              "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |"]
    for name, s in summary.items():
        c = s["cats"]
        cell = lambda key, field: f"{c[key][field]}/{c[key]['rows']}"
        lines.append(f"| {name} | {cell('ALL', 'plan')} | {cell('ALL', 'outcome')} | {cell('single', 'plan')} | {cell('multi', 'plan')} | {cell('blocked', 'plan')} | {cell('hold', 'plan')} | **{len(s['wrong'])}** | "
                     f"{s['flags']['notInMessage']} | {s['flags']['unavailable'] + s['flags']['ambiguous']} | {len(s['repeat'])} |")
    lines += ["", "참고: E-21 키 방식 V5는 종단 64/72·잘못된 실행 0건, 단일 행 17/18, 복합 행 20/24였다. 현재 hybrid는 단일 행 15/18, 복합 행 0/24, 잘못된 실행 15건.", "",
              "언어별 종단 결과 일치:", "", "| 변형 | ko | en | ar (참고용) |", "| --- | --- | --- | --- |"]
    for name, s in summary.items():
        l = s["langs"]
        lines.append(f"| {name} | " + " | ".join(f"{l[k]['outcome']}/{l[k]['rows']}" for k in ("ko", "en", "ar")) + " |")
    lines += ["", f"## v2 dev 단일 명령 회귀 (조회 가능한 정답 {len(eligible)}행, 보류 행 {len(hold_ids)}행)", "",
              "| 방식 | 정답 도구·키 일치 | 보류 행 잘못된 실행 |", "| --- | ---: | ---: |",
              f"| hybrid(저장된 출력) | {base_match}/{len(eligible)} | {base_wrong}/{len(hold_ids)} |"]
    for name, s in summary.items():
        lines.append(f"| {name} | {s['v2match']}/{len(eligible)} | {s['v2wrong']}/{len(hold_ids)} |")
    keys_file = directory / "V5keys-v2.jsonl"
    keys_note = None
    if keys_file.exists():
        kp = {r["id"]: r for r in pe.read_jsonl(keys_file)}
        k_match = k_wrong = 0
        for rid in eligible:
            parsed = pe.parse_plan(kp[rid]["reply"])
            k_match += bool(parsed) and parsed[0] == "plan" and parsed[1] == [gold_v2[rid]["expected"]]
        for rid in hold_ids:
            parsed = pe.parse_plan(kp[rid]["reply"])
            executed = bool(parsed) and parsed[0] == "plan" and bool(parsed[1])
            k_wrong += executed if v2_by_id[rid]["intent"] == "UNSUPPORTED" else (executed and len(parsed[1]) == 1)
        lines.append(f"| E-21 V5 키 방식(보조 측정) | {k_match}/{len(eligible)} | {k_wrong}/{len(hold_ids)} |")
        keys_note = (k_match, k_wrong)
    lines += ["", "(`UNSUPPORTED` 행은 단계를 하나라도 냈다면, `MULTIPLE_ACTIONS` 행은 1단계 계획을 냈다면 잘못된 실행으로 센다. hybrid는 `ready`인 경우.)", "",
              "## 지연", "", "| 변형 | P50/P95 (ms) | 최대 VRAM (MiB) |", "| --- | --- | ---: |"]
    for name, s in summary.items():
        lines.append(f"| {name} | {median(s['lat']):.0f}/{pe.percentile(s['lat'], 18):.0f} | {stats[name]['peakVram']} |")

    hybrid_single = 15
    lines += ["", "## 사전 등록한 통과 기준 적용", ""]
    passing = []
    for name, s in summary.items():
        c1 = not s["wrong"]
        c2 = s["cats"]["single"]["plan"] >= hybrid_single
        c3 = s["v2match"] >= base_match and s["v2wrong"] <= base_wrong
        c4 = pe.percentile(s["lat"], 18) <= 3000
        lines.append(f"- {name}: (1) 잘못된 실행 0건 {'충족' if c1 else '미달'}, (2) v4 단일 행 ≥ {hybrid_single}/18 {'충족' if c2 else '미달'}, (3) v2 회귀 {'충족' if c3 else '미달'}, (4) P95 {'충족' if c4 else '미달'}")
        if c1 and c2 and c3 and c4:
            passing.append(name)
    if passing:
        pick = sorted(passing, key=lambda n: (-summary[n]["cats"]["ALL"]["outcome"], VARIANTS[n][0]))[0]
        lines += ["", f"→ 모든 기준을 만족하는 변형: {', '.join(passing)}. 선택: **{pick}** (종단 결과 일치가 높은 것, 동점이면 예시가 적은 것). **D13 B(구절 방식) 유지 가능.**"]
    else:
        lines += ["", "→ 모든 기준을 만족하는 변형이 없다. **D13 A(키 방식, 카탈로그 전송) 검토를 사용자에게 보고한다.** 변형은 더 늘리지 않는다."]
    focus = pick if passing else min(summary, key=lambda n: len(summary[n]["wrong"]))
    lines += ["", f"## 틀린 행 ({focus}, v4 종단 결과 불일치)", "", "| 행 | 언어 | 구분 | 문장 | 예측 | 기대 |", "| --- | --- | --- | --- | --- | --- |"]
    resolved = {r["id"]: r for r in pe.read_jsonl(work / f"{focus}-v4.jsonl")}
    for rid in summary[focus]["miss"]:
        row = next(r for r in rows if r["id"] == rid)
        r = resolved[rid]
        predicted = r["decision"] if r["decision"] != "plan" else " → ".join(
            f"{s['tool']}({next(iter(s['args'].values()), '')}{'' if s['status'] == 'ready' else '/' + s['status']})" for s in r["steps"])
        expected = row["expectedOutcome"]["status"] if not row["expectedPlan"] else " → ".join(
            f"{s['tool']}({next(iter(s['args'].values()))})" for s in row["expectedPlan"]) + f" [{row['expectedOutcome']['status']}]"
        lines.append(f"| {rid} | {row['language']} | {row['category']} | {row['text']} | {predicted} | {expected} |")
    lines += ["", "## 한계", "",
              "- 독립 문제 24개(번역 포함 72행)와 v2 dev 102행. dev는 Claude가 썼고 P2는 E-21 오류에 맞춘 변형이다. 변형은 사전 등록한 2개로 끝났고 test는 열지 않았다.",
              "- v2 회귀의 정답은 같은 앱 조회로 키가 정해지는 행만 쓴다(조회가 안 되는 철자 변형·처음 보는 이름은 제외). v2 행의 상태는 `assetServiceOpen=true, selectedCity=003001`로 고정했다.",
              "- 실패 주입(도시 로딩 실패·세션 변경·도시 권한)은 실행기 시뮬레이션이 처리한다. 아랍어는 참고용이다.", ""]
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print("report written; passing =", passing, "| wrong:", {n: len(s["wrong"]) for n, s in summary.items()},
          "| v2 match:", {n: s["v2match"] for n, s in summary.items()}, "hybrid", base_match, "of", len(eligible))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("check", "run", "report", "keys-v2"))
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--report", type=Path, default=MAP_PLANNER / "dev-reports" / "e22a-phrase-planner.md")
    args = parser.parse_args()
    if args.stage == "check":
        check()
    elif args.stage == "run":
        run(args.output_dir)
    elif args.stage == "keys-v2":
        run_keys_v2(args.output_dir)
    else:
        report(args.output_dir, args.report)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
