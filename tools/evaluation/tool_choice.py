"""Measure tool choice with the code and declarations of the server: word rules, then the local model for the rest.

Needs the GPU, so stop the assistant first; 60 questions take about 35 s. A score counts the tool, the facility type and
the licence group, not the city or the park name.

    python tools/evaluation/tool_choice.py fresh asset map-commands
    python tools/evaluation/tool_choice.py --model B fresh
    python tools/evaluation/tool_choice.py red-zone
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
if not __package__:
    sys.path.insert(0, str(ROOT))

from app.agent import router  # noqa: E402
from app.agent.tool_choice import ToolChooser  # noqa: E402
from app.llm.llama_server import LlamaServer, MODELS  # noqa: E402
from app.tools.app_registry import load_apps, subject_tools  # noqa: E402

ROUTING = ROOT / "evaluation/agent-routing"
# Questions for the map planner and the knowledge cards: no tool may take them.
OTHER_PATHS = {"map-commands": ROOT / "evaluation/knowledge-answers/plan-regression.jsonl",
               "knowledge": ROOT / "evaluation/knowledge-answers/dev-questions.jsonl"}


def read_rows(name):
    path = OTHER_PATHS.get(name, ROUTING / f"{name}.jsonl")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        if name in OTHER_PATHS:
            row["expected"] = None
        elif name == "bvd-license" and row["expected"]:  # this older file names only the view
            row["expected"] = f"building_license_status:{row['expected']}"
    return rows


def label(kind, intent):
    if kind == "declared":
        return intent["tool"].name
    return {"asset": "aggregate_assets", "area": "park_area", "query": f"query_assets:{intent.get('type')}",
            "license": f"building_license_status:{intent.get('view')}"}[kind]


def by_rules(text, subjects):
    if subjects:
        return None
    payload = {"text": text}
    for kind, recognize in (("query", router.query_request), ("asset", router.asset_request),
                            ("area", router.park_area_request), ("license", router.license_request)):
        if intent := recognize(payload):
            return label(kind, intent)
    return None


def score(rows, choices):
    count = Counter()
    for row, choice in zip(rows, choices, strict=True):
        expected = row["expected"]
        count["hit" if expected and choice == expected else "missed" if expected and not choice else
              "wrong" if expected else "hijacked" if choice else "left"] += 1
    asked = sum(row["expected"] is not None for row in rows)
    return f"hit {count['hit']}/{asked}, wrong {count['wrong']}, hijacked {count['hijacked']}/{len(rows) - asked}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", default=["fresh"])
    parser.add_argument("--model", choices=MODELS, default="A")
    args = parser.parse_args()
    apps = load_apps()
    with LlamaServer(args.model, request_timeout=8) as model:
        chooser = ToolChooser(apps, apps, model)
        for name in args.names:
            rows, both, times = read_rows(name), [], []
            subjects = [subject_tools(apps, row["text"]) for row in rows]
            rules = [by_rules(row["text"], named) for row, named in zip(rows, subjects, strict=True)]
            for row, rule, named in zip(rows, rules, subjects, strict=True):
                start = perf_counter()
                chosen = None if rule else router.chosen_request(chooser, {"text": row["text"]}, named)
                if not rule:
                    times.append((perf_counter() - start) * 1000)
                both.append(rule or (label(*chosen) if chosen else None))
            times.sort()
            print(f"{name}: rules {score(rows, rules)} | rules, then model {score(rows, both)} | "
                  f"added p50 {times[len(times) // 2]:.0f} ms, p95 {times[int(len(times) * .95)]:.0f} ms", flush=True)
            for row, choice in zip(rows, both, strict=True):
                if choice != row["expected"]:
                    print(f"  {row['id']}: {choice}, expected {row['expected']}", flush=True)


if __name__ == "__main__":
    main()
