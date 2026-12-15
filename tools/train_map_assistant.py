"""Fine-tune a multilingual encoder for map intent and target extraction."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch
from huggingface_hub import snapshot_download
from safetensors.torch import load_model, save_model
from torch import nn
from torch.nn import functional as F
from transformers import AutoConfig, AutoModel, AutoTokenizer, __version__ as transformers_version

if not __package__:
    import _bootstrap

from tools.map_assistant_data import INTENTS, POC_DIRECTORY, V1_DATA, evaluate, jsonl, read_rows, report_json


WORK_DIRECTORY = POC_DIRECTORY / ".ai-poc"
BASE_MODEL = "intfloat/multilingual-e5-small"
BASE_REVISION = "fd1525a9fd15316a2d503bf26ab031a61d056e98"
BASE_DIRECTORY = WORK_DIRECTORY / "pretrained" / "multilingual-e5-small"
CHECKPOINT = WORK_DIRECTORY / "checkpoints" / "t04-v1"
INTENT_LABELS = sorted(INTENTS)
TARGET_TAGS = ["O", "B-named", "I-named", "B-previous_layer", "I-previous_layer"]
MAX_TOKENS = 128
IGNORE_TOKEN = -100


class MapAssistantModel(nn.Module):
    def __init__(self, encoder):
        super().__init__()
        self.encoder = encoder
        self.dropout = nn.Dropout(0.1)
        self.intent_head = nn.Linear(encoder.config.hidden_size, len(INTENT_LABELS))
        self.target_head = nn.Linear(encoder.config.hidden_size, len(TARGET_TAGS))

    def forward(self, input_ids, attention_mask):
        hidden = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        # The first token summarizes the sentence for intent classification.
        return self.intent_head(self.dropout(hidden[:, 0])), self.target_head(self.dropout(hidden))


def download_base():
    return snapshot_download(
        BASE_MODEL,
        revision=BASE_REVISION,
        local_dir=BASE_DIRECTORY,
        allow_patterns=["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
                        "special_tokens_map.json", "sentencepiece.bpe.model"],
    )


def tokenize(tokenizer, texts):
    if any(not text.strip() for text in texts):
        raise ValueError("Enter a non-empty command")
    encoded = tokenizer(texts, padding=True, return_offsets_mapping=True, return_tensors="pt")
    if encoded["input_ids"].shape[1] > MAX_TOKENS:
        raise ValueError(f"Keep each command within {MAX_TOKENS} tokens")
    return encoded


def token_targets(row, offsets):
    target = row["target"]
    tags = [IGNORE_TOKEN if start == end else 0 for start, end in offsets]
    if target["kind"] == "none":
        return tags

    covered = [index for index, (start, end) in enumerate(offsets)
               if start < end and start < target["end"] and end > target["start"]]
    if not covered:
        raise ValueError(f"No token overlaps the target for {row['id']}")
    start, end = offsets[covered[0]][0], offsets[covered[-1]][1]
    if row["text"][start:end].strip() != target["text"]:
        raise ValueError(f"Target does not align with tokenizer boundaries for {row['id']}")
    tags[covered[0]] = TARGET_TAGS.index(f"B-{target['kind']}")
    for index in covered[1:]:
        tags[index] = TARGET_TAGS.index(f"I-{target['kind']}")
    return tags


def decode_target(text, offsets, tag_ids):
    spans = []
    inside = False
    for (start, end), tag_id in zip(offsets, tag_ids, strict=True):
        tag = TARGET_TAGS[tag_id]
        if start == end or tag == "O":
            inside = False
            continue
        prefix, kind = tag.split("-", 1)
        if inside and prefix == "I" and spans[-1][0] == kind:
            spans[-1][2] = end
        else:
            spans.append([kind, start, end])
            inside = True

    # The T01 contract only permits one target per command.
    if len(spans) == 1:
        kind, start, end = spans[0]
        phrase = text[start:end].strip()
        if phrase:
            return {"kind": kind, "text": phrase}
    return {"kind": "none"}


@torch.inference_mode()
def predict_rows(model, tokenizer, rows, batch_size=16):
    model.eval()
    predictions = {}
    for start in range(0, len(rows), batch_size):
        batch = rows[start:start + batch_size]
        encoded = tokenize(tokenizer, [row["text"] for row in batch])
        intent_logits, target_logits = model(encoded["input_ids"], encoded["attention_mask"])
        scores, intents = intent_logits.softmax(dim=-1).max(dim=-1)
        tag_predictions = target_logits.argmax(dim=-1).tolist()
        offsets = encoded["offset_mapping"].tolist()
        for index, row in enumerate(batch):
            predictions[row["id"]] = {
                "id": row["id"], "intent": INTENT_LABELS[intents[index].item()],
                "target": decode_target(row["text"], offsets[index], tag_predictions[index]),
                "confidence": scores[index].item(),
            }
    return predictions


def train(args):
    torch.manual_seed(args.seed)
    source = read_rows(args.train)
    validation = read_rows(args.validation)
    if ({row["groupId"] for row in source.values()} & {row["groupId"] for row in validation.values()}):
        raise ValueError("Train and validation must use different example groups")
    rows = list(source.values())[:args.train_limit]
    tokenizer = AutoTokenizer.from_pretrained(BASE_DIRECTORY, use_fast=True, local_files_only=True)
    encoded = tokenize(tokenizer, [row["text"] for row in rows])
    offsets = encoded["offset_mapping"].tolist()
    target_labels = torch.tensor([token_targets(row, offset) for row, offset in zip(rows, offsets, strict=True)])
    intent_labels = torch.tensor([INTENT_LABELS.index(row["intent"]) for row in rows])

    encoder = AutoModel.from_pretrained(BASE_DIRECTORY, add_pooling_layer=False, use_safetensors=True, local_files_only=True)
    encoder.requires_grad_(False)
    for layer in encoder.encoder.layer[-2:]:
        layer.requires_grad_(True)
    model = MapAssistantModel(encoder)
    heads = list(model.intent_head.parameters()) + list(model.target_head.parameters())
    optimizer = torch.optim.AdamW([
        {"params": [parameter for parameter in encoder.parameters() if parameter.requires_grad], "lr": args.learning_rate},
        {"params": heads, "lr": args.head_learning_rate},
    ])
    # Outside tokens are common. Give the beginning and continuation of targets more weight.
    target_weights = torch.tensor([1.0, 2.0, 2.0, 3.0, 3.0])
    history = []
    model.train()
    for epoch in range(1, args.epochs + 1):
        indices = torch.randperm(len(rows))
        intent_total = target_total = 0.0
        for batch in indices.split(args.batch_size):
            optimizer.zero_grad(set_to_none=True)
            intent, targets = model(encoded["input_ids"][batch], encoded["attention_mask"][batch])
            intent_loss = F.cross_entropy(intent, intent_labels[batch])
            target_loss = F.cross_entropy(targets.flatten(0, 1), target_labels[batch].flatten(), weight=target_weights)
            loss = intent_loss + target_loss
            if not torch.isfinite(loss):
                raise ValueError(f"Training loss became non-finite in epoch {epoch}")
            loss.backward()
            optimizer.step()
            intent_total += intent_loss.item() * len(batch)
            target_total += target_loss.item() * len(batch)
        history.append({"epoch": epoch, "intent_loss": intent_total / len(rows), "target_loss": target_total / len(rows)})
        print(json.dumps(history[-1]), flush=True)

    validation_predictions = predict_rows(model, tokenizer, list(validation.values()))
    metrics = evaluate(validation, validation_predictions)
    encoder.config.save_pretrained(args.output)
    tokenizer.save_pretrained(args.output)
    save_model(model, args.output / "model.safetensors")
    metadata = {
        "base_model": BASE_MODEL, "base_revision": BASE_REVISION,
        "intent_labels": INTENT_LABELS, "target_tags": TARGET_TAGS, "max_tokens": MAX_TOKENS,
        "python": sys.version.split()[0], "torch": torch.__version__, "transformers": transformers_version,
        "train_sha256": sha256(args.train.read_bytes()).hexdigest(),
        "validation_sha256": sha256(args.validation.read_bytes()).hexdigest(),
        "train_rows": len(rows), "seed": args.seed, "epochs": args.epochs, "batch_size": args.batch_size,
        "cpu_threads": args.threads, "learning_rate": args.learning_rate, "head_learning_rate": args.head_learning_rate,
        "trainable_encoder_layers": 2, "token_loss_weights": target_weights.tolist(), "history": history,
        "validation_metrics": metrics,
    }
    (args.output / "validation-predictions.jsonl").write_text(jsonl(validation_predictions.values()), encoding="utf-8", newline="\n")
    (args.output / "training-run.json").write_text(report_json(metadata), encoding="utf-8", newline="\n")
    print(report_json({"checkpoint": str(args.output), "validation_metrics": metrics}), end="")


def load_checkpoint(path):
    metadata = json.loads((path / "training-run.json").read_text(encoding="utf-8"))
    if metadata["intent_labels"] != INTENT_LABELS or metadata["target_tags"] != TARGET_TAGS:
        raise ValueError("Checkpoint labels do not match the current code")
    # Keep the saved XLM-R tokenizer rules when loading from a local directory.
    tokenizer = AutoTokenizer.from_pretrained(path, use_fast=True, local_files_only=True, fix_mistral_regex=False)
    encoder = AutoModel.from_config(AutoConfig.from_pretrained(path, local_files_only=True), add_pooling_layer=False)
    model = MapAssistantModel(encoder)
    load_model(model, path / "model.safetensors")
    return model, tokenizer


def inspect(args):
    row = read_rows(args.data)[args.id]
    tokenizer = AutoTokenizer.from_pretrained(BASE_DIRECTORY, use_fast=True, local_files_only=True)
    encoded = tokenize(tokenizer, [row["text"]])
    tokens = encoded.tokens()
    offsets = encoded["offset_mapping"][0].tolist()
    tags = token_targets(row, offsets)
    print(report_json({"text": row["text"], "intent": row["intent"], "target": row["target"],
                       "tokens": [{"token": token, "start": start, "end": end,
                                   "tag": "ignore" if tag == IGNORE_TOKEN else TARGET_TAGS[tag]}
                                  for token, (start, end), tag in zip(tokens, offsets, tags, strict=True)]}), end="")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, default=6, help="number of CPU threads")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("download", help="download the pinned public encoder and tokenizer")
    inspect_parser = commands.add_parser("inspect", help="show target labels after tokenization")
    inspect_parser.add_argument("--data", type=Path, default=V1_DATA / "train.jsonl")
    inspect_parser.add_argument("--id", default="t02-001")
    fit = commands.add_parser("train", help="train and save both heads and the adapted encoder")
    fit.add_argument("--train", type=Path, default=V1_DATA / "train.jsonl")
    fit.add_argument("--validation", type=Path, default=V1_DATA / "validation.jsonl")
    fit.add_argument("--output", type=Path, default=CHECKPOINT)
    fit.add_argument("--epochs", type=int, default=18)
    fit.add_argument("--batch-size", type=int, default=8)
    fit.add_argument("--train-limit", type=int)
    fit.add_argument("--seed", type=int, default=42)
    fit.add_argument("--learning-rate", type=float, default=0.0002)
    fit.add_argument("--head-learning-rate", type=float, default=0.001)
    prediction_parser = commands.add_parser("predict", help="reload and predict single messages or a JSONL batch")
    prediction_parser.add_argument("--checkpoint", type=Path, default=CHECKPOINT)
    inputs = prediction_parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--text", action="append")
    inputs.add_argument("--input", type=Path)
    prediction_parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    try:
        torch.set_num_threads(args.threads)
        if args.command == "download":
            print(download_base())
        elif args.command == "inspect":
            inspect(args)
        elif args.command == "train":
            if args.epochs <= 0 or args.batch_size <= 0 or (args.train_limit is not None and args.train_limit <= 0):
                raise ValueError("Epochs, batch size, and example limit must be positive")
            if args.output.exists():
                raise ValueError(f"Choose a new checkpoint directory: {args.output}")
            train(args)
        else:
            model, tokenizer = load_checkpoint(args.checkpoint)
            rows = list(read_rows(args.input).values()) if args.input else [
                {"id": f"message-{index}", "text": text} for index, text in enumerate(args.text, start=1)
            ]
            content = jsonl(predict_rows(model, tokenizer, rows).values())
            if args.output:
                args.output.write_text(content, encoding="utf-8", newline="\n")
            else:
                print(content, end="")
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
