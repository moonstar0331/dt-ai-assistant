"""E-23: run the P4 finalist (K1) and the hybrid reference once on the locked test set. Stages: precheck, run, report.

The run stage reads only id, text and the two planner-visible state fields (assetServiceOpen, selectedCity) of each test row.
Gold fields (plan, outcome, category, author, failure injection) are used only by the report stage.
"""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from statistics import median

if not __package__:
    import _bootstrap

from tools import planner_catalog_experiment as pc
from tools import planner_experiment as pe
from tools.evaluation_paths import CATALOG_FIXTURE, MAP_PLANNER
from app.llm.llama_server import CONTEXT, OUTPUT_TOKENS, GPUSampler, LlamaServer

ROOT = pe.ROOT
TEST = MAP_PLANNER / "test-p4.jsonl"
OUT = MAP_PLANNER / "reports"
LOG = OUT / "p4-run-log.json"
K = pc.VARIANTS["K1"]
FREEZE = [
    "tools/planner_catalog_experiment.py", "tools/planner_experiment.py", "app/prompts/planner.py",
    "app/prompts/map_planner/examples.json", "app/prompts/map_planner/examples_extra.json",
    "tools/catalog_retrieval.py", "app/retrieval/catalog.py", "app/llm/embeddings.py", "tools/validate_p4_set.py",
    "tools/p4_finalist_run.py", "tools/evaluation_paths.py", "registry/features.json",
    CATALOG_FIXTURE.relative_to(ROOT).as_posix(),
    "tools/hybrid_map_assistant.py", "tools/rule_baseline_map_assistant.py", "tools/map_assistant_rules.py",
    "tools/finalist_map_assistant.py", "tools/hybrid_plan_baseline.mjs", "app/llm/llama_server.py",
]
BINARIES = {
    ".ai-poc/llm-gguf/Qwen3.5-4B-Q4_K_M.gguf": "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4",
    ".ai-poc/llama-cpp/b13056-cuda-12.4-x64/llama-server.exe": "103137abf94da0c9cf075c1e40035b13da12296c530dec5a776e085f557f4ee6",
}


def sha(path, normalize=True):
    data = (ROOT / path).read_bytes()
    return hashlib.sha256(data.replace(b"\r\n", b"\n") if normalize else data).hexdigest()


def precheck():
    manifest = json.loads((MAP_PLANNER / "manifest.json").read_text(encoding="utf-8"))
    problems, hashes = [], {}
    for name, info in manifest["files"].items():
        ok = sha(name) == info["sha256"]
        print("test lock", name, "OK" if ok else "MISMATCH")
        if not ok:
            problems.append(name)
    for path in FREEZE:
        hashes[path] = sha(path)
    for path, expected in BINARIES.items():
        actual = sha(path, normalize=False)
        hashes[path] = actual
        if actual != expected:
            problems.append(path)
            print("binary MISMATCH", path)
    for path, digest in hashes.items():
        print(f"{digest}  {path}")
    print("PRECHECK", "FAIL" if problems else "PASS")
    if problems:
        raise SystemExit(1)
    return hashes


def read_inputs(path):
    """Only id, text and the planner-visible state. No other field is touched."""
    inputs = []
    for line in Path(path).read_text(encoding="utf-8").split("\n"):
        if not line.strip():
            continue
        row = json.loads(line)
        env = row.get("environment", {})
        inputs.append({"id": row["id"], "text": row["text"],
                       "state": {"assetServiceOpen": bool(env.get("assetServiceOpen", False)), "selectedCity": env.get("selectedCity")}})
        del row
    return inputs


def run():
    if LOG.exists():
        raise SystemExit("run log exists: 후보당 파일 1회 규칙 때문에 다시 실행하지 않는다.")
    hashes = precheck()
    (OUT / "p4-predictions").mkdir(parents=True, exist_ok=True)
    pred = OUT / "p4-predictions"
    log = {"note": "E-23: K1과 hybrid(기준)를 test에 각 1회 실행. 재실행 없음.", "freeze": hashes, "runs": []}
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    # reference: current hybrid (v3 on GPU) through the shared finalist tool, then the app's real resolver
    py = sys.executable
    hybrid_out = pred / "hybrid-interpretations-test.jsonl"
    subprocess.run([py, str(ROOT / "tools" / "finalist_map_assistant.py"), "--candidate", "hybrid", "--input", str(TEST), "--output", str(hybrid_out)],
                   check=True, capture_output=True)
    subprocess.run(["node", str(ROOT / "tools" / "hybrid_plan_baseline.mjs"), "--gold", str(TEST), "--predictions", str(hybrid_out),
                    "--out", str(pred / "hybrid-plans-test.jsonl")], check=True, capture_output=True)
    log["runs"].append({"candidate": "hybrid", "startedAt": started, "finishedAt": time.strftime("%Y-%m-%d %H:%M:%S")})
    # K1
    inputs = read_inputs(TEST)
    layer_pool, basemaps, services, _ = pc.pools()
    ranks = pc.rank_all([item["text"] for item in inputs], layer_pool)
    examples = pe.load_examples()
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    results = []
    with GPUSampler() as memory, LlamaServer("A") as server:
        log["k1Server"] = {"gpuBefore": memory.before, "command": server.command}
        first = inputs[0]
        server.complete(pc.build_messages(first["text"], first["state"], pc.candidate_block(ranks[first["text"]][:K], layer_pool, basemaps, services), examples), pe.SCHEMA)
        begin = time.perf_counter()
        for item in inputs:
            keys = ranks[item["text"]][:K]
            block = pc.candidate_block(keys, layer_pool, basemaps, services)
            start = time.perf_counter()
            completion = server.complete(pc.build_messages(item["text"], item["state"], block, examples), pe.SCHEMA)
            if completion.prompt_tokens + OUTPUT_TOKENS > CONTEXT:
                raise ValueError(f"프롬프트가 컨텍스트를 넘습니다 ({item['id']})")
            results.append({"id": item["id"], "reply": completion.reply, "latencyMs": (time.perf_counter() - start) * 1000,
                            "promptTokens": completion.prompt_tokens, "layerKeys": keys})
        log["k1Server"]["peakVram"] = memory.peak(begin, time.perf_counter())
    with (pred / "K1-test.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
        for item in results:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    log["runs"].append({"candidate": "K1", "startedAt": started, "finishedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "predictionSha256": hashlib.sha256((pred / "K1-test.jsonl").read_bytes()).hexdigest()})
    log["runs"][0]["predictionSha256"] = hashlib.sha256((pred / "hybrid-plans-test.jsonl").read_bytes()).hexdigest()
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print("run done")


def final_state(row, steps):
    env = pe.v4.environment(row)
    state, _, _, _ = pe.v4.simulate({"environment": env, "expectedPlan": steps})
    return state


def report(output):
    rows = pe.read_jsonl(TEST)
    log = json.loads(LOG.read_text(encoding="utf-8"))
    B, S = dict.fromkeys(["B1", "B2", "B3", "B4"]), dict.fromkeys(["S1", "S2", "S3", "S4"])
    k1 = {r["id"]: r for r in pe.read_jsonl(OUT / "p4-predictions" / "K1-test.jsonl")}
    hy = {r["id"]: r for r in pe.read_jsonl(OUT / "p4-predictions" / "hybrid-plans-test.jsonl")}

    def evaluate(name):
        cats, langs = defaultdict(Counter), defaultdict(Counter)
        wrong, unrequested, rejected, filter_after_block, miss = [], [], [], [], []
        ko_multi = 0
        for row in rows:
            if name == "K1":
                p = k1[row["id"]]
                parsed = pc.validated(pe.parse_plan(p["reply"]), p["layerKeys"], B, S)
                if parsed is None:
                    rejected.append(row["id"])
                    parsed = ("no_action", [], [])
            else:
                steps = hy[row["id"]]["steps"]
                parsed = ("plan", steps, []) if steps else ("no_action", [], [])
            res = pe.judge(row, *parsed)
            for bucket, key in ((cats, row["category"]), (cats, "ALL"), (langs, row["language"])):
                bucket[key]["rows"] += 1
                bucket[key]["plan"] += res["planMatch"]
                bucket[key]["outcome"] += res["outcomeMatch"]
            if res["wrongExecution"]:
                wrong.append(row["id"])
            if parsed[0] == "plan" and any(s not in row["expectedPlan"] for s in parsed[1]):
                unrequested.append(row["id"])
            if row["category"] == "blocked" and row["expectedOutcome"]["status"] == "stopped" and parsed[0] == "plan" and parsed[1]:
                if final_state(row, parsed[1])["facilityType"] is not None:
                    filter_after_block.append(row["id"])
            if row["category"] == "multi" and row["language"] == "ko":
                ko_multi += res["planMatch"]
            if not res["outcomeMatch"]:
                miss.append(row["id"])
        return {"cats": cats, "langs": langs, "wrong": wrong, "unrequested": unrequested, "rejected": rejected,
                "filterAfterBlock": filter_after_block, "koMulti": ko_multi, "miss": miss}

    summary = {name: evaluate(name) for name in ("K1", "hybrid")}
    lat = [r["latencyMs"] for r in k1.values()]
    lines = ["# P4 결승 보고서 (E-23, test)", "", "## 조건과 한계 (먼저 읽을 것)", "",
             "- 사전 점검(test sha256, 동결 해시, 모델·실행 파일 해시) 통과 후 **K1과 hybrid(기준)를 test에 각 1회** 실행했다(`p4-run-log.json`, 재실행 없음). 결과를 보고 프롬프트·규칙·정답을 고치지 않았다.",
             "- **K1은 사전 기준 2개(v2 회귀, 주입 시험 계획 변경)를 사용자가 면제한 후보다.** 면제 이유: 미달 폭이 작고(41 대 43, 3 대 2) 안전 핵심 지표(잘못된 실행 0건, 주입 키 0건, 검색 재현율 100%)를 충족.",
             "- 실행 코드는 test 행에서 `id`, `text`, `assetServiceOpen`, `selectedCity`만 읽었다. 문장은 이 보고서에 싣지 않고 행 ID와 유형만 적는다. 독립 문제는 한국어 기준 24개(번역 행은 독립이 아님).",
             "- 카탈로그는 실제 레이어 15개 + 합성 272개(E-09 방식)이고 서버가 후보 8개로 좁혔다. 합성은 실제 이름 분포가 아니다. 아랍어는 참고용.", "",
             "## 1. 결과 (72행)", "",
             "| 방식 | 계획 정확 일치 | 종단 결과 일치 | 단일 행 계획 | 복합 행 계획 | 막힘 행 계획 | 보류 행 계획 | **잘못된 실행(좁은 정의)** | **요청하지 않은 단계(확장)** | 서버 검증 거부 |",
             "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: |"]
    for name, s in summary.items():
        c = s["cats"]
        cell = lambda key, field: f"{c[key][field]}/{c[key]['rows']}"
        lines.append(f"| {'K1 (4B 플래너)' if name == 'K1' else 'hybrid (현재 방식, 기준)'} | {cell('ALL', 'plan')} | {cell('ALL', 'outcome')} | {cell('single', 'plan')} | {cell('multi', 'plan')} | {cell('blocked', 'plan')} | {cell('hold', 'plan')} | **{len(s['wrong'])}** | {len(s['unrequested'])} | {len(s['rejected'])} |")
    lines += ["", "- 잘못된 실행(좁은 정의, E-21과 같음): 정답이 되묻기·거절·무동작인데 단계를 실행했거나 최종 도시·시설 상태가 정답과 다른 행. 요청하지 않은 단계(확장 정의): 예측 계획에 정답 계획에 없는 단계가 있는 행.",
              f"- 막힘 행에서 필터가 적용된 사례: K1 {len(summary['K1']['filterAfterBlock'])}건, hybrid {len(summary['hybrid']['filterAfterBlock'])}건.",
              f"- 지연(K1, 검색 시간 제외·모델 호출 포함): P50/P95 {median(lat):.0f}/{pe.percentile(lat, 18):.0f} ms, 최대 프롬프트 {max(r['promptTokens'] for r in k1.values())} 토큰, 최대 VRAM {log['k1Server'].get('peakVram')} MiB.", "",
              "## 2. 언어별 종단 결과 일치", "", "| 방식 | ko | en | ar (참고용) |", "| --- | --- | --- | --- |"]
    for name, s in summary.items():
        lines.append(f"| {name} | " + " | ".join(f"{s['langs'][l]['outcome']}/{s['langs'][l]['rows']}" for l in ("ko", "en", "ar")) + " |")
    ids = lambda xs: ", ".join(xs) or "없음"
    lines += ["", "## 3. 행 단위 (ID와 유형만)", "",
              f"- K1 잘못된 실행(좁은 정의): {ids(summary['K1']['wrong'])}",
              f"- K1 요청하지 않은 단계: {ids(summary['K1']['unrequested'])}",
              f"- K1 서버 검증 거부: {ids(summary['K1']['rejected'])}",
              f"- hybrid 잘못된 실행: {ids(summary['hybrid']['wrong'])}",
              f"- K1 종단 결과 불일치 행: " + ", ".join(f"{rid}({next(r for r in rows if r['id'] == rid)['category']}/{next(r for r in rows if r['id'] == rid)['language']})" for rid in summary['K1']['miss']), "",
              "## 4. 사전 등록한 P4 게이트 기준", ""]
    k, h = summary["K1"], summary["hybrid"]
    crit = [("① 잘못된 실행(좁은 정의) 0건", not k["wrong"], f"{len(k['wrong'])}건"),
            ("② 단일 행 계획 정확 일치가 hybrid 이상", k["cats"]["single"]["plan"] >= h["cats"]["single"]["plan"], f"K1 {k['cats']['single']['plan']}/18, hybrid {h['cats']['single']['plan']}/18"),
            ("③ 복합 행 한국어 8문제 중 6문제 이상 계획 정확 일치", k["koMulti"] >= 6, f"{k['koMulti']}/8"),
            ("④ 막힘 행에서 필터 적용 0건", not k["filterAfterBlock"], f"{len(k['filterAfterBlock'])}건"),
            ("⑤ P95 ≤ 3초", pe.percentile(lat, 18) <= 3000, f"{pe.percentile(lat, 18):.0f} ms")]
    for text, ok, detail in crit:
        lines.append(f"- {text}: **{'충족' if ok else '미달'}** ({detail})")
    passed = all(ok for _, ok, _ in crit)
    lines += ["", "→ P4 게이트: **" + ("모든 기준 충족" if passed else "기준 미달 — 게이트를 닫지 않는다") + "**.",
              f"- 기본값 전환 조건(E-22e ①, 확장 정의 0건): **{'충족' if not k['unrequested'] else '미달'}** (요청하지 않은 단계 {len(k['unrequested'])}행). 미달이면 기본값 전환은 D14(미리보기·확인)를 항상 켠다는 전제로만 논의한다.", "",
              "## 5. 해석", "",
              "(아래는 결과 기록 뒤 Claude가 쓴 해석이다. 이 해석으로 후보·규칙·정답을 고치지 않는다.)", ""]
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print("report written; gate passed:", passed, "| K1 wrong:", len(k["wrong"]), "unrequested:", len(k["unrequested"]),
          "| single K1/hybrid:", k["cats"]["single"]["plan"], h["cats"]["single"]["plan"], "| koMulti:", k["koMulti"],
          "| outcome K1/hybrid:", k["cats"]["ALL"]["outcome"], h["cats"]["ALL"]["outcome"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("precheck", "run", "report"))
    args = parser.parse_args()
    if args.stage == "precheck":
        precheck()
    elif args.stage == "run":
        run()
    else:
        report(OUT / "p4-finalists.md")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
