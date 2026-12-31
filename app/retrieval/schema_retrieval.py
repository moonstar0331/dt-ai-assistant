"""Select exact chat sources and retrieve scoped evidence for schema authoring.

Every dataset (table) is indexed by its titles and physical name. A question selects tables in this order:
1. a table title that appears in the question verbatim (the longest one wins),
2. a column label or name that appears in the question and belongs to at most MAX_COLUMN_TABLES tables of the domain.
Chat uses exact matches. The separate authoring search ranks extra candidates with E5.
An empty result means the question names no table, so the caller falls back to the domain summary.
"""

from collections import Counter, defaultdict, deque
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

    def verbatim(self, text, domain=None, *, allowed=None):
        """Datasets whose title or table name appears in the question, longest mention first."""
        query = folded(text)
        found = {}
        for key, patterns in self.patterns.items():
            if (domain is not None and self.domain_of[key] != domain) or (allowed is not None and key not in allowed):
                continue
            length = max((size for size, pattern in patterns if pattern.search(query)), default=0)
            if length:
                found[key] = length
        longest = max(found.values(), default=0)
        # Only the longest mention counts: "park" inside "park walk analysis" does not name the park table.
        return sorted((key for key, length in found.items() if length == longest), key=lambda key: key)

    def by_column(self, text, domain, *, allowed=None):
        query = folded(text)
        found = {key: [term for term, pattern in terms if pattern.search(query)]
                 for key, terms in self.columns.items()
                 if (domain is None or self.domain_of[key] == domain) and (allowed is None or key in allowed)}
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


def join_path(relations, start, end, *, max_hops=3):
    """Return one shortest FK path, or no path if there are equally short alternatives."""
    graph = defaultdict(list)
    for edge in relations:
        graph[edge["from"]].append(edge)
        graph[edge["to"]].append({**edge, "from": edge["to"], "to": edge["from"],
                                  "fromColumns": edge["toColumns"], "toColumns": edge["fromColumns"]})
    queue = deque([(start, [])])
    distances = {start: 0}
    found = None
    while queue:
        node, path = queue.popleft()
        if node == end:
            if found is not None:
                return None
            found = path
            continue
        if len(path) >= max_hops or found is not None:
            continue
        for edge in graph[node]:
            target = edge["to"]
            distance = len(path) + 1
            if distances.get(target, distance) < distance:
                continue
            distances[target] = distance
            queue.append((target, [*path, edge]))
    return found


class SchemaRetriever:
    """Rank evidence for authoring. A vector hit never authorizes a query or a join."""

    def __init__(self, schema, encoder, entries, passages):
        self.index = schema.index
        self.tables = schema.keys
        self.relations = schema.layer.catalog["relations"]
        self.datasets = {item["table"]: key for key, item in schema.datasets.items()}
        self.encoder = encoder
        self.entries = entries
        self.passages = passages
        self.domain_tables = defaultdict(set)
        for _, area, name, _ in entries:
            if name:
                self.domain_tables[area].add(name)

    def search(self, query, *, allowed_tables, domain=None, srid=None, spatial_type=None, limit=3):
        if not query.strip() or limit < 1 or self.passages is None:
            return []
        visible = self.tables.keys() & set(allowed_tables)
        allowed_ids = {self.datasets[name] for name in visible if name in self.datasets}
        names = set(self.index.verbatim(query, domain, allowed=allowed_ids))
        columns = set(self.index.by_column(query, domain, allowed=allowed_ids))
        scores = self.encoder.scores(query, self.passages)
        domain_scores = {area: score for (_, area, name, _), score in zip(self.entries, scores, strict=True)
                         if name is None and self.domain_tables[area] <= visible}
        candidates = {}
        for (_, area, name, text), score in zip(self.entries, scores, strict=True):
            if name not in visible or domain and area != domain:
                continue
            fields = self.tables[name]["columns"]
            if srid is not None or spatial_type:
                if not any((srid is None or info["srid"] == srid)
                           and (not spatial_type or spatial_type.upper() in (info["type"], info["kind"].upper()))
                           for field in fields if (info := field.get("spatial"))):
                    continue
            dataset = self.datasets.get(name)
            priority = 2 if dataset in names else 1 if dataset in columns else 0
            if area in domain_scores:
                score = 0.8 * score + 0.2 * domain_scores[area]
            if name not in candidates or score > candidates[name]["score"]:
                candidates[name] = {"table": name, "domain": area, "priority": priority,
                                    "score": score, "passage": text, "columns": fields,
                                    "relations": [edge for edge in self.relations if name in (edge["from"], edge["to"])
                                                  and {edge["from"], edge["to"]} <= visible]}
        return sorted(candidates.values(), key=lambda hit: (-hit["priority"], -hit["score"], hit["table"]))[:limit]

    def path(self, start, end, *, allowed_tables):
        visible = self.tables.keys() & set(allowed_tables)
        if start not in visible or end not in visible:
            return None
        edges = [edge for edge in self.relations if {edge["from"], edge["to"]} <= visible]
        return join_path(edges, start, end)
