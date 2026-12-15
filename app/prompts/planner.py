"""Prompt templates, examples, and output contract for the map planner."""

import json
from pathlib import Path

from app.tools.registry import Registry

PROMPTS = Path(__file__).resolve().with_name("map_planner")
EXAMPLES = PROMPTS / "examples.json"
EXTRA_EXAMPLES = PROMPTS / "examples_extra.json"

CITIES = ("002001", "003001")
# The frozen experiment imports these dictionaries for its original single-argument tools.
LEGACY_INPUTS = {feature["id"]: feature["input"][0] for feature in Registry.load().features
                 if len(feature["input"]) == 1 and (feature.get("intent") or feature["id"] == "asset.selectCity")}
ARG_NAME = {tool: field["name"] for tool, field in LEGACY_INPUTS.items()}
ASSET_SERVICE = "S1"
ASSET_TOOLS = {"asset.selectCity", "asset.setFacilityType"}

DECISIONS = ("plan", "ask_user", "refuse", "no_action")
SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"enum": list(DECISIONS)},
        "steps": {"type": "array", "maxItems": 4, "items": {
            "type": "object",
            "properties": {"tool": {"enum": sorted(ARG for ARG in ARG_NAME)},
                           "args": {"type": "object", "additionalProperties": {"type": "string"}}},
            "required": ["tool", "args"], "additionalProperties": False}},
        "candidates": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["decision", "steps", "candidates"], "additionalProperties": False,
}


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
