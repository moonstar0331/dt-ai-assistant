"""Retrieve local park schema metadata and counting definitions for the map assistant."""

from dataclasses import dataclass
import json
from pathlib import Path
import re

from build_knowledge_cards import CARD_ID, unique_object
from schema_catalog import read_table

KNOWLEDGE = Path(__file__).resolve().parents[1] / "knowledge"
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
COUNT_UNAVAILABLE = {
    "ko": "현재 공원 수를 조회할 수 없습니다. 공원 통계의 집계 기준은 설명할 수 있습니다.",
    "en": "Current park totals are unavailable here. I can explain how the park statistics count records.",
    "ar": "إجمالي عدد الحدائق غير متاح هنا. يمكنني شرح طريقة احتساب سجلات الحدائق.",
}


def localized(value):
    return (isinstance(value, dict) and value.keys() == {"ko", "en"}
            and all(isinstance(text, str) and text.strip() for text in value.values()))


@dataclass(frozen=True)
class SchemaPassage:
    id: str
    title: dict[str, str]
    text: dict[str, str]
    identifiers: frozenset[str]


class SchemaKnowledge:
    def __init__(self, dataset, definition, *, metadata_status="curated", metadata=None):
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
        self.metadata_status = metadata_status
        self.dataset = dataset
        self.definition = definition
        self.metadata = metadata
        technical_fields = {key for key, label in fields.items()
                            if not re.search(rf"\b{re.escape(key)}\b", label["en"], re.IGNORECASE)}
        identifiers = frozenset({dataset["table"], dataset["table"].rsplit(".", 1)[-1], *technical_fields})
        schema_text = {
            lang: ", ".join(label[lang] for label in fields.values()) + ". " + dataset["limits"][lang]
            for lang in dataset["title"]
        }
        self.passages = {
            "metadata": SchemaPassage(dataset["id"], dataset["title"], schema_text, identifiers),
            "definition": SchemaPassage(definition["id"], definition["title"], definition["definition"], identifiers),
        }

    @classmethod
    def load(cls, folder=KNOWLEDGE, *, ddl_path=None):
        dataset = json.loads((folder / "schema/parks.json").read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        definition = json.loads((folder / "semantics/park-count.json").read_text(encoding="utf-8"),
                                object_pairs_hook=unique_object)
        source = ddl_path if ddl_path is not None else KNOWLEDGE.parents[1] / dataset["source"]
        metadata_status = "curated"
        metadata = None
        if ddl_path is not None or source.is_file():
            try:
                metadata = read_table(source, dataset["table"])
            except (OSError, ValueError):
                metadata_status = "unavailable"
            else:
                fields_match = set(dataset["fields"]) <= metadata["columns"].keys()
                expected_key = set(definition["entity_key_candidate"])
                key_matches = any(set(key) == expected_key for key in metadata["unique_keys"])
                metadata_status = "verified" if fields_match and key_matches else "drift"
        return cls(dataset, definition, metadata_status=metadata_status, metadata=metadata)

    def topic(self, normalized):
        if not self.domain.search(normalized):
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
