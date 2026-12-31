"""Pick the tables a schema question is about from the semantic layer (E-33).

Every dataset (table) is indexed by its titles and physical name. A question selects tables in this order:
1. a table title that appears in the question verbatim (the longest one wins),
2. a column label or name that appears in the question and belongs to at most MAX_COLUMN_TABLES tables of the domain.
Fuzzy lexical and E5 scores were measured and left out: they cannot tell a table apart from its siblings reliably.
An empty result means the question names no table, so the caller falls back to the domain summary.
"""

from collections import Counter
import re

from app.retrieval.catalog import folded, lexical_name

MAX_TABLES = 2
MAX_COLUMN_TABLES = 3
MIN_TERM_LENGTH = 4
MIN_TITLE_LENGTH = 2
PARENTHESES = re.compile(r"\s*[(（][^)）]*[)）]")


def name_variants(dataset):
    """Names a user could call the table by: its titles, the titles without a parenthetical, and the physical name."""
    titles = list(dataset["title"].values())
    short = dataset["table"].rsplit(".", 1)[-1]
    variants = {*titles, *(PARENTHESES.sub("", title).strip() for title in titles), short, short.replace("_", " ")}
    # English titles are plural ("Mosques"); questions often use the singular.
    variants |= {name[:-1] for name in variants if name.isascii() and name.endswith("s") and not name.endswith("ss")}
    return sorted(name for name in variants if len(folded(name)) >= MIN_TITLE_LENGTH)


def term_pattern(term):
    if term.isascii():
        return re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])")
    return re.compile(re.escape(term))


class SchemaIndex:
    def __init__(self, layer):
        self.domain_of = {}
        self.names = {}
        columns = {}
        for domain_id, domain in layer.domains.items():
            for dataset in domain["datasets"]:
                self.domain_of[dataset["id"]] = domain_id
                self.names[dataset["id"]] = name_variants(dataset)
                terms = set()
                for name, label in dataset["fields"].items():
                    terms.add(folded(name))
                    terms.update(folded(label[lang]) for lang in ("ko", "en", "ar") if lang in label)
                columns[dataset["id"]] = {term for term in terms if len(term) >= MIN_TERM_LENGTH}
        self.patterns = {key: [(len(folded(name)), lexical_name(name)[0]) for name in names]
                         for key, names in self.names.items()}
        # A column term only identifies a table when few tables of the same domain have it.
        frequency = Counter((self.domain_of[key], term) for key, terms in columns.items() for term in terms)
        self.columns = {key: [(term, term_pattern(term)) for term in sorted(terms)
                              if frequency[(self.domain_of[key], term)] <= MAX_COLUMN_TABLES]
                        for key, terms in columns.items()}

    def verbatim(self, text, domain=None):
        """Datasets whose title or table name appears in the question, longest mention first."""
        query = folded(text)
        found = {}
        for key, patterns in self.patterns.items():
            if domain is not None and self.domain_of[key] != domain:
                continue
            length = max((size for size, pattern in patterns if pattern.search(query)), default=0)
            if length:
                found[key] = length
        longest = max(found.values(), default=0)
        # Only the longest mention counts: "park" inside "park walk analysis" does not name the park table.
        return sorted((key for key, length in found.items() if length == longest), key=lambda key: key)

    def by_column(self, text, domain):
        query = folded(text)
        found = {key: [term for term, pattern in terms if pattern.search(query)]
                 for key, terms in self.columns.items() if self.domain_of[key] == domain}
        found = {key: terms for key, terms in found.items() if terms}
        best = max((max(len(term) for term in terms) for terms in found.values()), default=0)
        return sorted(key for key, terms in found.items() if max(len(term) for term in terms) == best)

    def select(self, text, domain):
        """Report which rule selected the tables, keeping the same cap as the answer path."""
        names = self.verbatim(text, domain)
        if names:
            return "name", names[:MAX_TABLES]
        columns = self.by_column(text, domain)
        if columns:
            return "column", columns[:MAX_TABLES]
        return "domain", []

    def tables(self, text, domain):
        return self.select(text, domain)[1]

    def domain_for(self, text):
        """The domain of the only table named verbatim in the question, for questions with no domain alias."""
        found = self.verbatim(text)
        domains = {self.domain_of[key] for key in found}
        return domains.pop() if len(domains) == 1 else None
