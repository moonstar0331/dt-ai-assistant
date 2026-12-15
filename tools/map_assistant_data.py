"""Split the T02 examples and score map assistant predictions."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


POC_DIRECTORY = Path(__file__).resolve().parents[1]
V1_DATA = POC_DIRECTORY / "data" / "archive" / "v1"
NO_ACTION = {"MULTIPLE_ACTIONS", "UNSUPPORTED"}
LAYER_INTENTS = {"SHOW_LAYER", "HIDE_LAYER", "FLY_TO_LAYER"}
INTENTS = LAYER_INTENTS | {"SELECT_BASEMAP", "OPEN_SERVICE", "SET_ASSET_TYPE"} | NO_ACTION
VALIDATION_GROUPS = {
    "show-building-category", "show-jeddah-request", "hide-orthophoto-category",
    "fly-jeddah-request", "basemap-streets", "basemap-missing", "service-visibility",
    "asset-type-hospital-tab", "multi-filter-types", "unsupported-export",
    "unsupported-bare-show",
}
TEST_GROUPS = {
    "show-riyadh-enable", "hide-riyadh-from-view", "fly-riyadh-center", "multi-layer-on-off",
    "show-orthophoto-overlay", "fly-orthophoto-area", "multi-basemap-fly", "hide-earlier-layer",
    "show-layer-missing", "basemap-light", "service-sunlight", "asset-type-mosques",
    "unsupported-permissions", "unsupported-explanation",
}
TEST_LAYER_NAMES = {
    "Riyadh Khuzam Buildings": ("Riyadh Khuzam", "리야드 쿠잠"),
    "Madinah Orthophoto": ("Madinah Orthophoto", "메디나 정사영상"),
}
KEYWORDS = (
    ("UNSUPPORTED", ("켜지 마", "don't", "하지 마", "몇 개", "how many", "권한", "permission", "삭제", "delete", "csv")),
    ("MULTIPLE_ACTIONS", ("열고", "끄고", "바꾸고", "다음", " then ", " both ", " and ", "동시에")),
    ("SELECT_BASEMAP", ("배경", "basemap", "background")),
    ("FLY_TO_LAYER", ("위치로", "옮겨", "fly to", "center the view", "move the map")),
    ("HIDE_LAYER", ("꺼", "숨겨", "안 보이게", "hide", "turn off", "switch off")),
    ("OPEN_SERVICE", ("열어", "들어가", "open", "launch")),
    ("SET_ASSET_TYPE", ("시설", "공원만", "facility", "facilities", "only parks")),
    ("SHOW_LAYER", ("보여", "켜", "띄워", "show", "display", "enable", "turn on")),
)


def read_rows(path):
    rows = {}
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            try:
                row = json.loads(line)
                row_id = row["id"]
                if not isinstance(row_id, str) or not row_id or row_id in rows:
                    raise ValueError("missing, invalid, or duplicate id")
                rows[row_id] = row
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"{path}:{line_number}: {error}") from error
    if not rows:
        raise ValueError(f"No rows in {path}")
    return rows


def jsonl(rows):
    return "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)


def folded(text):
    return "".join(text.casefold().split())


def split_dataset(source, output_dir):
    rows = read_rows(source)
    observed_groups = {row["groupId"] for row in rows.values()}
    if VALIDATION_GROUPS & TEST_GROUPS or (VALIDATION_GROUPS | TEST_GROUPS) - observed_groups:
        raise ValueError("Check the curated validation and test groups against the source dataset")

    splits = {"train": [], "validation": [], "test": []}
    groups_by_text = {}
    for row in rows.values():
        group = row["groupId"]
        if groups_by_text.setdefault(folded(row["text"]), group) != group:
            raise ValueError(f"Duplicate sentence in different groups: {row['id']}")
        split = "train"
        if group in TEST_GROUPS:
            split = "test"
        elif group in VALIDATION_GROUPS:
            split = "validation"
        splits[split].append(row)

    expected_coverage = {(language, intent) for language in ("ko", "en") for intent in INTENTS}
    for split, items in splits.items():
        if not expected_coverage.issubset((row["language"], row["intent"]) for row in items):
            raise ValueError(f"{split} must cover all intents in both languages")

    held_out_ids = {}
    for name, aliases in TEST_LAYER_NAMES.items():
        alias_keys = tuple(folded(alias) for alias in aliases)
        matching_ids = {
            row_id for row_id, row in rows.items()
            if any(alias in folded(row["text"]) for alias in alias_keys)
        }
        named_ids = [row["id"] for row in splits["test"] if row["id"] in matching_ids and row["target"]["kind"] == "named"]
        if not named_ids or matching_ids - {row["id"] for row in splits["test"]}:
            raise ValueError(f"Expected all mentions of {name} in the test split")
        held_out_ids[name] = named_ids

    manifest = {"source_sha256": sha256(jsonl(rows.values()).encode("utf-8")).hexdigest(),
                "held_out_layer_examples": held_out_ids, "splits": {}}
    for split, items in splits.items():
        manifest["splits"][split] = {
            "rows": len(items),
            "groups": len({row["groupId"] for row in items}),
            "languages": dict(sorted(Counter(row["language"] for row in items).items())),
            "intents": dict(sorted(Counter(row["intent"] for row in items).items())),
        }

    output_dir.mkdir(parents=True, exist_ok=True)
    for split, items in splits.items():
        (output_dir / f"{split}.jsonl").write_text(jsonl(items), encoding="utf-8", newline="\n")
    (output_dir / "split-manifest.json").write_text(report_json(manifest), encoding="utf-8", newline="\n")
    return manifest


def target_key(target):
    kind = target["kind"]
    if kind == "none":
        if "text" in target:
            raise ValueError("target.text is only allowed when there is a target")
        return kind, ""
    if kind not in {"named", "previous_layer"} or not isinstance(target["text"], str) or not target["text"].strip():
        raise ValueError(f"Invalid target: {target}")
    return kind, target["text"]


def is_action_candidate(intent, target):
    kind, _ = target
    return intent not in NO_ACTION and (kind == "named" or kind == "previous_layer" and intent in LAYER_INTENTS)


def evaluate(gold, predictions):
    missing, extra = gold.keys() - predictions.keys(), predictions.keys() - gold.keys()
    if missing or extra:
        raise ValueError(f"Prediction ids do not match. Missing: {sorted(missing)}, extra: {sorted(extra)}")

    expected = Counter()
    predicted = Counter()
    correct = Counter()
    target_matches = spans = span_matches = joint = must_hold = 0
    false_action_ids = []
    for row_id, row in gold.items():
        prediction = predictions[row_id]
        intent = row["intent"]
        if intent not in INTENTS:
            raise ValueError(f"Unknown gold intent on {row_id}: {intent}")
        target = target_key(row["target"])
        expected[intent] += 1
        has_span = target[0] != "none"
        spans += has_span
        hold = not is_action_candidate(intent, target)
        must_hold += hold
        # A malformed generated response is a wrong answer, even for a gold UNSUPPORTED row.
        if prediction.get("valid") is False:
            continue
        prediction_intent = prediction["intent"]
        if prediction_intent not in INTENTS:
            raise ValueError(f"Unknown predicted intent on {row_id}: {prediction_intent}")
        prediction_target = target_key(prediction["target"])
        same_intent, same_target = intent == prediction_intent, target == prediction_target
        predicted[prediction_intent] += 1
        correct[intent] += same_intent
        target_matches += same_target
        if has_span:
            span_matches += same_target
        joint += same_intent and same_target
        if hold and is_action_candidate(prediction_intent, prediction_target):
            false_action_ids.append(row_id)

    # F1 = 2 × true positives / (gold count + predicted count).
    f1 = {intent: 2 * correct[intent] / (expected[intent] + predicted[intent])
          for intent in sorted(expected.keys() | predicted.keys())}
    return {
        "rows": len(gold),
        "intent_support": dict(sorted(expected.items())),
        "intent_accuracy": sum(correct.values()) / len(gold),
        "intent_f1": f1,
        "macro_intent_f1": sum(f1.values()) / len(f1),
        "target_exact_match": target_matches / len(gold),
        "target_span_count": spans,
        "target_span_exact_match": span_matches / spans if spans else None,
        "joint_accuracy": joint / len(gold),
        "must_hold_count": must_hold,
        "false_action_candidate_count": len(false_action_ids),
        "false_action_candidate_ids": false_action_ids,
    }


def keyword_predictions(train, inputs):
    train_groups = {row["groupId"] for row in train.values()}
    if train.keys() & inputs.keys() or train_groups & {row["groupId"] for row in inputs.values()}:
        raise ValueError("Baseline requires disjoint training and evaluation groups")
    phrases = {}
    for row in train.values():
        kind, phrase = target_key(row["target"])
        if phrase:
            intent = row["intent"]
            family = "layer" if intent in LAYER_INTENTS else intent
            phrases.setdefault((row["language"], family), set()).add((kind, phrase))

    predictions = {}
    for row_id, row in inputs.items():
        text = row["text"]
        normalized = text.casefold()
        intent = next((label for label, words in KEYWORDS if any(word in normalized for word in words)), "UNSUPPORTED")
        family = "layer" if intent in LAYER_INTENTS else intent
        candidates = sorted(phrases.get((row["language"], family), ()), key=lambda entry: (-len(entry[1]), entry))
        target = {"kind": "none"}
        for kind, phrase in candidates:
            match = re.search(re.escape(phrase), text, re.IGNORECASE)
            if match:
                target = {"kind": kind, "text": match.group()}
                break
        predictions[row_id] = {"id": row_id, "intent": intent, "target": target}
    return predictions


def report_json(report):
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    split = commands.add_parser("split", help="write train, validation, and test JSONL files")
    split.add_argument("--source", type=Path, default=V1_DATA / "map-assistant-training-examples.jsonl")
    split.add_argument("--output-dir", type=Path, default=POC_DIRECTORY / ".ai-poc" / "v1-split")
    baseline = commands.add_parser("baseline", help="score the keyword baseline on validation data")
    baseline.add_argument("--train", type=Path, default=V1_DATA / "train.jsonl")
    baseline.add_argument("--gold", type=Path, default=V1_DATA / "validation.jsonl")
    score = commands.add_parser("evaluate", help="score predictions against a gold JSONL file")
    score.add_argument("--gold", type=Path, required=True)
    score.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "split":
            report = split_dataset(args.source, args.output_dir)
        else:
            gold = read_rows(args.gold)
            predictions = (keyword_predictions(read_rows(args.train), gold) if args.command == "baseline"
                           else read_rows(args.predictions))
            report = evaluate(gold, predictions)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    print(report_json(report), end="")


if __name__ == "__main__":
    main()
