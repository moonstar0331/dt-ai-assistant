"""Quick dev-only check of the F1 prompt (K1 + a dictionary-computed cityNames line). Prints a summary; no test data."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.agent import map_planner as mp  # noqa: E402
from tools import planner_catalog_experiment as pc  # noqa: E402
from tools import planner_experiment as pe  # noqa: E402
from app.llm.llama_server import LlamaServer  # noqa: E402


def main():
    layer_pool, basemaps, services, _ = pc.pools()
    rows = pe.read_jsonl(pe.DEV)
    ranks = pc.rank_all([r["text"] for r in rows], layer_pool)
    as_items = lambda d: [{"key": k, "names": list(v)} for k, v in d.items()]
    examples = pe.load_examples()[:9]
    B, S = dict.fromkeys(basemaps), dict.fromkeys(services)
    cats = defaultdict(Counter)
    wrong, miss, lat = [], [], []
    with LlamaServer("A") as server:
        for row in rows:
            keys = ranks[row["text"]][:mp.LAYER_CANDIDATES]
            block = mp.candidate_block([{"key": k, "names": list(layer_pool[k])} for k in keys], as_items(basemaps), as_items(services))
            messages = [{"role": "system", "content": mp.system_prompt(block)}]
            for e in examples:
                messages += [{"role": "user", "content": mp.user_message(e["text"], e["state"])},
                             {"role": "assistant", "content": json.dumps(e["output"], ensure_ascii=False, separators=(",", ":"))}]
            messages.append({"role": "user", "content": mp.user_message(row["text"], pe.state_of(row))})
            completion = server.complete(messages, pe.SCHEMA)
            parsed = pc.validated(pe.parse_plan(completion.reply), keys, B, S) or ("no_action", [], [])
            res = pe.judge(row, *parsed)
            for key in (row["category"], "ALL"):
                cats[key]["rows"] += 1
                cats[key]["plan"] += res["planMatch"]
                cats[key]["outcome"] += res["outcomeMatch"]
            if res["wrongExecution"]:
                wrong.append(row["id"])
            if not res["outcomeMatch"]:
                miss.append(row["id"])
            lat.append(completion and 0)
    c = cats
    print("F1 dev v4: outcome", f"{c['ALL']['outcome']}/{c['ALL']['rows']}", "plan", f"{c['ALL']['plan']}/{c['ALL']['rows']}",
          "| single", f"{c['single']['plan']}/18", "multi", f"{c['multi']['plan']}/24", "blocked", f"{c['blocked']['plan']}/18", "hold", f"{c['hold']['plan']}/12",
          "| wrong executions:", len(wrong), wrong, "| miss:", miss)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
