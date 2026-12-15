"""Read access to the feature registry. Callers use this interface, not the JSON layout."""

from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re
import unicodedata

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "registry" / "features.json"
LANGUAGES = ("ko", "en", "ar")
CATALOG_KINDS = {"layer", "basemap", "service", "city"}
INPUT_NAME = re.compile(r"[a-z][a-zA-Z0-9]*")
NUMBER = re.compile(r"-?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TIME = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")


def valid_date(value):
    if not isinstance(value, str) or not DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def valid_argument(field, value, catalog):
    if not isinstance(value, str) or not value.strip():
        return False
    kind = field["type"]
    if kind == "catalogKey":
        return value in catalog[field["catalog"]]
    if kind == "enum":
        return value in field["values"]
    if kind == "number":
        return bool(NUMBER.fullmatch(value)) and Decimal(str(field["min"])) <= Decimal(value) <= Decimal(str(field["max"]))
    if kind == "date":
        return valid_date(value)
    if kind == "time":
        return bool(TIME.fullmatch(value))
    return kind == "string"


def valid_arguments(fields, args, catalog):
    return (isinstance(args, dict) and len(args) <= 3 and args.keys() == {field["name"] for field in fields}
            and all(valid_argument(field, args[field["name"]], catalog) for field in fields))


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
