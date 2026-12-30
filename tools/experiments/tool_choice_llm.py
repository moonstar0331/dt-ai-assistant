"""Measure tool choice by the local model on evaluation/agent-routing (roadmap stage 7-3). Not used by the server.

The model names a tool and two conditions of the question. Code refuses a condition that the tool cannot answer, so an
ignored year or district does not become a wrong figure. Needs the GPU: stop the assistant first, about 35 s per 64 rows.

    python tools/experiments/tool_choice_llm.py fresh asset
"""

from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from app.agent import router  # noqa: E402
from app.llm.llama_server import LlamaServer  # noqa: E402
from app.tools.app_registry import load_apps  # noqa: E402

DESCRIPTIONS = {tool.name: tool.description for app in load_apps().values() for tool in app.tools.values()}
DESCRIPTIONS["search_parks"] = "Find one park and show the ready-made area around it."
GROUPS = ["none", "facility_type", "municipality", "building_purpose", "other"]
# tool: (when to use it, what it does not have, groupings it can answer). A declaration would carry these.
TOOLS = {
    "aggregate_assets": (
        "Use it for the number of facilities of all types together.",
        "beds, students, staff, size, names",
        ["facility_type", "none"]),
    "park_statistics": (
        "Use it for the total number of parks.",
        "size, names, facilities inside a park",
        ["none"]),
    "query_assets": (
        "Use it for how many schools, hospitals, parks or mosques each municipality has, or which municipality has the most.",
        "beds, students, staff, size, population",
        ["municipality"]),
    "search_parks": (
        "Use it when the user wants to see the area around, near or served by one park on the map. Not for a list of parks, their locations or their size.",
        "other places than parks",
        ["none"]),
    "building_license_status": (
        "Use it for how many buildings, or what share of the buildings, have or lack a licence or permit.",
        "the number of licences or permits issued, applications, processing time, violations, height, floors, map layers",
        ["building_purpose", "none"]),
}
# question, tool, grouping, limited to a period. Some differ from a development question (bvd-license,
# asset) only by the city, so only a set written afterwards shows how the model does on new wording.
EXAMPLES = [
    ("자산 종류별 개수", "aggregate_assets", "facility_type", False),
    ("병원이 많은 지자체 순위", "query_assets", "municipality", False),
    ("병원 침대 수를 지자체별로", "none", "municipality", False),
    ("메디나의 인허가 없는 건물 수", "building_license_status", "none", False),
    ("올해 발급된 건축 허가 수", "none", "none", True),
    ("동별 건물 허가 현황", "building_license_status", "other", False),
    ("지난달 건물 인허가 현황", "building_license_status", "none", True),
    ("메카 공원 총 개수", "park_statistics", "none", False),
    ("licensed buildings in Madinah by purpose", "building_license_status", "building_purpose", False),
    ("building licences by municipality", "building_license_status", "municipality", False),
    ("turn on the school layer", "none", "none", False),
    ("building violations by type", "none", "other", False),
    ("park catchment area", "search_parks", "none", False),
    ("park sizes by municipality", "none", "municipality", False),
    ("عدد المدارس حسب البلدية", "query_assets", "municipality", False),
    ("المباني بدون رخصة حسب الغرض", "building_license_status", "building_purpose", False),
    ("كيف أستخدم هذه الخدمة؟", "none", "none", False),
    ("عدد الرخص الصادرة", "none", "none", False),
    ("وضع تراخيص المباني في مكة", "building_license_status", "none", False),
    ("اعرض المستشفيات على الخريطة", "none", "none", False),
]
SYSTEM = (
    "You choose which data tool answers a question about a Saudi city. Questions are in Korean, English or Arabic.\n"
    "Choose a tool only if its result directly contains the figure or area the user asks for. Otherwise choose \"none\".\n"
    "Choose \"none\" for: showing, hiding or styling map layers, showing places on the map, moving the map, opening a service or screen, how to use something, what a word or field means, where data comes from, and any figure the tools do not have.\n"
    "\nTools:\n"
    + "\n".join(f"- {name}: {DESCRIPTIONS[name]} {use} It does not have: {lacks}." for name, (use, lacks, _) in TOOLS.items())
    + "\n\n"
    + "Also write what the question asks for:\n"
    + "- \"group_by\": how the figures are divided. \"other\" for a district, neighbourhood, zone, licence type, year, month, school or anything not listed. \"none\" if they are not divided. Naming one city (Madinah, Makkah) does not divide the figures: that is \"none\".\n"
    + "- \"period\": true if the question limits the figures to a year, month or other time."
)
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["group_by", "period", "tool"],
    "properties": {"group_by": {"type": "string", "enum": GROUPS}, "period": {"type": "boolean"},
                   "tool": {"type": "string", "enum": [*TOOLS, "none"]}},
}


def messages(text):
    result = [{"role": "system", "content": SYSTEM}]
    for question, tool, group, period in EXAMPLES:
        reply = json.dumps({"group_by": group, "period": period, "tool": tool}, separators=(",", ":"))
        result += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
    return [*result, {"role": "user", "content": text}]


def license_view(normalized, by_purpose):
    return "summary" if not by_purpose else "unlinked" if router.UNLINKED.search(normalized) else "linked"


def by_rules(text):
    """The choice of the server today."""
    payload = {"text": text}
    if query := router.query_request(payload):
        return f"query_assets:{query['type']}"
    if router.asset_request(payload):
        return "aggregate_assets"
    if router.park_area_request(payload):
        return "park_area"
    found = router.license_request(payload)
    return f"building_license_status:{found['view']}" if found else None


def by_model(reply, text):
    """Turn the reply of the model into a choice, or ``None`` for the existing path."""
    name, normalized = reply["tool"], router.routing_text(text)
    route = router.route_normalized(normalized)
    # The existing path already answers the number of parks.
    if (name in ("none", "park_statistics") or reply["period"] or reply["group_by"] not in TOOLS[name][2]
            or route == "api_notice"):
        return None
    if name == "building_license_status":
        if router.OTHER_LICENSE_FIGURES.search(normalized):
            return None
        return f"{name}:{license_view(normalized, reply['group_by'] == 'building_purpose')}"
    if router.OTHER_FACILITY_FIGURES.search(normalized):
        return None
    if name == "search_parks":
        return "park_area" if route == "plan" else None  # it draws on the map
    if name == "query_assets":
        kinds = [kind for kind, pattern in router.TYPE_WORDS.items() if pattern.search(normalized)]
        return f"{name}:{kinds[0]}" if len(kinds) == 1 else None
    return name


def read_rows(name):
    path = ROOT / "evaluation/agent-routing" / f"{name}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if name == "bvd-license":  # this older file names only the view
        for row in rows:
            row["expected"] = row["expected"] and f"building_license_status:{row['expected']}"
    return rows


def score(rows, choices):
    count = Counter()
    for row, choice in zip(rows, choices, strict=True):
        expected = row["expected"]
        count["hit" if expected and choice == expected else "missed" if expected and not choice else
              "wrong" if expected else "hijacked" if choice else "left"] += 1
    asked = sum(row["expected"] is not None for row in rows)
    return (f"hit {count['hit']}/{asked}, wrong {count['wrong']}, "
            f"hijacked {count['hijacked']}/{len(rows) - asked}")


def main(names):
    with LlamaServer("A", request_timeout=8) as model:
        for name in names:
            rows = read_rows(name)
            rules, both, replies, times = [by_rules(row["text"]) for row in rows], [], [], []
            for row, rule in zip(rows, rules, strict=True):
                start = perf_counter()
                reply = json.loads(model.complete(messages(row["text"]), SCHEMA, max_tokens=60).reply)
                times.append((perf_counter() - start) * 1000)
                replies.append(reply)
                both.append(rule or by_model(reply, row["text"]))
            print(f"{name}: rules {score(rows, rules)} | rules, then model {score(rows, both)} | "
                  f"model p50 {sorted(times)[len(times) // 2]:.0f} ms")
            for row, choice, reply in zip(rows, both, replies, strict=True):
                if choice != row["expected"]:
                    print(f"  {row['id']}: {choice}, expected {row['expected']}, model {reply}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["fresh"])
