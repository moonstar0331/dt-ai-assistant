"""Read access to the feature registry. Callers use this interface, not the JSON layout."""

import json
from pathlib import Path
import re
import unicodedata

DEFAULT_PATH = Path(__file__).resolve().with_name("features.json")
LANGUAGES = ("ko", "en", "ar")


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def trigrams(text):
    compact = normalize(text).replace(" ", "")
    return {compact[index:index + 3] for index in range(len(compact) - 2)} or {compact}


class Registry:
    def __init__(self, features):
        self.features = tuple(features)
        self._by_id = {feature["id"]: feature for feature in self.features}

    @classmethod
    def load(cls, path=DEFAULT_PATH):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["features"])

    def get(self, feature_id):
        return self._by_id[feature_id]

    def search(self, text, k=5, *, statuses=None):
        """Rank features for a sentence by alias overlap. Deterministic: ties break by feature id."""
        query = normalize(text)
        grams = trigrams(query)
        scored = []
        for feature in self.features:
            if statuses is not None and feature["status"] not in statuses:
                continue
            best = 0.0
            for language in LANGUAGES:
                for alias in feature["aliases"][language]:
                    name = normalize(alias)
                    if name and name in query:
                        best = max(best, 1.0)
                        continue
                    other = trigrams(alias)
                    best = max(best, len(grams & other) / len(grams | other))
            scored.append((feature, best))
        scored.sort(key=lambda item: (-item[1], item[0]["id"]))
        return scored[:k]


ID_PATTERN = re.compile(r"^[a-z][a-zA-Z0-9]*\.[a-z][a-zA-Z0-9]*$")
