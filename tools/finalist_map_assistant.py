"""Run a finalist candidate on any JSONL file. Only each row's id and text are read."""

import argparse
import json
import os
from pathlib import Path
from string import Template
import sys
from time import perf_counter

if not __package__:
    import _bootstrap

from tools import catalog_retrieval as retrieval
from tools import hybrid_map_assistant as hybrid
from tools import rag_map_assistant as rag
from app.llm.llama_server import CONTEXT, OUTPUT_TOKENS, LlamaServer


CANDIDATES = ("A-k5-s3", "hybrid", "combo")
VARIANT = "k5-s3"
MODEL = "A"


def elapsed(start):
    return (perf_counter() - start) * 1000


def prepare_messages(inputs):
    """Build the registered k5-s3 prompt for every input row (E5 runs on the CPU, before any server starts)."""
    import torch

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    k, count, _ = rag.VARIANTS[VARIANT]
    entries = retrieval.load_catalog(retrieval.DATA / "catalog-fixture.json")
    index = retrieval.CatalogRetriever(entries, method="hybrid", encoder=retrieval.E5Encoder("cpu"), lexical_weight=.25)
    rows = [{"id": row_id, "text": text} for row_id, text in inputs]
    # Training rows near any input sentence are excluded, as in E-11 (text-only comparison).
    picks, _ = rag.few_shot({"input": rows})
    template = Template((rag.PROMPTS / f"{VARIANT}.txt").read_text(encoding="utf-8"))
    messages = {}
    for row_id, text in inputs:
        if len(picks[row_id]) < count:
            raise ValueError("중복 제외 후 사용할 학습 예시가 부족합니다.")
        keys = [key for key, _ in index.rank(text)[:k]]
        candidates = "\n".join("- " + json.dumps(entries[key], ensure_ascii=False) for key in keys)
        system = template.substitute(candidates=candidates, examples=rag.examples_text(picks[row_id][:count]))
        messages[row_id] = [{"role": "system", "content": system}, {"role": "user", "content": text}]
    del index
    return messages


def run_model(inputs):
    """① Model A with the registered prompt and the E-08 repair; returns {id: (reply, latencyMs)}."""
    if not inputs:
        return {}
    messages = prepare_messages(inputs)
    results = {}
    with LlamaServer(MODEL) as server:
        server.complete(next(iter(messages.values())), rag.SCHEMA)  # warm-up, not recorded
        for row_id, text in inputs:
            start = perf_counter()
            completion = server.complete(messages[row_id], rag.SCHEMA)
            if completion.prompt_tokens + OUTPUT_TOKENS > CONTEXT:
                raise ValueError(f"프롬프트가 예약 출력과 함께 컨텍스트를 초과합니다 ({row_id}).")
            reply = hybrid.encode_result(hybrid.repair_reply(text, completion.reply))
            results[row_id] = (reply, elapsed(start))
    return results


def predict_all(candidate, inputs):
    if candidate == "hybrid":
        _, infer = hybrid.load_v3()
        predictions = {}
        for row_id, text in inputs:
            start = perf_counter()
            predictions[row_id] = (hybrid.predict(text, "hybrid", infer), elapsed(start))
        return predictions
    if candidate == "A-k5-s3":
        return run_model(inputs)
    # combo: a trusted rule answers directly, the rest goes to candidate ①.
    # Few-shot exclusion still sees every input row, so the prompt equals the A-k5-s3 run.
    routed, rest = {}, []
    for row_id, text in inputs:
        start = perf_counter()
        rule = hybrid.trusted_rule(text)
        if rule is None:
            rest.append((row_id, text))
        else:
            routed[row_id] = (hybrid.encode_result(rule), elapsed(start))
    if rest:
        messages = prepare_messages(inputs)
        subset = {row_id: messages[row_id] for row_id, _ in rest}
        results = {}
        with LlamaServer(MODEL) as server:
            server.complete(next(iter(subset.values())), rag.SCHEMA)  # warm-up, not recorded
            for row_id, text in rest:
                start = perf_counter()
                completion = server.complete(subset[row_id], rag.SCHEMA)
                if completion.prompt_tokens + OUTPUT_TOKENS > CONTEXT:
                    raise ValueError(f"프롬프트가 예약 출력과 함께 컨텍스트를 초과합니다 ({row_id}).")
                results[row_id] = (hybrid.encode_result(hybrid.repair_reply(text, completion.reply)), elapsed(start))
    else:
        results = {}
    return {row_id: routed.get(row_id) or results[row_id] for row_id, _ in inputs}


def main():
    parser = argparse.ArgumentParser(description="결승 후보를 입력 JSONL(id, text만 사용)에 적용해 새 예측 JSONL을 저장합니다.")
    parser.add_argument("--candidate", choices=CANDIDATES, required=True)
    parser.add_argument("--input", type=Path, required=True, help="id, text가 있는 JSONL")
    parser.add_argument("--output", type=Path, required=True, help="새 예측 JSONL 파일")
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise FileExistsError(f"{args.output}: 기존 출력 파일은 덮어쓸 수 없습니다.")
        inputs = hybrid.read_inputs(args.input)  # (id, text) pairs only
        predictions = predict_all(args.candidate, inputs)
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            for row_id, _ in inputs:
                reply, millis = predictions[row_id]
                output.write(json.dumps({"id": row_id, "reply": reply, "latencyMs": millis}, ensure_ascii=False) + "\n")
    except (OSError, ValueError, ImportError, RuntimeError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{len(inputs)}행의 해석 결과를 저장했습니다. ({args.candidate})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
