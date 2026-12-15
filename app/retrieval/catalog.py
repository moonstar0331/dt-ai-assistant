"""Rank catalog entries by lexical and semantic similarity."""

from difflib import SequenceMatcher
import re
import unicodedata

METHODS = ("lexical", "embedding", "hybrid")
WORD = re.compile(r"[^\W_]+")


def folded(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def lexical_name(name):
    name = folded(name)
    left = r"(?<![a-z0-9])" if re.fullmatch(r"[a-z0-9]", name[0]) else ""
    right = r"(?![a-z0-9])" if re.fullmatch(r"[a-z0-9]", name[-1]) else ""
    words = WORD.findall(name)
    return re.compile(left + re.escape(name) + right), "".join(words), len(words)


def candidate_windows(words, size):
    for width in range(max(1, size - 1), min(len(words), size + 1) + 1):
        for start in range(len(words) - width + 1):
            yield "".join(words[start:start + width])


def ranked(scores):
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def combine(lexical, embedding, weight):
    # E5 cosine is mapped from [-1, 1] to the lexical score's [0, 1] scale.
    return {key: weight * value + (1 - weight) * (embedding[key] + 1) / 2 for key, value in lexical.items()}


class CatalogRetriever:
    def __init__(self, entries, *, method="hybrid", encoder=None, lexical_weight=0.50):
        if method not in METHODS:
            raise ValueError(f"Unknown search method: {method}")
        if not 0 <= lexical_weight <= 1:
            raise ValueError("lexical_weight must be between 0 and 1")
        if method != "lexical" and encoder is None:
            raise ValueError("Embedding and hybrid search require an E5Encoder")
        self.method = method
        self.encoder = encoder
        self.lexical_weight = lexical_weight
        self.names = tuple(sorted({name for names in entries.values() for name in names}))
        by_name = {name: index for index, name in enumerate(self.names)}
        self.indices = {key: tuple(by_name[name] for name in names) for key, names in entries.items()}
        self.patterns = [lexical_name(name) for name in self.names]
        self.passages = encoder.encode(self.names, "passage: ") if encoder else None

    def by_key(self, values):
        return {key: max(values[index] for index in indices) for key, indices in self.indices.items()}

    def lexical_scores(self, text):
        query = folded(text)
        words = WORD.findall(query)
        windows = {}
        values = []
        for pattern, compact, size in self.patterns:
            if pattern.search(query):
                values.append(1.0)
                continue
            if size not in windows:
                windows[size] = tuple(candidate_windows(words, size))
            similarity = max((SequenceMatcher(None, compact, part, autojunk=False).ratio()
                              for part in windows[size]), default=0.0)
            values.append(similarity * 0.99)
        return self.by_key(values)

    def embedding_scores(self, text):
        values = self.encoder.scores(text, self.passages)
        return self.by_key([round(value, 6) for value in values])

    def rank(self, text) -> list[tuple[str, float]]:
        """Rank every catalog key using the full query and a key-sorted tie break."""
        if self.method == "lexical":
            return ranked(self.lexical_scores(text))
        if self.method == "embedding":
            return ranked(self.embedding_scores(text))
        return ranked(combine(self.lexical_scores(text), self.embedding_scores(text), self.lexical_weight))
