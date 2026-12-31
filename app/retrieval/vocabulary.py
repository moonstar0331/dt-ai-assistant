"""Trilingual labels for column names and comments, from the reviewed translation files."""

from functools import lru_cache
import re

from app.infrastructure.schema_catalog import ROOT


TRANSLATIONS = ROOT / "tools/authoring/translations"


def read_tsv(name, columns):
    rows = {}
    for number, line in enumerate((TRANSLATIONS / name).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if not 2 <= len(cells) <= columns or not all(cell.strip() for cell in cells[:2]):
            raise ValueError(f"{name}:{number}: 열 구성이 올바르지 않습니다.")
        if cells[0] in rows:
            raise ValueError(f"{name}:{number}: {cells[0]!r}이(가) 중복됩니다.")
        rows[cells[0]] = [cell.strip() for cell in cells[1:]]
    return rows


class Vocabulary:
    def __init__(self):
        self.comments = read_tsv("comments.tsv", 4)
        self.words = read_tsv("words.tsv", 5)
        self.names = read_tsv("names.tsv", 2)
        self.tables = read_tsv("tables.tsv", 4)
        for word, cells in self.words.items():
            if len(cells) < 3 or word != word.lower():
                raise ValueError(f"words.tsv: {word!r} 항목에 ko·en·ar가 필요합니다.")
        for name, (phrase,) in self.names.items():
            unknown = [part for part in phrase.split() if part not in self.words and not part.isdigit()]
            if unknown:
                raise ValueError(f"names.tsv: {name!r}에 words.tsv에 없는 단어 {unknown}이(가) 있습니다.")

    def split(self, name):
        """Words of a column name, or None when some part is not in the vocabulary."""
        key = name.lower()
        if key in self.names:
            return self.names[key][0].split()
        result = []
        for chunk in re.findall(r"[a-z]+|\d+", key):
            if chunk.isdigit():
                result.append(chunk)
            elif (pieces := self._segment(chunk)) is None:
                return None
            else:
                result.extend(pieces)
        return result or None

    def _segment(self, chunk):
        @lru_cache(maxsize=None)
        def best(start):
            if start == len(chunk):
                return ()
            options = []
            for end in range(len(chunk), start, -1):
                if chunk[start:end] in self.words and (rest := best(end)) is not None:
                    options.append((chunk[start:end], *rest))
            return min(options, key=len) if options else None
        result = best(0)
        return None if result is None else list(result)

    def label(self, name, comment, sibling_comment=None):
        """`sibling_comment` is the comment of a same-named column in another table of the domain."""
        if comment is not None or sibling_comment is not None:
            text = comment if comment is not None else sibling_comment
            if text not in self.comments:
                raise ValueError(f"comments.tsv에 없는 코멘트입니다: {text!r}")
            en, ar, *ko = self.comments[text]
            return {"ko": ko[0] if ko else text, "en": en, "ar": ar,
                    "by": "comment" if comment is not None else "comment-of-same-name"}
        parts = self.split(name)
        if parts is None:
            return None
        return {**self.compose(parts), "by": "name-rule"}

    def compose(self, parts):
        if "of" in parts:
            # "date of license": the head comes first in English and Arabic, the modifier first in Korean.
            cut = parts.index("of")
            head, modifier = self.compose(parts[:cut]), self.compose(parts[cut + 1:])
            return {"en": f"{head['en']} of {modifier['en'][:1].lower() + modifier['en'][1:]}",
                    "ko": f"{modifier['ko']} {head['ko']}", "ar": f"{head['ar']} {modifier['ar']}"}
        entries = [self.words.get(part, [part, part, part]) for part in parts]
        head = [entry for entry, part in zip(entries, parts) if len(entry) < 4 and not part.isdigit()]
        tail = [entry for entry, part in zip(entries, parts) if len(entry) >= 4 or part.isdigit()]
        phrase = {
            "ko": " ".join(entry[0] for entry in (*head, *tail)),
            "en": " ".join(entry[1] for entry in (*head, *tail)),
            # Arabic puts the head noun first, so the modifiers that come first in English go last.
            "ar": " ".join(entry[2] for entry in (*reversed(head), *tail)),
        }
        return {lang: text[:1].upper() + text[1:] if lang == "en" else text for lang, text in phrase.items()}
