"""Local E5 embeddings for multilingual retrieval."""

import os
from pathlib import Path

MODEL = Path(__file__).resolve().parents[2] / ".ai-poc" / "pretrained" / "multilingual-e5-small"


class E5Encoder:
    def __init__(self, device):
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        import torch
        from transformers import AutoModel, AutoTokenizer

        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.torch = torch
        self.device = device
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
        self.model = AutoModel.from_pretrained(MODEL, local_files_only=True).eval().to(device)

    def encode(self, values, prefix):
        torch = self.torch
        chunks = []
        with torch.inference_mode():
            for start in range(0, len(values), 32):
                batch = self.tokenizer(
                    [prefix + value for value in values[start:start + 32]],
                    padding=True, truncation=True, max_length=512, return_tensors="pt",
                ).to(self.device)
                vectors = self.model(**batch).last_hidden_state
                mask = batch["attention_mask"].unsqueeze(-1)
                means = (vectors * mask).sum(dim=1) / mask.sum(dim=1)
                chunks.append(torch.nn.functional.normalize(means, dim=1))
            return torch.cat(chunks)

    def scores(self, text, passages):
        with self.torch.inference_mode():
            query = self.encode([text], "query: ")[0]
            return (passages @ query).clamp(-1, 1).tolist()

    def memory(self):
        if self.device == "cuda":
            return (self.torch.cuda.max_memory_allocated() / 2**20, self.torch.cuda.max_memory_reserved() / 2**20)
        return (0.0, 0.0)
