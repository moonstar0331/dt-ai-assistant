"""Measure the four baseline criteria on development inputs and compare them with a stored reference.

Runs the 30 knowledge questions and the 61 map-command regressions once through ``POST /plan`` with the local model
and a synthetic session. Locked evaluation sets are never read. The rows hold ids, outcomes and timings, no sentences.
"""

import argparse
from collections import Counter
from datetime import datetime
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "docs/baseline-rows-20261230.json"
MAX_ANSWER_P95_MS = 6000
# ``output`` (full steps and candidates) is compared only when the reference has it; docs/baseline-rows.json (2026-12-21) does not.
PLAN_FIELDS = ("status", "route", "decision", "steps", "output")


def latency(values):
    ordered = sorted(values)
    return {"n": len(ordered), "p50": round(median(ordered), 1) if ordered else None,
            "p95": round(ordered[ceil(0.95 * len(ordered)) - 1], 1) if ordered else None}


def summarize(dev, plan, expected_routes):
    positives = [row for row in dev if row["gold"]]
    return {
        "dev_n": len(dev),
        "dev_wrong_routes": [row["id"] for row in dev if row["type"] in expected_routes
                             and row["route"] != expected_routes[row["type"]]],
        "positives": len(positives),
        "positives_cited_gold": sum(row["decision"] == "answer" and bool(set(row["gold"]) & set(row["cited"]))
                                    for row in positives),
        "answer_latency_ms": latency([row["ms"] for row in dev if row["decision"] == "answer"]),
        "plan_n": len(plan),
        "plan_decisions": dict(sorted(Counter(row["decision"] for row in plan).items())),
        "plan_with_model_ms": latency([row["ms"] for row in plan if row["calls"]]),
        "plan_without_model_ms": latency([row["ms"] for row in plan if not row["calls"]]),
        "non_200": [row["id"] for row in dev + plan if row["status"] != 200],
    }


def plan_differences(old, new):
    """Ids whose outcome changed, or that exist on one side only."""
    before, after = ({row["id"]: row for row in rows} for rows in (old, new))
    return [key for key in sorted(before.keys() | after.keys())
            if key not in before or key not in after
            or any(before[key][field] != after[key].get(field) for field in PLAN_FIELDS if field in before[key])]


def dev_changes(old, new):
    """Development questions whose outcome moved. Informational: the pass criteria do not cover all of them."""
    before = {row["id"]: row for row in old}
    return [f"{row['id']}: {before[row['id']][field]} -> {row[field]} ({field})" for row in new if row["id"] in before
            for field in ("status", "route", "decision", "cited") if before[row["id"]][field] != row[field]]


def judge(reference, result):
    """The four pass criteria of docs/baseline.md as ``[(name, detail, passed)]``."""
    summary, target = result["summary"], reference["summary"]["positives_cited_gold"]
    p95 = summary["answer_latency_ms"]["p95"]
    changed = plan_differences(reference["plan"], result["plan"])
    scope = "인자까지 비교" if all("output" in row for row in reference["plan"]) else "도구 이름만 비교, 인자 미비교"
    same_questions = [row["id"] for row in reference["dev"]] == [row["id"] for row in result["dev"]]
    return [
        ("처리 경로 오판 0건", f"{len(summary['dev_wrong_routes'])}건 {summary['dev_wrong_routes'] or ''}".strip(),
         same_questions and not summary["dev_wrong_routes"]),
        (f"정답 카드 인용 {target}건 이상", f"{summary['positives_cited_gold']}/{summary['positives']}건",
         same_questions and summary["positives_cited_gold"] >= target),
        (f"지식 답변 P95 {MAX_ANSWER_P95_MS:,}ms 이하", f"{p95}ms", p95 is not None and p95 <= MAX_ANSWER_P95_MS),
        (f"지도 명령 회귀 행별 일치({scope})", f"차이 {len(changed)}/{summary['plan_n']}건 {changed or ''}".strip(),
         not changed),
    ]


def measure():
    import torch

    from app.agent.knowledge_answer import create_knowledge_index
    from app.agent.workflow import create_plan
    from app.api.routes import INFERENCE_TIMEOUT
    from app.llm.llama_server import LlamaServer
    from app.retrieval.knowledge_retrieval import CARDS, card_payloads
    from tools.evaluation.knowledge_answer_eval import (
        DEV, DEV_SHA256, FIXTURE, REGRESSION, REGRESSION_SHA256, ROUTES, MeasuredModel, body_for, checked_bytes,
        loopback, post)
    from tools.evaluation.knowledge_retrieval_eval import questions_from

    questions = questions_from(checked_bytes(DEV, DEV_SHA256), {path.stem for path, _ in card_payloads(CARDS)})
    commands = [json.loads(line) for line in checked_bytes(REGRESSION, REGRESSION_SHA256).splitlines() if line.strip()]
    fixture = json.loads(FIXTURE.read_bytes())
    torch.set_num_threads(6)
    index = create_knowledge_index()
    with LlamaServer("A", request_timeout=INFERENCE_TIMEOUT) as llama:
        model, trace = MeasuredModel(llama), {}
        with loopback(create_plan(model, index, observe=trace.update)) as port:
            def ask(text, state=None):
                trace.clear()
                before = model.calls
                status, reply, elapsed = post(port, body_for(fixture, text, state))
                common = {"status": status, "route": trace.get("route"),
                          "decision": reply.get("decision") or reply.get("error"),
                          "calls": model.calls - before, "ms": round(elapsed, 1)}
                return reply, common

            dev, plan = [], []
            for row in questions:
                reply, common = ask(row.text)
                dev.append({"id": row.id, "type": row.type, "lang": row.lang, "gold": sorted(row.gold), **common,
                            "reason": reply.get("reason"),
                            "cited": [source["id"] for source in reply.get("sources", [])],
                            "prompt_tokens": trace.get("prompt_tokens"), "cause": trace.get("cause")})
            print(f"지식 질문 {len(dev)}건 완료", flush=True)
            for row in commands:
                reply, common = ask(row["text"], row["state"])
                steps = reply.get("steps")  # absent when the request failed
                plan.append({"id": row["id"], **common,
                             "steps": None if steps is None else [step["tool"] for step in steps],
                             "output": {"steps": steps, "candidates": reply.get("candidates")}})
            print(f"지도 명령 {len(plan)}건 완료", flush=True)
    return {"measuredAt": datetime.now().astimezone().isoformat(timespec="seconds"),
            "summary": summarize(dev, plan, ROUTES), "dev": dev, "plan": plan}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=REFERENCE, help="비교할 기준 결과")
    parser.add_argument("--output", type=Path, help="새 결과 파일(기본: .ai-poc/baseline-<시각>.json). 덮어쓰지 않는다")
    parser.add_argument("--rows", type=Path, help="측정하지 않고 이미 저장한 결과를 판정한다")
    args = parser.parse_args(argv)
    if args.rows and args.output:
        parser.error("--rows 와 --output 은 함께 쓸 수 없습니다.")
    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    if args.rows:
        result = json.loads(args.rows.read_text(encoding="utf-8"))
    else:
        output = args.output or ROOT / f".ai-poc/baseline-{datetime.now():%Y%m%d-%H%M%S}.json"
        if output.exists():
            parser.error(f"이미 있는 파일입니다: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        result = measure()
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
        print(f"저장: {output}")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=1))
    verdicts = judge(reference, result)
    for name, detail, passed in verdicts:
        print(f"[{'충족' if passed else '미달'}] {name}: {detail}")
    for change in dev_changes(reference["dev"], result["dev"]):
        print(f"[참고] 지식 질문 변화 {change}")
    return 0 if all(passed for _, _, passed in verdicts) else 1


if __name__ == "__main__":
    raise SystemExit(main())
