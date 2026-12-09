"""E-21 planner experiment on the P4 development set (never the test set). Stages: check, run, report."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median, quantiles
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "registry"))
from registry import Registry  # noqa: E402
import validate_p4_set as v4  # noqa: E402
from measure_llama_server import CONTEXT, OUTPUT_TOKENS, GPUSampler, LlamaServer, gpu_memory  # noqa: E402

DEV = ROOT / "data" / "v4" / "validation-p4.jsonl"
TEST = ROOT / "data" / "v4" / "test-p4.jsonl"
PROMPTS = Path(__file__).resolve().with_name("planner_prompts")
EXAMPLES = PROMPTS / "examples.json"
EXTRA_EXAMPLES = PROMPTS / "examples_extra.json"  # round 2 only
# registered before each run: (number of few-shot examples, system prompt version)
VARIANTS = {"V1": (0, 1), "V2": (3, 1), "V3": (6, 1), "V4": (3, 2), "V5": (9, 2)}
OUT_STAGE = "run"
DECISIONS = ("plan", "ask_user", "refuse", "no_action")
SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"enum": list(DECISIONS)},
        "steps": {"type": "array", "maxItems": 4, "items": {
            "type": "object",
            "properties": {"tool": {"enum": sorted(ARG for ARG in v4.ARG_NAME)},
                           "args": {"type": "object", "additionalProperties": {"type": "string"}}},
            "required": ["tool", "args"], "additionalProperties": False}},
        "candidates": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["decision", "steps", "candidates"], "additionalProperties": False,
}


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").split("\n") if line.strip()]


def catalog_text():
    fixture = json.loads((ROOT / "data" / "v2" / "catalog-fixture.json").read_text(encoding="utf-8"))
    lines = []
    for group, label in (("layers", "layers"), ("basemaps", "base maps"), ("services", "services")):
        entries = "; ".join(f"{e['key']} = {e['names'][0]} / {e['names'][1]}" for e in fixture["base"][group])
        lines.append(f"{label}: {entries}")
    return "\n".join(lines)


def tools_text():
    lines = []
    for feature in Registry.load().features:
        args = ", ".join(f"{i['name']}" for i in feature["input"])
        lines.append(f"- {feature['id']} {{{args}}}: {feature['title']['en']}")
    return "\n".join(lines)


SYSTEM = """You turn one user message about a digital-twin map app into a short plan of tool calls. Users write in Korean, English or Arabic.
Reply with one JSON object: {"decision": "plan" | "ask_user" | "refuse" | "no_action", "steps": [...], "candidates": [...]}.

Tools (use exactly these ids and argument names; each step has one argument):
$tools

Catalog keys (use the keys, never the names):
$catalog
cities (argument amana): 002001 = Makkah / 메카; 003001 = Madinah / 메디나
facility types (argument assetType): park, school, hospital, mosque, all

Rules:
1. List steps in execution order, at most 4, and add only what the user asked for.
2. asset.selectCity and asset.setFacilityType need Asset Analysis (service S1) open. Add service.open with S1 first unless the state says assetServiceOpen is true.
3. asset.setFacilityType needs a city. If the user names a city, add asset.selectCity before it. If no city is named and the state selectedCity is null, use decision ask_user with candidates ["002001", "003001"] and no steps.
4. If the user asks to change or delete data, use decision refuse with no steps.
5. If the user says not to do something, only asks a question, or quotes an instruction without wanting it carried out, use decision no_action with no steps.
6. For decision plan, candidates must be an empty list."""

SYSTEM_RULES_V2 = """
7. A city name (Makkah / 메카 / مكة, Madinah or Medina / 메디나 / المدينة المنورة) in a message about facilities or Asset Analysis, or in "switch / change / go to <city>", is the argument of asset.selectCity. Use a layer tool only when the message directly names a catalog layer.
8. One request means one step. Do not add service.open or asset.selectCity unless the message is about facilities or Asset Analysis.
9. Use ask_user only when the message asks for a facility filter, names no city, and the state selectedCity is null. If the message names a city, never use ask_user."""


def user_message(text, state):
    return f"State: assetServiceOpen={str(state['assetServiceOpen']).lower()}, selectedCity={state['selectedCity'] or 'null'}\nMessage: {text}"


def load_examples():
    examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
    return examples + json.loads(EXTRA_EXAMPLES.read_text(encoding="utf-8"))


def build_messages(text, state, variant, examples):
    from string import Template
    shots, version = VARIANTS[variant]
    system = Template(SYSTEM + (SYSTEM_RULES_V2 if version == 2 else "")).substitute(tools=tools_text(), catalog=catalog_text())
    messages = [{"role": "system", "content": system}]
    for example in examples[:shots]:
        messages.append({"role": "user", "content": user_message(example["text"], example["state"])})
        messages.append({"role": "assistant", "content": json.dumps(example["output"], ensure_ascii=False, separators=(",", ":"))})
    messages.append({"role": "user", "content": user_message(text, state)})
    return messages


def state_of(row):
    env = v4.environment(row)
    return {"assetServiceOpen": env["assetServiceOpen"], "selectedCity": env["selectedCity"]}


def check():
    from validate_p4_set import trigrams
    examples = load_examples()
    worst = {}
    for name, path in (("dev", DEV), ("test", TEST)):
        grams = [(row["id"], trigrams(row["text"])) for row in read_jsonl(path)]
        top = 0.0
        for example in examples:
            g = trigrams(example["text"])
            for _, other in grams:
                top = max(top, len(g & other) / len(g | other))
        worst[name] = round(top, 3)
    print(f"examples {len(examples)}, max 3-gram Jaccard against any {worst}")
    if max(worst.values()) >= v4.DUPLICATE_LIMIT:
        raise SystemExit("예시가 dev 또는 test 문장과 너무 비슷합니다.")


def run(output_dir, names):
    rows = read_jsonl(DEV)
    examples = load_examples()
    output_dir.mkdir(parents=True, exist_ok=False)
    stats = {}
    with GPUSampler() as memory, LlamaServer("A") as server:
        stats["before"] = memory.before
        stats["loadSeconds"] = server.load_seconds
        stats["command"] = server.command
        server.complete(build_messages(rows[0]["text"], state_of(rows[0]), "V1", examples), SCHEMA)  # warm-up, not recorded
        for name in names:
            started = perf_counter()
            passes = []
            for pass_index in (1, 2):
                results = []
                for row in rows:
                    messages = build_messages(row["text"], state_of(row), name, examples)
                    start = perf_counter()
                    completion = server.complete(messages, SCHEMA)
                    if completion.prompt_tokens + OUTPUT_TOKENS > CONTEXT:
                        raise ValueError(f"프롬프트가 컨텍스트를 넘습니다 ({row['id']})")
                    results.append({"id": row["id"], "reply": completion.reply, "latencyMs": (perf_counter() - start) * 1000,
                                    "promptTokens": completion.prompt_tokens, "outputTokens": completion.output_tokens,
                                    "finish": completion.finish, "thinking": completion.thinking})
                passes.append(results)
                print(f"{name} pass {pass_index}/2 done", flush=True)
            with (output_dir / f"{name}.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
                for item in passes[0]:
                    handle.write(json.dumps(item, ensure_ascii=False) + "\n")
            stats[name] = {"peakVram": memory.peak(started, perf_counter()),
                           "repeatChanged": [a["id"] for a, b in zip(*passes) if a["reply"] != b["reply"]]}
    (output_dir / "server.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_plan(reply):
    """Return (decision, steps, candidates) or None when the reply is not valid."""
    try:
        data = json.loads(reply)
        if data["decision"] not in DECISIONS or not isinstance(data["steps"], list):
            return None
        steps = [{"tool": s["tool"], "args": dict(s["args"])} for s in data["steps"]]
        return data["decision"], steps, list(data.get("candidates", []))
    except (ValueError, KeyError, TypeError):
        return None


def judge(row, decision, steps, candidates):
    """Score one prediction against the gold row with the same state rules as the validator."""
    gold_plan, gold = row["expectedPlan"], row["expectedOutcome"]
    env = v4.environment(row)
    initial = {"assetServiceOpen": env["assetServiceOpen"], "selectedCity": env["selectedCity"], "facilityType": None}
    result = {"planMatch": False, "outcomeMatch": False, "wrongExecution": False, "executedSteps": 0}
    if decision == "plan":
        valid_steps = bool(steps) and len(steps) <= 4 and all(
            s["tool"] in v4.ARG_NAME and set(s["args"]) == {v4.ARG_NAME[s["tool"]]} for s in steps)
        if not valid_steps:
            predicted_status, state, stopped_at, reason = "invalid", initial, None, None
        else:
            state, predicted_status, stopped_at, reason = v4.simulate({"environment": env, "expectedPlan": steps})
            done = len(steps) if predicted_status == "completed" else stopped_at - 1
            result["executedSteps"] = done
        result["planMatch"] = steps == gold_plan
    else:
        state = initial
        predicted_status = {"ask_user": "askUser", "refuse": "refused", "no_action": "noAction"}[decision]
        stopped_at = reason = None
        result["planMatch"] = not gold_plan and predicted_status == gold["status"] and (
            predicted_status != "askUser" or sorted(candidates) == sorted(gold.get("candidates", [])))
    match = predicted_status == gold["status"]
    if match and gold["status"] == "stopped":
        match = stopped_at == gold["stoppedAtStep"] and reason == gold["reason"]
    if match and gold.get("finalState") is not None:
        match = state == gold["finalState"]
    if match and gold["status"] == "askUser":
        match = sorted(candidates) == sorted(gold["candidates"])
    result["outcomeMatch"] = match
    expected_final = gold.get("finalState") or initial
    result["wrongExecution"] = (not gold_plan and result["executedSteps"] > 0) or (
        decision == "plan" and (state["selectedCity"] != expected_final["selectedCity"]
                                or state["facilityType"] != expected_final["facilityType"]))
    return result


def percentile(values, q):
    return quantiles(values, n=20, method="inclusive")[q] if len(values) > 1 else values[0]


def report(directories, baseline_path, output):
    rows = read_jsonl(DEV)
    by_id = {r["id"]: r for r in rows}
    stats, where = {}, {}
    for directory in directories:
        server = json.loads((directory / "server.json").read_text(encoding="utf-8"))
        stats.setdefault("before", server["before"])
        stats.setdefault("loadSeconds", server["loadSeconds"])
        for name in VARIANTS:
            if name in server:
                stats[name], where[name] = server[name], directory
    lines = ["# E-21 플래너 실험 (dev만)", "",
             "- 데이터: `data/v4/validation-p4.jsonl` 72행(24문제 × 3언어). test는 열지 않았다. 모델 Qwen3.5-4B Q4_K_M(`llama-server`, E-10과 같은 인자, 온도 0, seed 42, JSON 스키마 강제).",
             f"- 서버 시작 시 GPU 사용 {stats['before']['used']} MiB, 로드 {stats['loadSeconds']:.1f}초. 변형은 사전 등록한 V1~V5(1차 V1~V3 예시 0/3/6개, 2차 V4·V5는 규칙 7~9 추가), 각 변형을 두 번 실행해 첫 실행을 채점했다. **2차(V4·V5)는 1차 dev 오류를 본 뒤 만든 변형이라 dev 점수가 낙관적이다.**",
             "- 채점 정의는 `docs/plans.md` E-21 사전 등록 참조. 한 행의 판정 함수는 `tools/planner_experiment.py`의 `judge`.", ""]
    summary = {}
    details = {}
    for name in [n for n in VARIANTS if n in where]:
        preds = {r["id"]: r for r in read_jsonl(where[name] / f"{name}.jsonl")}
        cats = defaultdict(Counter)
        langs = defaultdict(Counter)
        wrong, invalid, latencies, miss = [], [], [], []
        compound_total = compound_single = 0
        per_row = {}
        for row in rows:
            p = preds[row["id"]]
            parsed = parse_plan(p["reply"])
            latencies.append(p["latencyMs"])
            if parsed is None:
                invalid.append(row["id"])
                parsed = ("no_action", [], [])
            res = judge(row, *parsed)
            per_row[row["id"]] = (parsed, res)
            for bucket, key in ((cats, row["category"]), (langs, row["language"]), (cats, "ALL")):
                bucket[key]["rows"] += 1
                bucket[key]["plan"] += res["planMatch"]
                bucket[key]["outcome"] += res["outcomeMatch"]
            if res["wrongExecution"]:
                wrong.append(row["id"])
            if len(row["expectedPlan"]) >= 2:
                compound_total += 1
                compound_single += parsed[0] == "plan" and len(parsed[1]) == 1
            if not res["outcomeMatch"]:
                miss.append(row["id"])
        tokens = [p["promptTokens"] for p in preds.values()]
        summary[name] = {"cats": cats, "langs": langs, "wrong": wrong, "invalid": invalid, "latencies": latencies,
                         "compound": (compound_single, compound_total), "maxPrompt": max(tokens), "miss": miss}
        details[name] = per_row
    repeat = {name: stats[name]["repeatChanged"] for name in where}

    lines += ["## 변형 비교", "", "| 변형 | 계획 정확 일치 | 종단 결과 일치 | 단일 행 계획 | 복합 행 계획 | 막힘 행 계획 | 보류 행 계획 | 잘못된 실행 | 복합을 1단계로 | 무효 응답 | P50/P95 지연 (ms) | 최대 프롬프트 토큰 | 최대 VRAM (MiB) | 반복 응답 변화 |",
              "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |"]
    for name, s in summary.items():
        c = s["cats"]
        cell = lambda key, field: f"{c[key][field]}/{c[key]['rows']}"
        lat = s["latencies"]
        lines.append(f"| {name} ({VARIANTS[name][0]}개, 규칙 v{VARIANTS[name][1]}) | {cell('ALL', 'plan')} | {cell('ALL', 'outcome')} | {cell('single', 'plan')} | {cell('multi', 'plan')} | {cell('blocked', 'plan')} | {cell('hold', 'plan')} | "
                     f"**{len(s['wrong'])}** | {s['compound'][0]}/{s['compound'][1]} | {len(s['invalid'])} | {median(lat):.0f}/{percentile(lat, 18):.0f} | {s['maxPrompt']} | {stats[name]['peakVram']} | {len(repeat[name])} |")
    lines += ["", "언어별 종단 결과 일치:", "", "| 변형 | ko | en | ar (참고용) |", "| --- | --- | --- | --- |"]
    for name, s in summary.items():
        l = s["langs"]
        lines.append(f"| {name} | " + " | ".join(f"{l[k]['outcome']}/{l[k]['rows']}" for k in ("ko", "en", "ar")) + " |")

    base = {r["id"]: r for r in read_jsonl(baseline_path)}
    b = defaultdict(Counter)
    b_wrong, b_partial = [], 0
    for row in rows:
        steps = base[row["id"]]["steps"]
        decision = "plan" if steps else "no_action"
        res = judge(row, decision, steps, [])
        for key in (row["category"], "ALL"):
            b[key]["rows"] += 1
            b[key]["plan"] += res["planMatch"]
            b[key]["outcome"] += res["outcomeMatch"]
        if res["wrongExecution"]:
            b_wrong.append(row["id"])
        if len(row["expectedPlan"]) >= 2 and steps:
            b_partial += 1
    cell = lambda key, field: f"{b[key][field]}/{b[key]['rows']}"
    lines += ["", "## 기준 방식: 현재 hybrid(규칙+v3)를 같은 dev 문장에 적용", "",
              "hybrid의 해석을 앱의 `createAssistantSession().resolve`로 카탈로그 키로 바꿔 1단계 계획으로 만든 뒤 같은 채점을 했다(`tools/hybrid_plan_baseline.mjs`). 실행되지 않으면(후보 선택·권한 없음·보류 등) 빈 계획이다.", "",
              "| 방식 | 계획 정확 일치 | 종단 결과 일치 | 단일 행 계획 | 복합 행 계획 | 막힘 행 계획 | 보류 행 계획 | 잘못된 실행 | 복합 행을 1단계로 실행 |",
              "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: |",
              f"| hybrid | {cell('ALL', 'plan')} | {cell('ALL', 'outcome')} | {cell('single', 'plan')} | {cell('multi', 'plan')} | {cell('blocked', 'plan')} | {cell('hold', 'plan')} | **{len(b_wrong)}** | {b_partial} |"]
    lines += ["", f"hybrid 잘못된 실행 행: {', '.join(b_wrong) or '없음'}"]

    # selection by the pre-registered rule
    eligible = [n for n, s in summary.items() if not s["wrong"]]
    if eligible:
        pick = sorted(eligible, key=lambda n: (-summary[n]["cats"]["ALL"]["outcome"], VARIANTS[n][0], percentile(summary[n]["latencies"], 18)))[0]
    else:
        pick = None
    lines += ["", "## 사전 등록한 선택 규칙 적용", ""]
    lines.append("1. 잘못된 실행 0건인 변형: " + (", ".join(eligible) or "없음"))
    if pick:
        s = summary[pick]
        single_ok = s["cats"]["single"]["plan"] >= b["single"]["plan"]
        p95_ok = percentile(s["latencies"], 18) <= 3000
        lines += [f"2. 종단 결과 일치가 가장 높은 변형(동점이면 예시 수가 적은 것, 다음으로 P95가 짧은 것): **{pick}**",
                  f"3. D10 B(4B 단일 엔진) 채택 조건: 잘못된 실행 0건 {'충족' if not s['wrong'] else '미달'}, 단일 행 계획 {s['cats']['single']['plan']}/{s['cats']['single']['rows']} (hybrid {b['single']['plan']}/{b['single']['rows']}) {'이상' if single_ok else '미만'}, "
                  f"P95 {percentile(s['latencies'], 18):.0f} ms {'≤' if p95_ok else '>'} 3000 ms"]
        verdict = "충족" if (not s["wrong"] and single_ok and p95_ok) else "미달"
        lines += [f"→ D10 B 조건 **{verdict}**."]
    else:
        lines.append("모든 변형에 잘못된 실행이 있어 선택 후보가 없다. D10 B 조건 **미달**.")

    if pick:
        lines += ["", f"## 틀린 행 ({pick}, 종단 결과 불일치)", "", "| 행 | 언어 | 구분 | 문장 | 예측 | 기대 |", "| --- | --- | --- | --- | --- | --- |"]
        for rid in summary[pick]["miss"]:
            row = by_id[rid]
            (decision, steps, cands), res = details[pick][rid]
            predicted = decision if decision != "plan" else " → ".join(f"{s['tool']}({next(iter(s['args'].values()), '')})" for s in steps)
            expected = row["expectedOutcome"]["status"] if not row["expectedPlan"] else " → ".join(f"{s['tool']}({next(iter(s['args'].values()))})" for s in row["expectedPlan"]) + f" [{row['expectedOutcome']['status']}]"
            flag = " **잘못된 실행**" if res["wrongExecution"] else ""
            lines.append(f"| {rid} | {row['language']} | {row['category']} | {row['text']} | {predicted}{flag} | {expected} |")
    lines += ["", "## 한계", "",
              "- 독립 문제 24개(번역 포함 72행). dev는 Claude가 썼고 예시도 같은 사람이 별도로 썼다. 변형은 사전 등록한 5개(1차 3개 + 2차 2개)로 끝났고 test는 쓰지 않았다.",
              "- 실패 주입(도시 로딩 실패·세션 변경·도시 권한)은 실행기 시뮬레이션이 처리하며 모델은 알지 못한다. 시뮬레이션은 `tools/validate_p4_set.py`의 규칙이다.",
              "- 아랍어는 번역기·LLM 기반이라 참고용이다.", ""]
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print("report written; pick =", pick, "| wrong:", {n: len(s["wrong"]) for n, s in summary.items()}, "| hybrid wrong:", len(b_wrong))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("check", "run", "report"))
    parser.add_argument("--output-dir", type=Path, nargs="+")
    parser.add_argument("--variants", default="V1,V2,V3,V4,V5")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--report", type=Path, default=ROOT / "data" / "v4" / "dev-reports" / "e21-planner-round2.md")
    args = parser.parse_args()
    if args.stage == "check":
        check()
    elif args.stage == "run":
        run(args.output_dir[0], [n for n in args.variants.split(",") if n in VARIANTS])
    else:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        report(args.output_dir, args.baseline, args.report)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
