"""Produce isolated, evidence-bound drafts from a filtered schema snapshot."""

from datetime import datetime, timezone
import json
import re

from app.api.assistant_inspector import AssistantInspector, MAPPER_ID
from app.infrastructure.schema_repository import digest
from app.llm.gateway import ModelGateway
from app.llm.llama_server import CONTEXT
from app.prompts.semantic import OUTPUT_TOKENS, PROMPT_VERSION, authoring_request
from app.retrieval.card_format import unique_object
from app.retrieval.schema_knowledge import ANSWER_DOMAIN
from app.retrieval.semantic_layer import check_against_ddl, trilingual


LANGUAGES = ("ko", "en", "ar")
SCRIPTS = {"ko": re.compile(r"[가-힣]"), "en": re.compile(r"[a-zA-Z]"), "ar": re.compile(r"[\u0600-\u06ff]")}
GROUPING = re.compile(r"type|class|status|district|municipality|city|region|year|category|zone|use|planned", re.I)
VARIANT = re.compile(r"_(?:ar|en|ko|resolved)$", re.I)
PARK_CASE = """CASE WHEN f.planned_park = '1' THEN '99' ELSE f."CLASSIFICATION"::text END AS asset_type"""


def parse_selection(completion, schema):
    """Check the response independently of the model server's JSON grammar."""
    if completion.finish != "stop" or completion.thinking or completion.output_tokens > OUTPUT_TOKENS:
        raise ValueError("incomplete_output")
    try:
        value = json.loads(completion.reply, object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        raise ValueError("invalid_output") from None
    properties = schema["properties"]
    if not isinstance(value, dict) or value.keys() != properties.keys():
        raise ValueError("invalid_output")
    for key, spec in properties.items():
        selected = value[key]
        if key == "dimensions":
            if (not isinstance(selected, list) or len(selected) > spec["maxItems"]
                    or not all(isinstance(item, str) and item and item in spec["items"]["enum"] for item in selected)
                    or len(set(selected)) != len(selected)):
                raise ValueError("invalid_reference")
        elif not isinstance(selected, str) or selected not in spec["enum"]:
            raise ValueError("invalid_reference")
    return value


def candidate_fields(fields, grouping=()):
    """Use one representative per translated or resolved field, preferring an original column."""
    def rank(name):
        field = fields[name]
        return (field["role"] != "spatial", name not in grouping, not GROUPING.search(name),
                bool(VARIANT.search(name)), name)

    selected = {}
    for name in sorted(fields, key=rank):
        field = fields[name]
        if (field["role"] not in {"time", "spatial", "dimension"} and name not in grouping) or not field["label"]:
            continue
        base = name.casefold()
        while VARIANT.search(base):
            base = VARIANT.sub("", base)
        selected.setdefault(base, name)
    return list(selected.values())[:16]


def park_evidence(schema, table):
    """The existing preview checks the mapper and both joins against the current schema."""
    if not schema.dataset or table != schema.dataset["table"] or schema.metadata_status != "verified":
        return [], {}
    definition = schema.definition
    joins = schema.layer.domains[ANSWER_DOMAIN]["joins"]
    if check_against_ddl({"datasets": [schema.dataset], "metrics": [definition], "joins": joins}, schema.keys):
        return [], {}
    inspector = AssistantInspector(schema)
    if len(inspector.catalog["joins"]) != 2 or not inspector.mapper_sql:
        return [], {}
    sql = " ".join(inspector.mapper_sql.split())
    if PARK_CASE not in sql or 'GROUP BY 1, d."ORIGINALLA", m."MUNICIPA_2", m."MUNICIPA_1"' not in sql:
        return [], {}
    municipality = schema.keys[joins[1]["right"]]
    if not {"MUNICIPA_1", "MUNICIPA_2"} <= {column["name"] for column in municipality["columns"]}:
        return [], {}
    source = definition["source"] + "#" + MAPPER_ID
    evidence = {"source": source, "version": digest(sql), "inferred": False}
    relationships = [{**link, **evidence, "kind": "mapper"} for link in inspector.catalog["joins"]]
    metric = {"id": definition["id"], "title": definition["title"], "function": "COUNT", "unit": "rows",
              "grain": "joined_rows", "filter": {"column": "amanacode", "parameter": "amanaCode"},
              "group_by": [{"table": table, "columns": ["planned_park", "CLASSIFICATION"],
                            "rule": {"when": {"planned_park": "1"}, "value": "99", "otherwise": "CLASSIFICATION"}},
                           {"table": joins[0]["right"], "columns": ["ORIGINALLA"]},
                           {"table": joins[1]["right"], "columns": ["MUNICIPA_2", "MUNICIPA_1"]}],
              "entity_key_candidate": definition["entity_key_candidate"],
              "distinct": False, "query_status": "definition-only", **evidence}
    return relationships, {metric["id"]: metric}


def labelled_fields(vocabulary, table, dataset, domain):
    """Every published column with its label and the file or rule that the label comes from."""
    fields = {}
    for column in table["columns"]:
        key = column["name"]
        comment = column.get("comment")
        label = vocabulary.label(key, comment if comment in vocabulary.comments else None)
        if label:
            source = "comments.tsv" if label["by"] == "comment" else "name-rule"
        else:
            label = dataset["fields"].get(key)
            source = f"knowledge/semantics/domains/{domain}.json" if label else "schema"
        if not trilingual(label):
            label = None
        fields[key] = {"label": label, "source": source,
                       "inferred": bool(label and label.get("by") in {"name-rule", "comment-of-same-name"}),
                       "type": column["type"], "role": column["role"], "nullable": column["nullable"]}
        if comment:
            fields[key]["comment"] = comment
        if column.get("spatial"):
            fields[key]["spatial"] = column["spatial"]
    return fields


def table_title(vocabulary, table_name, dataset):
    if table_name in vocabulary.tables:
        return dict(zip(LANGUAGES, vocabulary.tables[table_name], strict=True))
    return dataset["title"]


def review_questions(domain, metrics, metric, fields, spatial):
    """What a person has to decide. The checks ask again, so a draft cannot drop a question."""
    review = ["집계 대상의 중복 제거와 삭제 데이터 포함 기준을 확인하세요.",
              "도메인 용어가 이 테이블의 의미와 일치하는지 확인하세요."]
    if domain == "building":
        review.append("건물 유형의 분류 기준과 건물 한 채를 구분하는 식별 기준을 확인하세요.")
    if not metrics:
        review.append("검증된 집계 근거가 없어 지표를 보류했습니다.")
    elif not metric:
        review.append("모델이 집계 후보 선택을 보류했습니다.")
    if any(not field["label"] for field in fields.values()):
        review.append("설명이 없는 컬럼의 업무 의미를 확인하세요.")
    if spatial:
        review.append("공간 컬럼의 표현 대상과 좌표계, 분석 도구 지원 여부를 확인하세요.")
    return review


class SemanticGenerator:
    def __init__(self, schema, vocabulary, model: ModelGateway, *, model_id, model_version):
        if schema.retriever is None:
            raise ValueError("스키마 색인이 필요합니다.")
        self.schema = schema
        self.vocabulary = vocabulary
        self.model = model
        self.model_info = {"id": model_id, "version": model_version}

    def generate(self, domain, table_name):
        schema = self.schema
        if schema.layer.status.get(domain) != "verified":
            raise ValueError("검증된 도메인만 초안을 만들 수 있습니다.")
        current = schema.layer.domains[domain]
        dataset = next((item for item in current["datasets"] if item["table"] == table_name), None)
        if dataset is None or table_name not in schema.keys:
            raise ValueError("선택한 테이블이 도메인의 허용 범위에 없습니다.")
        table = schema.keys[table_name]
        title = table_title(self.vocabulary, table_name, dataset)
        fields = labelled_fields(self.vocabulary, table, dataset, domain)
        hits = schema.retriever.search(table_name, allowed_tables=schema.keys, domain=domain, limit=1)
        if not hits or hits[0]["table"] != table_name:
            raise ValueError("선택한 테이블의 검색 근거를 찾지 못했습니다.")
        hit = hits[0]
        joins, metrics = park_evidence(schema, table_name)
        relations = [{**edge, "kind": "foreign", "source": "schema", "inferred": False}
                     for edge in hit["relations"]] + joins
        aliases = {lang: [alias for alias in current["aliases"] if SCRIPTS[lang].search(alias)
                          and alias.casefold() != title[lang].casefold()] for lang in LANGUAGES}
        # The model sees a bounded set of candidates. The full field mapping stays in the draft.
        grouping = {key for metric in metrics.values() for group in metric["group_by"]
                    if group["table"] == table_name for key in group["columns"]}
        candidates = candidate_fields(fields, grouping)
        refs = {f"c{i}": name for i, name in enumerate(candidates)}
        context = {"table": table_name, "title": title, "aliases": aliases, "comment": table.get("comment"),
                   "fields": {key: {"column": name, "label": fields[name]["label"]["en"],
                                    "role": "dimension" if name in grouping else fields[name]["role"],
                                    "type": fields[name]["type"]} for key, name in refs.items()},
                   "relations": relations, "metrics": {key: item["title"]["en"] for key, item in metrics.items()},
                   "evidence": hit["passage"][:600]}
        while True:
            messages, output_schema = authoring_request(context)
            if self.model.count_tokens(messages) + OUTPUT_TOKENS <= CONTEXT:
                break
            if len(context["fields"]) <= 1:
                raise ValueError("context_limit")
            for _ in range(len(context["fields"]) // 2):
                context["fields"].popitem()
        completion = self.model.complete(messages, output_schema, max_tokens=OUTPUT_TOKENS)
        if completion.prompt_tokens + completion.output_tokens > CONTEXT:
            raise ValueError("context_limit")
        selection = parse_selection(completion, output_schema)
        dimensions = [refs[key] for key in selection["dimensions"]]
        spatial = refs.get(selection["spatial"])
        metric = metrics.get(selection["metric"])
        review = review_questions(domain, metrics, metric, fields, spatial)
        return {
            "version": 1, "domain": domain, "table": table_name, "dataset": dataset["id"],
            "created_at": datetime.now(timezone.utc).isoformat(), "model": self.model_info,
            "prompt_version": PROMPT_VERSION, "schema_version": schema.retriever.version,
            "source": schema.layer.catalog["source"], "validation_status": "REFERENCE_CHECKED",
            "approval_status": "DRAFT", "review": review,
            "facts": {"kind": table["kind"], "comment": table.get("comment"),
                      "primary_key": table["primaryKey"], "unique_keys": table["uniqueKeys"],
                      "fields": {key: {k: v for k, v in item.items() if k in {"type", "nullable", "spatial", "comment"}}
                                 for key, item in fields.items()}, "relations": relations},
            "proposal": {"inferred": True, "title": title, "aliases": {lang: selection[lang] for lang in LANGUAGES
                                                                       if selection[lang]},
                         "fields": {key: {k: item[k] for k in ("label", "source", "inferred", "role")}
                                    for key, item in fields.items()},
                         "dimensions": dimensions, "spatial_field": spatial, "metrics": [metric] if metric else [],
                         "description": describe(title, fields, dimensions, spatial),
                         "evidence": {"table": table_name, "passage_hash": digest(hit["passage"]),
                                      "candidate_fields": [refs[key] for key in context["fields"]], "aliases": "curated-domain",
                                      "title": "tables.tsv" if table_name in self.vocabulary.tables else
                                      f"knowledge/semantics/domains/{domain}.json"}},
        }


def describe(title, fields, dimensions, spatial):
    """Render the local model's choices in three languages without accepting free-form rules."""
    description = {}
    for lang in LANGUAGES:
        entity = title[lang]
        parts = [fields[key]["label"][lang] for key in dimensions]
        if spatial:
            parts.append(fields[spatial]["label"][lang])
        terms = ", ".join(parts)
        if not terms:
            description[lang] = entity
        elif lang == "ko":
            description[lang] = f"{entity} 관련 데이터입니다. 분석 후보 항목은 {terms}입니다."
        elif lang == "en":
            description[lang] = f"Data about {entity}. Candidate analysis fields: {terms}."
        else:
            description[lang] = f"بيانات عن {entity}. الحقول المقترحة للتحليل: {terms}."
    return description
