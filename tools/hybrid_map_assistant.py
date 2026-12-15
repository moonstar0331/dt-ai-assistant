"""Evaluate v3 output repair and exact dictionary routing on local JSONL inputs."""

import argparse
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import sys
from time import perf_counter

if not __package__:
    import _bootstrap

from tools.analyze_map_assistant import has_target_boundary
from tools.rule_baseline_map_assistant import (
    INTENT_KINDS, ascii_boundary, interpret, named_spans, normalize, original_span,
)
from tools.score_map_assistant import MAX_TEXT_LENGTH, read_jsonl, string


MIN_SIMILARITY = 0.90
# Use the rule's non-action decisions to reduce action candidates on hold rows.
RULE_NO_ACTIONS = frozenset({"MULTIPLE_ACTIONS", "UNSUPPORTED"})
CHECKPOINT = Path(__file__).resolve().parents[1] / ".ai-poc" / "checkpoints" / "t05-llm-v3"


def encode_result(result):
    return json.dumps(result, ensure_ascii=False, separators=(",", ":"))


def closest_span(text, phrase, threshold):
    needle, _ = normalize(phrase, compact=True)
    if not needle:
        return None
    compact, positions = normalize(text, compact=True)
    # The length bounds follow from the maximum possible SequenceMatcher ratio.
    shortest = max(1, int(len(needle) * threshold / (2 - threshold)))
    longest = int(len(needle) * (2 - threshold) / threshold)
    best_score = threshold
    best_spans = set()
    matcher = SequenceMatcher(None, autojunk=False)
    matcher.set_seq2(needle)
    for first in range(len(compact)):
        for last in range(first + shortest, min(first + longest, len(compact)) + 1):
            start, end = original_span(text, positions, first, last)
            if not ascii_boundary(text, start, end):
                continue
            matcher.set_seq1(compact[first:last])
            if matcher.quick_ratio() < best_score:
                continue
            score = matcher.ratio()
            if score < best_score:
                continue
            if score > best_score:
                best_score = score
                best_spans.clear()
            best_spans.add(text[start:end])
    # A tied score for different source phrases is insufficient to guess a target.
    if len(best_spans) == 1:
        span, = best_spans
        if has_target_boundary(text, span):
            return span
    return None


def repair_reply(text, raw, *, threshold=MIN_SIMILARITY):
    from tools.serve_map_assistant import parse_answer

    result = parse_answer(raw)
    if result is None:
        return {"intent": "UNSUPPORTED", "target": {"kind": "none"}}
    target = result["target"]
    phrase = target.get("text")
    if phrase is None or has_target_boundary(text, phrase):
        return result
    source = closest_span(text, phrase, threshold)
    result["target"] = {"kind": target["kind"], "text": source} if source else {"kind": "none"}
    return result


def trusted_rule(text, *, no_actions=RULE_NO_ACTIONS):
    result = interpret(text)
    intent, target = result["intent"], result["target"]
    if intent in no_actions:
        return result
    kind = INTENT_KINDS.get(intent)
    if kind is None or target["kind"] != "named":
        return None
    # Exact catalog spans come from named_spans; a fallback spelling guess by
    # interpret cannot qualify. Several distinct spans of this kind stay with v3.
    spans = {text[span.start:span.end] for span in named_spans(text) if span.kind == kind}
    if spans == {target["text"]} and has_target_boundary(text, target["text"]):
        return result
    return None


def load_v3():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from tools.serve_map_assistant import INFERENCE_TIMEOUT
    from tools.train_generative_map_assistant import generate_reply, load_inference_model, torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, tokenizer, prompt = load_inference_model(device, CHECKPOINT)

    def infer(text):
        try:
            raw, _ = generate_reply(model, tokenizer, text, prompt, device, max_time=INFERENCE_TIMEOUT)
        except TimeoutError:
            # An empty raw reply remains a format error for the raw v3 reference.
            return ""
        return raw

    return device, infer


def predict(text, mode, infer):
    if mode == "hybrid":
        result = trusted_rule(text)
        if result is not None:
            return encode_result(result)
    return encode_result(repair_reply(text, infer(text)))


def read_inputs(path):
    seen = set()
    inputs = []
    for row in read_jsonl(path):
        row_id, text = row.data.get("id"), row.data.get("text")
        if not string(row_id) or row_id in seen:
            raise row.error("id가 없거나 중복됩니다.")
        if not string(text) or len(text) > MAX_TEXT_LENGTH:
            raise row.error(f"text는 1~{MAX_TEXT_LENGTH}자의 문장이어야 합니다.")
        if any(0xD800 <= ord(char) <= 0xDFFF for char in text):
            raise row.error("text에 유효하지 않은 유니코드 문자가 있습니다.")
        seen.add(row_id)
        inputs.append((row_id, text))
    return inputs


def main():
    parser = argparse.ArgumentParser(description="로컬 v3의 보정 또는 사전 결합 답변을 새 JSONL에 저장합니다.")
    parser.add_argument("--mode", choices=("repair", "hybrid"), required=True)
    parser.add_argument("--input", type=Path, required=True, help="id, text가 있는 평가셋 JSONL")
    parser.add_argument("--output", type=Path, required=True, help="새 예측 JSONL 파일")
    args = parser.parse_args()

    try:
        if args.output.exists():
            raise FileExistsError(f"{args.output}: 기존 출력 파일은 덮어쓸 수 없습니다.")
        inputs = read_inputs(args.input)
        device, infer = load_v3()
        predictions = []
        for row_id, text in inputs:
            start = perf_counter()
            raw = predict(text, args.mode, infer)
            predictions.append({"id": row_id, "reply": raw, "latencyMs": (perf_counter() - start) * 1000})
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            for row in predictions:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
    except (OSError, ValueError, ImportError, RuntimeError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{len(predictions)}행의 해석 결과를 저장했습니다. ({args.mode}, {device})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
