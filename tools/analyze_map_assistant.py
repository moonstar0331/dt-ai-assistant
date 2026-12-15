"""Build the T05 training set and compare validation predictions."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

if not __package__:
    import _bootstrap

from tools.map_assistant_data import (
    INTENTS, LAYER_INTENTS, POC_DIRECTORY, TEST_LAYER_NAMES, V1_DATA, evaluate, folded,
    jsonl, read_rows, report_json, target_key,
)


THRESHOLDS = (0.0, 0.50, 0.65, 0.75, 0.80, 0.85, 0.90, 0.92, 0.95, 0.97, 0.98, 0.99, 1.0)


def prepare_training_set(train, augmentation, validation, output):
    existing_rows = list(train.values()) + list(validation.values())
    original_texts = {folded(row["text"]) for row in existing_rows}
    reserved_groups = {row["groupId"] for row in existing_rows}
    held_out_names = tuple(folded(alias) for aliases in TEST_LAYER_NAMES.values() for alias in aliases)
    extra_texts = set()
    for row in augmentation.values():
        text = folded(row["text"])
        target = row["target"]
        if (row["id"] in train or row["id"] in validation or row["groupId"] in reserved_groups
                or text in original_texts or text in extra_texts or any(name in text for name in held_out_names)):
            raise ValueError(f"Augmentation overlaps an existing example or held-out target: {row['id']}")
        kind, phrase = target_key(target)
        if kind != "none" and row["text"][target["start"]:target["end"]] != phrase:
            raise ValueError(f"Incorrect target span: {row['id']}")
        if row["intent"] not in INTENTS or row["language"] not in {"ko", "en"}:
            raise ValueError(f"Unknown label or language: {row['id']}")
        extra_texts.add(text)

    combined = list(train.values()) + list(augmentation.values())
    output.write_text(jsonl(combined), encoding="utf-8", newline="\n")
    return {"original_rows": len(train), "additional_rows": len(augmentation), "training_rows": len(combined)}


def confidence(prediction):
    score = prediction["confidence"]
    if type(score) not in (int, float) or not 0 <= score <= 1:
        raise ValueError(f"Invalid confidence for {prediction['id']}")
    return score


def has_target_boundary(text, phrase):
    # Keep Korean particles outside the span, but do not accept part of an English word.
    left = r"(?<![A-Za-z0-9])" if re.fullmatch(r"[A-Za-z0-9]", phrase[0]) else ""
    right = r"(?![A-Za-z0-9])" if re.fullmatch(r"[A-Za-z0-9]", phrase[-1]) else ""
    return re.search(left + re.escape(phrase) + right, text) is not None


def screen_prediction(text, prediction, threshold):
    """Decide whether to resolve a target. The catalog and UI checks happen later."""
    intent = prediction["intent"]
    kind, phrase = target_key(prediction["target"])
    score = confidence(prediction)
    if intent not in INTENTS or intent == "UNSUPPORTED":
        return "unsupported"
    if intent == "MULTIPLE_ACTIONS":
        return "multiple_actions"
    if score < threshold:
        return "low_confidence"
    if kind == "none":
        return "missing_target"
    if not has_target_boundary(text, phrase) or (kind == "previous_layer" and intent not in LAYER_INTENTS):
        return "invalid_target"
    return "lookup_target"


def score_threshold(gold, predictions, threshold):
    statuses = Counter()
    correct = []
    wrong = []
    for row_id, row in gold.items():
        prediction = predictions[row_id]
        status = screen_prediction(row["text"], prediction, threshold)
        statuses[status] += 1
        if status == "lookup_target":
            if row["intent"] == prediction["intent"] and target_key(row["target"]) == target_key(prediction["target"]):
                correct.append(row_id)
            else:
                wrong.append(row_id)
    return {"threshold": threshold, "statuses": dict(statuses), "correct_candidates": len(correct),
            "incorrect_candidates": len(wrong), "correct_ids": correct, "incorrect_ids": wrong}


def error_details(gold, predictions):
    confusions = Counter()
    errors = []
    target_errors = Counter()
    for row_id, row in gold.items():
        prediction = predictions[row_id]
        gold_target = target_key(row["target"])
        predicted_target = target_key(prediction["target"])
        intent_wrong = row["intent"] != prediction["intent"]
        if intent_wrong:
            confusions[(row["intent"], prediction["intent"])] += 1
        problem = None
        if gold_target != predicted_target:
            gold_kind, gold_phrase = gold_target
            predicted_kind, predicted_phrase = predicted_target
            if predicted_kind == "none":
                problem = "missing_target"
            elif gold_kind == "none":
                problem = "unexpected_target"
            elif gold_kind != predicted_kind:
                problem = "target_type"
            elif predicted_phrase in gold_phrase or gold_phrase in predicted_phrase:
                problem = "target_boundary"
            else:
                problem = "wrong_target"
            target_errors[problem] += 1
        if intent_wrong or problem:
            errors.append({"id": row_id, "text": row["text"], "expected_intent": row["intent"],
                           "expected_target": row["target"], "prediction": prediction, "target_error": problem})

    return {"intent_confusions": [{"expected": expected, "predicted": predicted, "count": count}
                                  for (expected, predicted), count in sorted(confusions.items())],
            "target_errors": dict(sorted(target_errors.items())), "errors": errors}


def compare(gold, before, after):
    comparison = {"before": evaluate(gold, before), "after": evaluate(gold, after),
                  "before_errors": error_details(gold, before), "after_errors": error_details(gold, after)}
    sweep = [score_threshold(gold, after, threshold) for threshold in THRESHOLDS]
    # Prefer the stricter cutoff when it keeps the same number of correct candidates.
    selected = min(sweep, key=lambda result: (result["incorrect_candidates"], -result["correct_candidates"], -result["threshold"]))
    comparison["threshold_sweep"] = sweep
    comparison["selected_threshold"] = selected
    comparison["selected_decisions"] = {
        row_id: screen_prediction(row["text"], after[row_id], selected["threshold"])
        for row_id, row in gold.items()
    }
    return comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare", help="merge only the original train and additional examples")
    prepare.add_argument("--train", type=Path, default=V1_DATA / "train.jsonl")
    prepare.add_argument("--augmentation", type=Path, default=V1_DATA / "t05-augmentation.jsonl")
    prepare.add_argument("--output", type=Path, default=POC_DIRECTORY / ".ai-poc" / "train-t05.jsonl")
    review = commands.add_parser("compare", help="score two runs on the fixed validation set")
    review.add_argument("--before", type=Path, required=True)
    review.add_argument("--after", type=Path, required=True)
    review.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        validation = read_rows(V1_DATA / "validation.jsonl")
        if args.command == "prepare":
            if args.output.resolve() in {args.train.resolve(), args.augmentation.resolve()}:
                raise ValueError("Choose an output path different from the inputs")
            report = prepare_training_set(read_rows(args.train), read_rows(args.augmentation), validation, args.output)
        else:
            report = compare(validation, read_rows(args.before), read_rows(args.after))
            if args.output:
                args.output.write_text(report_json(report), encoding="utf-8", newline="\n")
                report = {key: report[key] for key in ("before", "after", "selected_threshold")}
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")

    # Use ASCII escapes on stdout so the report also works in the Windows console.
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
