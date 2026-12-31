"""Retrieve local park schema metadata and counting definitions for the map assistant."""

from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple
import re

from app.retrieval.card_format import CARD_ID
from app.retrieval.schema_definitions import domain_definition, table_definition
from app.retrieval.schema_retrieval import SchemaIndex
from app.retrieval.semantic_layer import SemanticLayer, localized

KNOWLEDGE = Path(__file__).resolve().parents[2] / "knowledge"
# The answer path still serves one domain; E-32.4 generalizes it.
ANSWER_DOMAIN = "asset-park"
METADATA = re.compile(
    r"데이터|메타데이터|스키마|테이블|항목|컬럼|필드|속성|갱신|업데이트"
    r"|\b(?:data|dataset|metadata|schema|table|columns?|fields?|attributes?|coverage|refresh)\b"
    r"|بيانات|مخطط|أعمدة|اعمدة|حقول|خصائص|تحديث"
)
DEFINITION = re.compile(
    r"집계(?:는|를)?\s*(?:기준|단위|방식|정의|어떻게)|어떻게\s*집계|중복|고유\s*(?:공원|식별)"
    r"|(?:행|레코드)\s*수|(?:공원\s*(?:수|개수)|계획\s*공원).{0,12}(?:기준|정의|포함|세는)"
    r"|\b(?:row count|record count|distinct|duplicates?|counting rules?|how (?:do|are|is).{0,24}count)\b"
    r"|تكرار|عدد الصفوف|كيف (?:يتم )?حساب|طريقة العد"
)
FIELD_QUANTITY = re.compile(
    r"(?:항목|컬럼|필드|속성)(?:이|가|은|는)?\s*(?:몇|개수)|몇\s*(?:개의?\s*)?(?:항목|컬럼|필드|속성)"
    r"|\bhow many (?:data(?:set)? )?(?:columns|fields|attributes)\b|كم (?:عدد )?(?:الحقول|حقلا|حقول|الأعمدة|الاعمدة)"
)
QUANTITY = re.compile(
    r"몇\s*(?:개|곳|건|군데)|(?:총\s*)?공원\s*(?:수|개수|총계)(?=$|\s|[가를는은?!.])"
    r"|\b(?:how many|number of parks|count (?:of )?(?:the )?parks|parks? (?:total|count))\b"
    r"|كم\s+(?:عدد\s+)?(?:الحدائق|حديقة|منتزه)|عدد\s+(?:الحدائق|المنتزهات)"
)
USAGE = re.compile(
    r"어떻게\s*(?:봐|보|열|검색|사용|표시|활용)"
    r"|\bhow (?:do|can|should) i\b.{0,20}\b(?:view|see|open|use|display)\b"
    r"|كيف\s+(?:أعرض|اعرض|أفتح|افتح|أستخدم|استخدم)"
)
# Other domains answer field questions only; their counts are not readable (E-32 scope).
OTHER_QUANTITY = re.compile(r"몇\s*(?:개|곳|건|군데)|\bhow many\b|(?:^|\s)كم(?:\s|$)")
AUDIT_FIELD = re.compile(r"(?:objectid|globalid|global_id|id|fid|geom|row_id|shape_.*|created_.*|last_edited_.*|updated_.*)", re.IGNORECASE)
PASSAGE_LIMIT = 3200
TABLE_LIMIT = 3000
MORE_FIELDS = {"ko": "외 {count}개 항목", "en": "and {count} more fields", "ar": "و{count} حقلاً آخر"}
DOMAIN_COUNT_UNAVAILABLE = {
    "ko": "현재 {title} 수치는 조회할 수 없습니다. 항목과 의미는 설명할 수 있습니다.",
    "en": "Current figures for {title} are unavailable here. I can explain its fields and meanings.",
    "ar": "الأرقام الحالية لـ{title} غير متاحة هنا. يمكنني شرح حقولها ومعانيها.",
}
COUNT_UNAVAILABLE = {
    "ko": "현재 공원 수를 조회할 수 없습니다. 공원 통계의 집계 기준은 설명할 수 있습니다.",
    "en": "Current park totals are unavailable here. I can explain how the park statistics count records.",
    "ar": "إجمالي عدد الحدائق غير متاح هنا. يمكنني شرح طريقة احتساب سجلات الحدائق.",
}


def source_title(title):
    """The /plan response contract carries Korean and English titles only."""
    return {lang: title[lang] for lang in ("ko", "en")}


@dataclass(frozen=True)
class SchemaPassage:
    id: str
    title: dict[str, str]
    text: dict[str, str]
    identifiers: frozenset[str]


class SchemaMatch(NamedTuple):
    domain: str
    topic: str


def alias_pattern(alias):
    return rf"(?<![a-z]){re.escape(alias.casefold())}(?![a-z])" if alias.isascii() else re.escape(alias)


def field_description(dataset, name, label, lang):
    text = label.get(lang) or label["en"]
    comment = dataset.get("comments", {}).get(name)
    return f"{text} ({comment})" if comment and comment not in text else text


def domain_passage_text(domain, lang):
    """Table titles with a few field labels each, shortened until it fits the source budget."""
    for per_table in (8, 5, 3, 0):
        parts = []
        for dataset in domain["datasets"]:
            labels = [field_description(dataset, name, label, lang) for name, label in dataset["fields"].items()
                      if not AUDIT_FIELD.fullmatch(name)][:per_table]
            parts.append(dataset["title"][lang] + (f" ({', '.join(labels)})" if labels else ""))
        text = "; ".join(parts) + ". " + domain["datasets"][0]["limits"][lang]
        if len(text) <= PASSAGE_LIMIT:
            break
    return text


def table_passage(dataset):
    """Every field label of one table (within TABLE_LIMIT characters) as an answer source."""
    text = {}
    for lang in dataset["title"]:
        labels = [field_description(dataset, name, label, lang) for name, label in dataset["fields"].items()]
        shown, size = [], len(dataset["title"][lang]) + 2
        for label in labels:
            if size + len(label) + 2 > TABLE_LIMIT:
                break
            shown.append(label)
            size += len(label) + 2
        more = f" ({MORE_FIELDS[lang].format(count=len(labels) - len(shown))})" if len(shown) < len(labels) else ""
        text[lang] = f"{dataset['title'][lang]}: {', '.join(shown)}{more}. {dataset['limits'][lang]}"
    identifiers = {dataset["table"], dataset["table"].rsplit(".", 1)[-1]}
    identifiers |= {field for field, label in dataset["fields"].items()
                    if not re.search(rf"\b{re.escape(field)}\b", label["en"], re.IGNORECASE)}
    return SchemaPassage(dataset["id"], source_title(dataset["title"]), text, frozenset(identifiers))


DEFINITION_TITLE = {"ko": "{title} 행·고유 키", "en": "{title} rows and keys", "ar": "{title} الصفوف والمفاتيح"}


def definition_passage(passage_id, title, text, identifiers):
    return SchemaPassage(f"{passage_id}-definition", source_title({lang: DEFINITION_TITLE[lang].format(title=title[lang]) for lang in title}),
                         text, identifiers)


@dataclass(frozen=True)
class DomainKnowledge:
    """A domain without an executable statistic: it answers field and meaning questions only."""
    id: str
    title: dict[str, str]
    aliases: tuple[str, ...]
    status: str
    passage: SchemaPassage

    def alias_length(self, normalized):
        return max((len(alias) for alias in self.aliases if re.search(alias_pattern(alias), normalized)), default=0)


class SchemaKnowledge:
    def __init__(self, dataset, definition, *, metadata_status="curated", metadata=None, layer=None, others=(), index=None):
        self.metadata_status = metadata_status
        self.dataset = dataset
        self.definition = definition
        self.metadata = metadata
        self.layer = layer
        self.others = {other.id: other for other in others}
        self.index = index
        self.retriever = None
        self.keys = ({table["name"]: table for domain in layer.catalog["domains"] for table in domain["tables"]}
                     if layer is not None and layer.catalog is not None else {})
        self.datasets = ({item["id"]: item for domain in layer.domains.values() for item in domain["datasets"]}
                         if layer is not None else {})
        if dataset is None:
            self.passages = {}
            return
        fields, aliases = dataset["fields"], dataset["aliases"]
        if (not fields or not all(localized(label) for label in fields.values())
                or not localized(dataset["limits"]) or not localized(definition["definition"])
                or not aliases or not all(isinstance(alias, str) and alias.strip() for alias in aliases)):
            raise ValueError("공원 스키마의 항목, 검색어, 한·영 설명을 확인해 주세요.")
        if (definition["dataset"] != dataset["id"] or not definition["entity_key_candidate"]
                or not set(definition["entity_key_candidate"]) <= fields.keys()
                or not set(definition["dimensions"]) <= fields.keys()
                or definition["query_status"] != "definition-only"):
            raise ValueError("공원 집계 정의의 데이터 참조 또는 조회 상태가 올바르지 않습니다.")
        if (any(not CARD_ID.fullmatch(item["id"]) or not localized(item["title"]) for item in (dataset, definition))
                or dataset["id"] == definition["id"]):
            raise ValueError("공원 스키마와 집계 정의에 고유한 식별자와 한·영 제목이 필요합니다.")
        self.domain = re.compile("|".join(
            rf"(?<![a-z]){re.escape(alias.casefold())}(?![a-z])" if alias.isascii() else re.escape(alias)
            for alias in aliases
        ))
        technical_fields = {key for key, label in fields.items()
                            if not re.search(rf"\b{re.escape(key)}\b", label["en"], re.IGNORECASE)}
        identifiers = frozenset({dataset["table"], dataset["table"].rsplit(".", 1)[-1], *technical_fields})
        schema_text = {
            lang: ", ".join(field_description(dataset, name, label, lang) for name, label in fields.items())
            + ". " + dataset["limits"][lang]
            for lang in dataset["title"]
        }
        self.passages = {
            "metadata": SchemaPassage(dataset["id"], source_title(dataset["title"]), schema_text, identifiers),
            "definition": SchemaPassage(definition["id"], source_title(definition["title"]), definition["definition"], identifiers),
        }

    @classmethod
    def load(cls, folder=KNOWLEDGE, *, ddl_path=None, live_erd=None, live_scope=None):
        layer = SemanticLayer.load(folder / "semantics/domains", scope_path=folder / "schema/scope.json",
                                   ddl_path=ddl_path, live_erd=live_erd, live_scope=live_scope)
        domain = layer.domains.get(ANSWER_DOMAIN, {})
        definition = next((item for item in domain.get("metrics", []) if item["id"] == "park-count-definition"), None)
        dataset = (next(({**item, "aliases": domain["aliases"]} for item in domain["datasets"]
                         if item["id"] == definition["dataset"]), None) if definition else None)
        metadata = None
        if dataset and layer.catalog:
            table = next((item for domain in layer.catalog["domains"] for item in domain["tables"]
                          if item["name"] == dataset["table"]), None)
            if table:
                version = live_erd["source"].get("version") if live_erd is not None else layer.catalog["ddl_sha256"]
                metadata = {"table": table["name"], "comment": table.get("comment"), "unique_keys": table["uniqueKeys"],
                            "columns": {column["name"]: {"ddl": column["type"], "comment": column.get("comment")}
                                        for column in table["columns"]}, "ddl_sha256": version}
        others = []
        for name, other in layer.domains.items():
            if name == ANSWER_DOMAIN and dataset:
                continue
            title = layer.titles[name]
            identifiers = {table["table"] for table in other["datasets"]} | {table["table"].rsplit(".", 1)[-1] for table in other["datasets"]}
            identifiers |= {field for table in other["datasets"] for field, label in table["fields"].items()
                            if not re.search(rf"\b{re.escape(field)}\b", label["en"], re.IGNORECASE)}
            text = {lang: domain_passage_text(other, lang) for lang in title}
            others.append(DomainKnowledge(name, title, tuple(other["aliases"]), layer.status[name],
                                          SchemaPassage(name, source_title(title), text, frozenset(identifiers))))
        return cls(dataset, definition, metadata_status=layer.status.get(ANSWER_DOMAIN, "unavailable"), metadata=metadata, layer=layer,
                   others=others, index=SchemaIndex(layer))

    def build_index(self, repository, encoder, source):
        from app.retrieval.schema_indexer import build_schema_index

        self.retriever = build_schema_index(self, repository, encoder, source)

    def match(self, normalized):
        """The domain and topic a question is about, or None. The park domain wins whenever it has a topic."""
        if topic := self.topic(normalized):
            return SchemaMatch(ANSWER_DOMAIN, topic)
        # A table title named verbatim identifies the domain better than a broad alias does.
        named = self.index.domain_for(normalized) if self.index is not None else None
        if named and (topic := self.other_topic(normalized)) in {"metadata", "definition"}:
            return SchemaMatch(named, topic)
        found = [(other.alias_length(normalized), other) for other in self.others.values()]
        length, other = max(found, key=lambda item: item[0], default=(0, None))
        # Without a verified definition the park domain is one of the others, but its count still comes from the app API.
        quantity = QUANTITY if other is not None and other.id == ANSWER_DOMAIN else OTHER_QUANTITY
        topic = self.other_topic(normalized, quantity) if length else None
        return SchemaMatch(other.id, topic) if topic else None

    def verified_domain_for_service(self, normalized):
        """Resolve a service question even when it has no field or metric topic."""
        if self.layer is None:
            return None
        candidates = {name for name, domain in self.layer.domains.items()
                      if any(re.search(alias_pattern(alias), normalized) for alias in domain["aliases"])}
        if self.index is not None and (named := self.index.domain_for(normalized)):
            candidates.add(named)
        if len(candidates) != 1:
            return None
        name = candidates.pop()
        return name if self.layer.status[name] == "verified" else None

    @staticmethod
    def other_topic(normalized, quantity=OTHER_QUANTITY):
        """The topic of a question about a domain whose statistic is not executable."""
        if DEFINITION.search(normalized):
            return "definition"
        if FIELD_QUANTITY.search(normalized):
            return "metadata"
        if quantity.search(normalized):
            return "quantity"
        if METADATA.search(normalized) and not USAGE.search(normalized):
            return "metadata"
        return None

    def definition_passages(self, domain, normalized):
        """Row and key passages for the tables a question names, else for the domain; None keeps the park definition."""
        keys = self.index.tables(normalized, domain) if self.index is not None else []
        if domain == ANSWER_DOMAIN and self.dataset:
            keys = [key for key in keys if key != self.dataset["id"]]
            if not keys:
                return None
        if not self.keys:
            return []
        passages = []
        for key in keys:
            dataset = self.datasets[key]
            passages.append(definition_passage(key, dataset["title"], table_definition(dataset, self.keys[dataset["table"]]),
                                               table_passage(dataset).identifiers))
        if passages:
            return passages
        other = self.others[domain]
        tables = [self.keys[item["table"]] for item in self.layer.domains[domain]["datasets"]]
        return [definition_passage(domain, other.title, domain_definition(other.title, tables), other.passage.identifiers)]

    def table_passages(self, domain, normalized):
        """Passages of the tables a field question names, or [] to use the domain-level passage."""
        if self.index is None:
            return []
        keys = self.index.tables(normalized, domain)
        if domain == ANSWER_DOMAIN and self.dataset and keys in ([], [self.dataset["id"]]):
            return []
        return [table_passage(self.datasets[key]) for key in keys]

    def answer_passages(self, match, normalized):
        """Resolve the sources shared by chat and the administrator's retrieval preview."""
        domain, topic = match
        if topic == "definition":
            tables = self.definition_passages(domain, normalized)
            if tables == []:
                return []
        else:
            tables = self.table_passages(domain, normalized) if topic == "metadata" else []
        if tables:
            return tables
        if domain == ANSWER_DOMAIN and self.dataset:
            return [self.passages[topic]]
        return [self.others[domain].passage]

    def status(self, domain):
        return self.metadata_status if domain == ANSWER_DOMAIN and self.dataset else self.others[domain].status

    def topic(self, normalized):
        if not self.dataset or not self.domain.search(normalized):
            return None
        if DEFINITION.search(normalized):
            return "definition"
        if FIELD_QUANTITY.search(normalized):
            return "metadata"
        if QUANTITY.search(normalized):
            return "quantity"
        if METADATA.search(normalized) and not USAGE.search(normalized):
            return "metadata"
        return None
