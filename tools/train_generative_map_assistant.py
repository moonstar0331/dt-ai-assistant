"""Train and evaluate the local Qwen map-command generator with LoRA."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from statistics import median
from time import perf_counter

import peft
import torch
import transformers
from peft import LoraConfig, PeftModel, get_peft_model
from torch.nn import functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

if not __package__:
    import _bootstrap

from tools.analyze_map_assistant import has_target_boundary
from tools.map_assistant_data import (
    INTENTS, LAYER_INTENTS, NO_ACTION, POC_DIRECTORY, V1_DATA, evaluate, folded, jsonl, read_rows, report_json, target_key,
)


DATA = V1_DATA
WORK = POC_DIRECTORY / ".ai-poc"
BASE = WORK / "pretrained" / "qwen3-0.6b"
MODEL_ID = "Qwen/Qwen3-0.6B"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
SYSTEM_PROMPT = """Parse one Korean or English map command. Output only JSON with keys intent and target.
Intents: SHOW_LAYER shows a layer. HIDE_LAYER hides a layer. FLY_TO_LAYER moves the camera to a layer.
SELECT_BASEMAP changes the map background. OPEN_SERVICE opens a service. SET_ASSET_TYPE selects a facility type within Asset Analysis.
MULTIPLE_ACTIONS means several actions or targets in one request. UNSUPPORTED means a question, prohibition, or unsupported operation.
For an explicit target use {"kind":"named","text":"exact words from the user"}. For a reference to a previously shown layer use {"kind":"previous_layer","text":"exact reference"}.
For a missing target, MULTIPLE_ACTIONS, or UNSUPPORTED use {"kind":"none"}. Keep names as written, without surrounding grammatical particles. Never include a layer ID."""
UNRESOLVED_TARGETS = {"me", "it", "this", "that", "보여줘", "그거", "이거"}
GENERIC_BASEMAP_TARGETS = {"basemap", "mapbackground", "background", "배경", "배경지도", "지도배경"}


def answer(row):
    kind, phrase = target_key(row["target"])
    target = {"kind": kind, "text": phrase} if phrase else {"kind": kind}
    return {"intent": row["intent"], "target": target}


def messages(text, prompt):
    return [{"role": "system", "content": prompt}, {"role": "user", "content": text}]


def make_prompt(tokenizer, text, prompt):
    return tokenizer.apply_chat_template(messages(text, prompt), tokenize=True,
                                         add_generation_prompt=True, enable_thinking=False)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def parse_answer(raw):
    try:
        result = json.loads(raw, object_pairs_hook=unique_object)
        if not isinstance(result, dict) or result.keys() != {"intent", "target"}:
            return None
        intent = result["intent"]
        if not isinstance(intent, str) or intent not in INTENTS or not isinstance(result["target"], dict):
            return None
        kind, _ = target_key(result["target"])
        keys = {"kind"} if kind == "none" else {"kind", "text"}
        if result["target"].keys() != keys:
            return None
        if (intent in NO_ACTION and kind != "none") or (kind == "previous_layer" and intent not in LAYER_INTENTS):
            return None
        return result
    except (ValueError, KeyError, TypeError):
        return None


def decision(text, prediction):
    if prediction.get("valid") is False:
        return "invalid_response"
    if prediction["intent"] in {"UNSUPPORTED", "MULTIPLE_ACTIONS"}:
        return prediction["intent"].lower()
    kind, phrase = target_key(prediction["target"])
    if kind == "none":
        return "missing_target"
    if kind == "named":
        normalized = folded(phrase)
        if normalized in UNRESOLVED_TARGETS:
            return "missing_target"
        if prediction["intent"] == "SELECT_BASEMAP" and normalized in GENERIC_BASEMAP_TARGETS:
            return "missing_target"
    if not has_target_boundary(text, phrase):
        return "invalid_target"
    return "lookup_target"  # Catalog, permissions, and session history are checked by the app.


def load_base(device, base=BASE):
    dtype = torch.bfloat16 if device == "cuda" and torch.cuda.is_bf16_supported() else (
        torch.float16 if device == "cuda" else torch.float32
    )
    tokenizer = AutoTokenizer.from_pretrained(base, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(base, local_files_only=True, use_safetensors=True,
                                                dtype=dtype, device_map={"": device})
    return model, tokenizer


def load_inference_model(device, checkpoint=None, base=BASE):
    prompt = SYSTEM_PROMPT
    if checkpoint is not None:
        metadata = json.loads((checkpoint / "training-run.json").read_text(encoding="utf-8"))
        if metadata["base_model"] != MODEL_ID or metadata["base_revision"] != REVISION:
            raise ValueError("Checkpoint and local base revisions differ")
        prompt = metadata["system_prompt"]
    model, tokenizer = load_base(device, base)
    if checkpoint is not None:
        model = PeftModel.from_pretrained(model, checkpoint, torch_device=device, device_map={"": device})
    return model.eval(), tokenizer, prompt


def synchronize(device):
    if device == "cuda":
        torch.cuda.synchronize()


@torch.inference_mode()
def generate_reply(model, tokenizer, text, prompt, device, *, max_time=None):
    ids = make_prompt(tokenizer, text, prompt)
    inputs = torch.tensor([ids], device=device)
    synchronize(device)
    started = perf_counter()
    output = model.generate(inputs, attention_mask=torch.ones_like(inputs), max_new_tokens=96, do_sample=False,
                            temperature=None, top_k=None, top_p=None, max_time=max_time)
    synchronize(device)
    latency = perf_counter() - started
    if max_time is not None and latency >= max_time:
        raise TimeoutError("Inference exceeded its time limit")
    raw = tokenizer.decode(output[0, len(ids):], skip_special_tokens=True).strip()
    return raw, round(latency * 1000, 2)


def generate_rows(model, tokenizer, rows, prompt, device):
    model.eval()
    predictions = {}
    for row in rows:
        raw, latency = generate_reply(model, tokenizer, row["text"], prompt, device)
        parsed = parse_answer(raw)
        predictions[row["id"]] = {"id": row["id"], "valid": parsed is not None,
                                  "raw": raw, "latency_ms": latency, **(parsed or {})}
    return predictions


def summarize(gold, predictions):
    result = evaluate(gold, predictions)
    statuses = Counter()
    invalid = []
    wrong_lookup = []
    errors = []
    correct_lookup = 0
    for row_id, row in gold.items():
        prediction = predictions[row_id]
        status = decision(row["text"], prediction)
        statuses[status] += 1
        expected = answer(row)
        correct = prediction.get("valid") is not False and (
            expected["intent"] == prediction["intent"] and expected["target"] == prediction["target"]
        )
        if not correct:
            errors.append({"id": row_id, "expected": expected, "prediction": prediction, "decision": status})
        if status == "lookup_target":
            correct_lookup += correct
            if not correct:
                wrong_lookup.append(row_id)
        if status == "invalid_response":
            invalid.append(row_id)
    return {**result, "invalid_responses": invalid, "decisions": dict(statuses),
            "correct_lookup_candidates": correct_lookup, "incorrect_lookup_candidates": wrong_lookup,
            "median_generation_ms": median(row["latency_ms"] for row in predictions.values()), "errors": errors}


def train(args, device):
    torch.manual_seed(args.seed)
    train_rows = read_rows(args.train)
    validation_path = DATA / "validation.jsonl"
    validation = read_rows(validation_path)
    if {row["groupId"] for row in train_rows.values()} & {row["groupId"] for row in validation.values()}:
        raise ValueError("Use separate groups for training and validation")
    rows = list(train_rows.values())[:args.limit]
    base, tokenizer = load_base(device)
    model = get_peft_model(base, LoraConfig(
        task_type="CAUSAL_LM", r=8, lora_alpha=16, lora_dropout=0.0,
        target_modules=["q_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        layers_to_transform=list(range(base.config.num_hidden_layers - 12, base.config.num_hidden_layers)),
    ))
    parameters = [parameter for parameter in model.parameters() if parameter.requires_grad]
    optimizer = torch.optim.AdamW(parameters, lr=args.learning_rate)

    examples = []
    for row in rows:
        target = tokenizer.encode(json.dumps(answer(row), ensure_ascii=False, separators=(",", ":")), add_special_tokens=False)
        target.append(tokenizer.eos_token_id)
        ids = make_prompt(tokenizer, row["text"], SYSTEM_PROMPT) + target
        if len(ids) > 512:
            raise ValueError(f"Example exceeds 512 tokens: {row['id']}")
        examples.append((torch.tensor([ids], device=device), torch.tensor(target, device=device)))

    history = []
    model.train()
    for epoch in range(1, args.epochs + 1):
        total = 0.0
        for group in torch.randperm(len(examples)).split(4):
            optimizer.zero_grad(set_to_none=True)
            for index in group.tolist():
                ids, target = examples[index]
                # Only the reply is scored, even though the whole prompt provides context.
                logits = model(ids, use_cache=False, logits_to_keep=len(target) + 1).logits[0, :-1]
                loss = F.cross_entropy(logits.float(), target)
                if not torch.isfinite(loss):
                    raise ValueError(f"Non-finite training loss in epoch {epoch}")
                (loss / len(group)).backward()
                total += loss.item()
            torch.nn.utils.clip_grad_norm_(parameters, 1.0)
            optimizer.step()
        history.append({"epoch": epoch, "answer_loss": total / len(examples)})
        print(json.dumps(history[-1]), flush=True)

    args.output.mkdir(parents=True, exist_ok=False)
    model.save_pretrained(args.output, safe_serialization=True)
    metadata = {"base_model": MODEL_ID, "base_revision": REVISION, "system_prompt": SYSTEM_PROMPT,
                "train_sha256": sha256(args.train.read_bytes()).hexdigest(), "train_rows": len(rows),
                "validation_sha256": sha256(validation_path.read_bytes()).hexdigest(),
                "device": device, "dtype": str(base.dtype), "torch": torch.__version__,
                "transformers": transformers.__version__, "peft": peft.__version__,
                "learning_rate": args.learning_rate, "seed": args.seed, "history": history,
                "trainable_parameters": sum(parameter.numel() for parameter in parameters)}
    (args.output / "training-run.json").write_text(report_json(metadata), encoding="utf-8", newline="\n")
    if not args.skip_validation:
        predicted = generate_rows(model, tokenizer, list(validation.values()), SYSTEM_PROMPT, device)
        write_validation(args.output, validation, predicted)


def write_validation(path, gold, predictions):
    (path / "validation-predictions.jsonl").write_text(jsonl(predictions.values()), encoding="utf-8", newline="\n")
    report = summarize(gold, predictions)
    (path / "validation-report.json").write_text(report_json(report), encoding="utf-8", newline="\n")
    print(report_json({key: value for key, value in report.items() if key != "errors"}), end="")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    commands = parser.add_subparsers(dest="command", required=True)
    preview = commands.add_parser("example", help="show one labelled conversation")
    preview.add_argument("--id", default="t02-001")
    fit = commands.add_parser("train", help="train and save an adapter")
    fit.add_argument("--train", type=Path, default=DATA / "train.jsonl")
    fit.add_argument("--output", type=Path, required=True)
    fit.add_argument("--epochs", type=int, default=6)
    fit.add_argument("--limit", type=int)
    fit.add_argument("--learning-rate", type=float, default=0.0005)
    fit.add_argument("--seed", type=int, default=42)
    fit.add_argument("--skip-validation", action="store_true")
    predict = commands.add_parser("predict", help="reload one saved adapter or use the base model")
    predict.add_argument("--checkpoint", type=Path)
    inputs = predict.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--text", action="append")
    inputs.add_argument("--validation", type=Path, help="save a report for the fixed validation set")
    review = commands.add_parser("compare", help="score both generated validation files with the current checks")
    review.add_argument("--before", type=Path, required=True)
    review.add_argument("--after", type=Path, required=True)
    review.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "example":
            row = read_rows(DATA / "train.jsonl")[args.id]
            print(report_json({"messages": messages(row["text"], SYSTEM_PROMPT) + [
                {"role": "assistant", "content": json.dumps(answer(row), ensure_ascii=False)}]}), end="")
            return
        if args.command == "compare":
            validation = read_rows(DATA / "validation.jsonl")
            reports = {name: summarize(validation, read_rows(predictions))
                       for name, predictions in (("before", args.before), ("after", args.after))}
            args.output.write_text(report_json(reports), encoding="utf-8", newline="\n")
            print(report_json({name: {key: value for key, value in report.items() if key != "errors"}
                               for name, report in reports.items()}), end="")
            return
        device = args.device if args.device != "auto" else ("cuda" if torch.cuda.is_available() else "cpu")
        if device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA is unavailable in this environment")
        torch.set_num_threads(6)
        if args.command == "train":
            if args.epochs <= 0 or (args.limit is not None and args.limit <= 0) or args.output.exists():
                raise ValueError("Use positive training counts and a new checkpoint directory")
            train(args, device)
        else:
            model, tokenizer, prompt = load_inference_model(device, args.checkpoint)
            if args.validation:
                validation = read_rows(DATA / "validation.jsonl")
                args.validation.mkdir(parents=True, exist_ok=True)
                write_validation(args.validation, validation,
                                 generate_rows(model, tokenizer, list(validation.values()), prompt, device))
            else:
                rows = [{"id": f"message-{index}", "text": text} for index, text in enumerate(args.text, start=1)]
                for prediction in generate_rows(model, tokenizer, rows, prompt, device).values():
                    print(json.dumps(prediction, ensure_ascii=False))
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
