"""Check a semantic draft against the current schema, scope and mapper. No model and no database rows are used.

``blocking`` findings contradict something the program can verify. ``review`` findings need a person: passing the
check never means that the business meaning is right.
"""

import re
import unicodedata

from app.infrastructure.schema_policy import UNSAFE_COMMENT
from app.infrastructure.schema_repository import canonical, digest
from app.infrastructure.semantic_repository import source_key
from app.retrieval.schema_indexer import schema_documents, schema_metadata
from app.retrieval.semantic_generator import (LANGUAGES, SCRIPTS, describe, labelled_fields, park_evidence, review_questions,
                                              table_title)
from app.retrieval.semantic_layer import trilingual


VERSION = "semantic-check-v1"
DRAFT_KEYS = {"version", "domain", "table", "dataset", "created_at", "model", "prompt_version", "schema_version",
              "source", "validation_status", "approval_status", "review", "facts", "proposal"}
FACT_KEYS = {"kind", "comment", "primary_key", "unique_keys", "fields", "relations"}
PROPOSAL_KEYS = {"inferred", "title", "aliases", "fields", "dimensions", "spatial_field", "metrics", "description", "evidence"}
EVIDENCE_KEYS = {"table", "passage_hash", "candidate_fields", "aliases", "title"}
FIELD_KEYS = {"label", "source", "inferred", "role"}
ROLES = {"identifier", "time", "measure", "dimension", "spatial"}
GUESSED = {"name-rule", "comment-of-same-name"}


def check_shape(draft):
    """Raise ``ValueError`` for a file that is not an unapproved draft; only its shape is looked at."""
    def texts(value):
        return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)

    def objects(value):
        return isinstance(value, list) and all(isinstance(item, dict) for item in value)

    def strings(value):
        return isinstance(value, dict) and all(isinstance(item, str) for item in value.values())

    facts, proposal = (draft.get("facts"), draft.get("proposal")) if isinstance(draft, dict) else (None, None)
    valid = (
        isinstance(facts, dict) and isinstance(proposal, dict) and draft.keys() == DRAFT_KEYS
        and facts.keys() == FACT_KEYS and proposal.keys() == PROPOSAL_KEYS
        and type(draft["version"]) is int and draft["version"] == 1
        and all(isinstance(draft[key], str) and draft[key] for key in
                ("domain", "table", "dataset", "created_at", "prompt_version", "schema_version"))
        and draft["validation_status"] == "REFERENCE_CHECKED"
        and isinstance(draft["model"], dict) and draft["model"].keys() == {"id", "version"}
        and all(isinstance(value, str) and value for value in draft["model"].values())
        and (isinstance(draft["source"], str) and draft["source"]
             or strings(draft["source"]) and {"kind", "id"} <= draft["source"].keys()) and texts(draft["review"])
        and isinstance(facts["fields"], dict) and all(isinstance(item, dict) and isinstance(item.get("type"), str)
                                                    for item in facts["fields"].values())
        and texts(facts["primary_key"]) and isinstance(facts["unique_keys"], list) and all(map(texts, facts["unique_keys"]))
        and objects(facts["relations"]) and proposal["inferred"] is True and isinstance(proposal["aliases"], dict)
        and proposal["aliases"].keys() <= set(LANGUAGES) and texts(list(proposal["aliases"].values()))
        and isinstance(proposal["fields"], dict)
        and all(isinstance(item, dict) and item.keys() == FIELD_KEYS and type(item["inferred"]) is bool
                and isinstance(item["source"], str) and isinstance(item["role"], str)
                and (item["label"] is None or strings(item["label"]))
                for item in proposal["fields"].values())
        and texts(proposal["dimensions"]) and (proposal["spatial_field"] is None or isinstance(proposal["spatial_field"], str))
        and objects(proposal["metrics"]) and all(isinstance(item.get("id"), str) and strings(item.get("title"))
                                                 for item in proposal["metrics"]) and strings(proposal["title"]) and strings(proposal["description"])
        and isinstance(proposal["evidence"], dict) and proposal["evidence"].keys() == EVIDENCE_KEYS
        and proposal["evidence"]["table"] == draft["table"] and texts(proposal["evidence"]["candidate_fields"])
        and all(isinstance(proposal["evidence"][key], str) for key in ("passage_hash", "aliases", "title")))
    if not valid:
        raise ValueError("초안 형식이 올바르지 않습니다.")
    if draft["approval_status"] != "DRAFT":
        raise ValueError("승인 전 초안(DRAFT)만 다룰 수 있습니다.")


def validate(draft, schema, scope, vocabulary):
    """Return the report of one well-formed draft (``check_shape``) as plain data."""
    if schema.layer.catalog is None:
        raise ValueError("비교할 스키마를 읽을 수 없습니다.")
    report = _Report(schema, scope)
    domain, name = draft["domain"], draft["table"]
    area = next((item for item in scope["domains"] if item["id"] == domain), None)
    table = schema.keys.get(name)
    dataset = next((item for item in schema.layer.domains.get(domain, {}).get("datasets", []) if item["table"] == name), None)
    asked = []
    if source_key(draft["source"]) != source_key(schema.layer.catalog["source"]):
        report.block("source", "source", "초안을 만든 소스와 검사하는 소스가 다릅니다.")
    elif area is None or name not in area["tables"]:
        report.block("scope", "table", "허용 목록의 도메인에 없는 테이블입니다.")
    elif table is None or dataset is None:
        report.block("table_missing", "table", "현재 스키마에서 테이블을 찾을 수 없습니다.")
    else:
        if schema.layer.status.get(domain) != "verified":
            report.block("domain_drift", "domain", "도메인의 기존 정의가 현재 스키마와 맞지 않습니다.")
        if dataset["id"] != draft["dataset"]:
            report.block("dataset", "dataset", f"데이터셋 ID가 {dataset['id']}와 다릅니다.")
        if draft["schema_version"] != report.schema_version:
            report.ask("schema_version", "schema_version", "초안을 만든 뒤 스키마가 바뀌었습니다. 아래 검사는 현재 스키마 기준입니다.")
        joins, metrics = park_evidence(schema, name)
        _structure(report, draft["facts"], table)
        _relations(report, draft["facts"]["relations"], schema, name, joins)
        _metrics(report, draft["proposal"]["metrics"], metrics)
        fields = labelled_fields(vocabulary, table, dataset, domain)
        _proposal(report, draft, table, schema, fields, table_title(vocabulary, name, dataset))
        proposal = draft["proposal"]
        asked = review_questions(domain, metrics, proposal["metrics"], proposal["fields"], proposal["spatial_field"])
    for question in dict.fromkeys(asked + draft["review"]):
        report.ask("question", "review", question)
    return report.data()


class _Report:
    def __init__(self, schema, scope):
        self.schema_version = digest(schema_metadata(schema.layer.catalog))
        self.policy_version = digest(scope)
        self.findings = {"blocking": [], "review": []}

    def block(self, code, path, message):
        self.findings["blocking"].append({"code": code, "path": path, "message": message})

    def ask(self, code, path, message):
        self.findings["review"].append({"code": code, "path": path, "message": message})

    def data(self):
        return {"validator_version": VERSION, "schema_version": self.schema_version,
                "policy_version": self.policy_version, **self.findings}


def _structure(report, facts, table):
    columns = {column["name"]: {key: column[key] for key in ("type", "nullable", "spatial", "comment") if column.get(key) is not None}
               for column in table["columns"]}
    by_case = {column.casefold(): column for column in columns}
    for name in sorted(facts["fields"].keys() - columns.keys()):
        found = by_case.get(name.casefold())
        report.block("column_missing", f"facts.fields.{name}",
                     f"대소문자가 다른 컬럼 {found}이(가) 있습니다." if found else "현재 스키마에 없거나 공개할 수 없는 컬럼입니다.")
    stated_names = {name.casefold() for name in facts["fields"]}
    for name in sorted(name for name in columns if name.casefold() not in stated_names):
        report.block("column_added", f"facts.fields.{name}", "초안에 없는 컬럼입니다.")
    for name in sorted(facts["fields"].keys() & columns.keys()):
        stated = {key: value for key, value in facts["fields"][name].items() if value is not None}
        for key in sorted(stated.keys() | columns[name].keys()):
            if canonical(stated.get(key)) != canonical(columns[name].get(key)):
                report.block("column_changed", f"facts.fields.{name}.{key}", "현재 스키마와 다릅니다.")
    for key, current in (("kind", table["kind"]), ("comment", table.get("comment")),
                         ("primary_key", table["primaryKey"]), ("unique_keys", table["uniqueKeys"])):
        if facts[key] != current:
            report.block("table_changed", f"facts.{key}", "현재 스키마와 다릅니다.")


def _relations(report, stated, schema, name, joins):
    foreign = [{**edge, "kind": "foreign", "source": "schema", "inferred": False}
               for edge in schema.layer.catalog["relations"]
               if name in (edge["from"], edge["to"]) and {edge["from"], edge["to"]} <= schema.keys.keys()]
    expected = foreign + joins
    for index, relation in enumerate(stated):
        if relation not in expected or relation in stated[:index]:
            report.block("relation", f"facts.relations[{index}]", "현재 외래 키나 매퍼에서 같은 관계를 확인할 수 없습니다.")
    if any(relation not in stated for relation in expected):
        report.block("relation_missing", "facts.relations", "현재 스키마나 매퍼에 있는 관계가 빠졌습니다.")
    for join in joins:
        right = schema.keys[join["right"]]
        types = [next(column["type"] for column in schema.keys[join[side]]["columns"] if column["name"] == join[side + "Column"])
                 for side in ("left", "right")]
        path = f"facts.relations.{join['left']}.{join['leftColumn']}"
        if types[0] != types[1]:
            report.ask("join_type", path, f"양쪽 컬럼의 타입이 다릅니다({types[0]}, {types[1]}).")
        if [join["rightColumn"]] not in (right["primaryKey"], *right["uniqueKeys"]):
            report.ask("join_rows", path, f"{join['right']}.{join['rightColumn']}에 유일 제약이 없어 조인하면 행이 늘어날 수 있습니다.")


def _metrics(report, stated, evidence):
    seen = set()
    for index, metric in enumerate(stated):
        path, known = f"proposal.metrics[{index}]", evidence.get(metric["id"])
        if known is None:
            report.block("metric_evidence", path, "집계 근거를 확인할 수 없는 지표입니다.")
            continue
        if known["id"] in seen:
            report.block("metric_duplicate", path, "같은 지표가 두 번 있습니다.")
        seen.add(known["id"])
        for key in sorted((metric.keys() | known.keys()) - {"title"}):
            if canonical(metric.get(key)) != canonical(known.get(key)):  # False is not 0
                report.block("metric_changed", f"{path}.{key}", "확인한 집계 근거와 다릅니다.")
        if not trilingual(metric.get("title")):
            report.block("language", f"{path}.title", "한국어, 영어, 아랍어가 모두 필요합니다.")
        elif metric["title"] != known["title"]:
            report.ask("metric_title", f"{path}.title", "지표 이름이 집계 근거의 이름과 다릅니다.")
        if known["grain"] == "joined_rows":
            report.ask("metric_grain", path, "조인한 결과의 행 수이며 고유 개수가 아닙니다. 업무에서 쓰는 이름과 맞는지 확인하세요.")


def _proposal(report, draft, table, schema, known_fields, known_title):
    proposal, columns = draft["proposal"], {column["name"]: column for column in table["columns"]}
    for key in ("title", "description"):
        if not trilingual(proposal[key]):
            report.block("language", f"proposal.{key}", "한국어, 영어, 아랍어가 모두 필요합니다.")
    if proposal["fields"].keys() != columns.keys():
        report.block("fields", "proposal.fields", "컬럼 설명의 목록이 현재 스키마와 다릅니다.")
    for name in sorted(proposal["fields"].keys() & columns.keys()):
        field, path = proposal["fields"][name], f"proposal.fields.{name}"
        if field["label"] is not None and not trilingual(field["label"]):
            report.block("language", f"{path}.label", "한국어, 영어, 아랍어가 모두 필요합니다.")
        elif any(field[key] != known_fields[name][key] for key in ("label", "source", "inferred")):
            # A person may write a label, but only as "manual". Any other source has to say the same as that source.
            if field["source"] != "manual" and not field["inferred"] or (field["label"] or {}).get("by") in GUESSED:
                report.block("label_source", path, "설명이나 추측 여부가 표시한 출처의 내용과 다릅니다.")
            else:
                report.ask("label_edited", path, "출처의 설명과 다르게 고친 값입니다. 업무 의미를 확인하세요.")
        if field["role"] not in ROLES or (field["role"] == "spatial") != bool(columns[name].get("spatial")):
            report.block("role", f"{path}.role", "컬럼 타입과 맞지 않는 역할입니다.")
        elif field["role"] != columns[name]["role"]:
            report.ask("role", f"{path}.role", f"타입과 이름으로 정한 역할({columns[name]['role']})과 다릅니다.")

    dimensions, spatial = proposal["dimensions"], proposal["spatial_field"]
    for index, name in enumerate(dimensions):
        if name not in columns or columns[name].get("spatial") or name in dimensions[:index]:
            report.block("dimension", f"proposal.dimensions[{index}]", "없는 컬럼, 공간 컬럼 또는 중복된 차원입니다.")
    if spatial is not None:
        info = columns.get(spatial, {}).get("spatial")
        if not info:
            report.block("spatial", "proposal.spatial_field", "현재 스키마의 공간 컬럼이 아닙니다.")
        elif info["srid"] is None or info["type"] is None:
            report.ask("spatial", "proposal.spatial_field", "공간 타입이나 좌표계가 선언되지 않았습니다.")

    if proposal["title"] != known_title:
        report.ask("title", "proposal.title", "제목이 표시한 출처의 내용과 다릅니다.")
    used = [*dimensions, *([spatial] if spatial else [])]
    labels = [proposal["fields"].get(name, {}).get("label") for name in used]
    if (all(trilingual(text) for text in (proposal["title"], *labels))
            and proposal["description"] != describe(proposal["title"], proposal["fields"], dimensions, spatial)):
        report.ask("description", "proposal.description", "설명문이 선택한 차원, 공간 컬럼 또는 제목과 맞지 않습니다.")

    others = {_plain(alias) for area, item in schema.layer.domains.items() if area != draft["domain"] for alias in item["aliases"]}
    for lang, alias in proposal["aliases"].items():
        if not SCRIPTS[lang].search(alias):
            report.ask("alias_language", f"proposal.aliases.{lang}", "표시한 언어의 글자가 없습니다.")
        if _plain(alias) in others:
            report.ask("alias_shared", f"proposal.aliases.{lang}", "다른 도메인도 같은 별칭을 씁니다.")
    written = {key: proposal[key] for key in ("title", "description", "aliases")}
    written |= {f"fields.{name}.label": field["label"] for name, field in proposal["fields"].items()
                if field["label"] and field["label"] != known_fields.get(name, {}).get("label")}
    written |= {f"metrics[{index}].title": metric["title"] for index, metric in enumerate(proposal["metrics"])}
    for path, texts in written.items():
        if any(UNSAFE_COMMENT.search(str(text)) for text in texts.values()):
            report.ask("text", f"proposal.{path}", "주소, 긴 숫자나 지시문으로 보이는 표현이 있습니다.")
    passages = {digest(content) for _, _, name, content in schema_documents(schema.layer) if name == draft["table"]}
    if proposal["evidence"]["passage_hash"] not in passages:
        report.ask("evidence", "proposal.evidence", "초안을 만들 때 쓴 검색 근거가 현재 문서와 다릅니다.")


def _plain(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip().casefold()
