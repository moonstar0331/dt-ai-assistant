"""Inspect the schema and compile a read-only SQL preview from the park statistic definition."""

import re
from textwrap import dedent, indent
from xml.etree import ElementTree

from app.agent.knowledge_answer import language, route_normalized, routing_text, safe_text
from app.agent.router import recognized_tool
from app.tools.park_statistics import CITY_TITLES, requested_city
from app.infrastructure.schema_catalog import ROOT
from app.retrieval.schema_knowledge import ANSWER_DOMAIN, SchemaMatch
from app.retrieval.schema_retrieval import MAX_COLUMN_TABLES, MAX_TABLES, MIN_TERM_LENGTH

MAPPER_ID = "getStatisticsParkByClassification"

# Question templates per kind. Each one must route to the topic its kind promises, which semantic_questions verifies.
QUESTION_TEMPLATES = {
    "quantity": {"ko": "{city}에 공원이 몇 개 있어?", "en": "How many parks are in {city}?",
                 "ar": "كم عدد الحدائق في {city}؟"},
    "definition": {"ko": "공원 통계의 집계 기준은 뭐야?", "en": "What are the counting rules for parks?",
                   "ar": "كيف يتم حساب الحدائق؟"},
    "duplicates": {"ko": "공원 중복 행은 어떻게 구분해?", "en": "How are duplicate parks told apart?",
                   "ar": "كيف يتم التعامل مع تكرار الحدائق؟"},
    "metadata": {"ko": "공원 데이터에는 어떤 항목이 있어?", "en": "What fields does the parks data have?",
                 "ar": "ما هي حقول بيانات الحدائق؟"},
}
# Questions asked of every other domain; {term} is one of the domain's own aliases.
DOMAIN_QUESTIONS = {
    "metadata": {"ko": "{term} 데이터에는 어떤 항목이 있어?", "en": "What fields does the {term} data have?",
                 "ar": "ما هي حقول بيانات {term}؟"},
    "duplicates": {"ko": "{term} 데이터는 중복 행을 어떻게 구분해?", "en": "How are duplicate rows told apart in the {term} data?",
                   "ar": "كيف يتم التعامل مع تكرار صفوف {term}؟"},
}
DOMAIN_TOPIC = {"metadata": "metadata", "duplicates": "definition"}
SCRIPT = {"ko": re.compile(r"[가-힣]"), "en": re.compile(r"[A-Za-z]"), "ar": re.compile(r"[\u0600-\u06FF]")}
EXPECTED_TOPIC = {"quantity": "quantity", "definition": "definition", "duplicates": "definition", "metadata": "metadata"}


def park_mapper_sql(path, joins):
    root = ElementTree.parse(path).getroot()
    select = root.find(f"select[@id='{MAPPER_ID}']")
    if select is None or len(select) != 1 or select[0].tag != "include":
        raise ValueError("Park statistics mapper structure has changed")
    include = select[0]
    tail = root.find(f"sql[@id='{include.get('refid')}']")
    properties = {item.get("name"): item.get("value") for item in include if item.tag == "property"}
    if (tail is None or len(tail) or properties != {"table": "asset_park", "districtCol": "DISTRICTBALADI"}):
        raise ValueError("Park statistics mapper properties have changed")
    sql = "\n".join(dedent(part or "").strip() for part in (select.text, tail.text))
    sql = sql.replace("${table}", properties["table"]).replace("${districtCol}", properties["districtCol"])
    flat_sql = " ".join(sql.split())
    if ("${" in sql or ";" in sql or sql.count("#{") != 1 or not flat_sql.startswith("SELECT ")
            or "WHERE f.amanacode = #{amanaCode} GROUP BY " not in flat_sql
            or "COUNT(*) AS cnt" not in flat_sql or "FROM asset_park AS f" not in flat_sql
            or any(join["sql"] not in flat_sql for join in joins)):
        raise ValueError("Park statistics SQL no longer matches the preview")
    return sql


class AssistantInspector:
    def __init__(self, schema, *, ddl_path=None, live_erd=None, statistics_enabled=False):
        self.schema = schema
        dataset, definition = schema.dataset, schema.definition
        # The joins come from the semantic domain because the DDL declares no foreign key for them.
        joins = schema.layer.domains.get(ANSWER_DOMAIN, {}).get("joins", [])
        self.mapper_sql = None
        try:
            if definition and len(joins) == 2:
                self.mapper_sql = park_mapper_sql(ROOT.parent / definition["source"], joins)
        except (OSError, ValueError, ElementTree.ParseError):
            pass

        metadata = schema.metadata
        schema_source = ddl_path.name if ddl_path is not None else (
            dataset["source"] if dataset else "PostgreSQL")
        self.statistics_enabled = statistics_enabled and bool(self.mapper_sql) and schema.metadata_status == "verified"
        self.catalog = {
            "source": live_erd["source"] if live_erd is not None else {
                "kind": "ddl", "id": schema_source, "status": "ready" if schema.layer.catalog else "unavailable",
                "version": (schema.layer.catalog or {}).get("ddl_sha256"), "collectedAt": None},
            "missingTables": (schema.layer.catalog or {}).get("missing", []),
            "schema": {"table": dataset["table"], "source": schema_source,
                       "status": schema.metadata_status, "sha256": metadata["ddl_sha256"] if metadata else None,
                       "comment": metadata["comment"] if metadata else None,
                       "fields": [{"name": name, "meaning": meaning,
                                   **(metadata["columns"].get(name, {}) if metadata else {})}
                                  for name, meaning in dataset["fields"].items()],
                       "columnCount": len(metadata["columns"]) if metadata else None,
                       "uniqueKeys": metadata["unique_keys"] if metadata else [],
                       "limits": dataset["limits"]} if dataset else None,
            "semanticDomains": self.semantic_domains(schema),
            "mapper": {"source": definition["source"], "id": MAPPER_ID, "sql": self.mapper_sql}
            if self.mapper_sql else None,
            "joins": [],
            "erd": None,
        }
        self.questions = (self.semantic_questions(schema) if dataset else []) + self.domain_questions(schema)
        catalog = schema.layer.catalog
        erd = {"tables": list(schema.keys.values()), "relations": catalog["relations"]} if catalog else None
        if erd is not None and erd["tables"]:
            erd = dict(erd)
            tables = {table["name"] for table in erd["tables"]}
            erd["relations"] = [{**relation, "kind": "foreign"} for relation in erd["relations"]]
            # The statistics query joins tables that the DDL does not link with a foreign key.
            erd["relations"] += [{"name": None, "kind": "query", "from": join["left"], "fromColumns": [join["leftColumn"]],
                                  "to": join["right"], "toColumns": [join["rightColumn"]]}
                                 for join in joins if {join["left"], join["right"]} <= tables]
            # The diagram does not use comments, so they stay out of the response.
            domain_of = {dataset["table"]: name for name, domain in schema.layer.domains.items() for dataset in domain["datasets"]}
            erd["tables"] = [{"name": table["name"], "primaryKey": table["primaryKey"], "domain": domain_of.get(table["name"]),
                              "columns": [{key: column[key] for key in ("name", "type", "pk")} for column in table["columns"]]}
                             for table in erd["tables"]]
            erd["domains"] = [{"id": name, "title": schema.layer.titles[name],
                               "tableCount": sum(table["domain"] == name for table in erd["tables"])}
                              for name in schema.layer.domains]
            self.catalog["erd"] = {key: erd[key] for key in ("tables", "relations", "domains")}
        if schema.metadata_status == "verified" and self.mapper_sql and metadata:
            tables = schema.keys
            if all(join[side] in tables and any(column["name"] == join[side + "Column"]
                   for column in tables[join[side]]["columns"]) for join in joins for side in ("left", "right")):
                self.catalog["joins"] = [{key: join[key] for key in ("left", "leftColumn", "type", "right", "rightColumn")}
                                         for join in joins]

    @staticmethod
    def semantic_domains(schema):
        result = []
        for name, domain in schema.layer.domains.items():
            status = schema.layer.status[name]
            datasets = []
            for dataset in domain["datasets"]:
                table = schema.keys.get(dataset["table"], {})
                columns = {column["name"]: column for column in table.get("columns", [])}
                fields = [{"name": key, "meaning": label, "role": columns.get(key, {}).get("role"),
                           "comment": columns.get(key, {}).get("comment")}
                          for key, label in dataset["fields"].items() if not columns or key in columns]
                datasets.append({"table": dataset["table"], "title": dataset["title"], "fields": fields,
                                 "primaryKey": table.get("primaryKey", []), "uniqueKeys": table.get("uniqueKeys", [])})
            result.append({"id": name, "title": schema.layer.titles[name], "status": status, "datasets": datasets,
                           "metrics": domain.get("metrics", []) if status == "verified" else [],
                           "problems": schema.layer.problems[name]})
        return result

    @staticmethod
    def semantic_questions(schema):
        """Derive suggested questions from the semantic layer; each must route to the answer path it promises."""
        definition = schema.definition
        if schema.metadata_status in {"drift", "unavailable"}:
            return []
        wanted = [("definition", definition["id"]), ("metadata", schema.dataset["id"])]
        if definition["entity_key_candidate"]:
            wanted.insert(1, ("duplicates", definition["id"]))
        questions = []
        for kind, source in wanted:
            text = QUESTION_TEMPLATES[kind]
            if all(schema.topic(routing_text(text[lang])) == EXPECTED_TOPIC[kind] for lang in text):
                questions.append({"id": kind, "kind": kind, "source": source, "domain": ANSWER_DOMAIN, "text": text})
        return questions

    @staticmethod
    def domain_questions(schema):
        """Field and duplicate-row questions per other domain, worded with its aliases and verified against the router."""
        questions = []
        for domain in schema.others.values():
            if domain.status in {"drift", "unavailable"}:
                continue
            terms = {lang: next((alias for alias in domain.aliases if script.search(alias) and (lang != "en" or alias.isascii())), None)
                     for lang, script in SCRIPT.items()}
            if None in terms.values():
                continue
            for kind, templates in DOMAIN_QUESTIONS.items():
                text = {lang: templates[lang].format(term=terms[lang]) for lang in templates}
                if all(schema.match(routing_text(text[lang])) == SchemaMatch(domain.id, DOMAIN_TOPIC[kind]) for lang in text):
                    source = domain.id if kind == "metadata" else f"{domain.id}-definition"
                    questions.append({"id": f"{kind}-{domain.id}", "kind": kind, "source": source, "domain": domain.id, "text": text})
        return questions

    def suggested_questions(self, cities):
        if not self.statistics_enabled or not self.catalog["joins"]:
            return self.questions
        quantity = QUESTION_TEMPLATES["quantity"]
        metric = self.schema.definition["id"]
        asked = [{"id": f"quantity-{code}", "kind": "quantity", "source": metric, "domain": ANSWER_DOMAIN, "city": code,
                  "text": {lang: quantity[lang].format(city=CITY_TITLES[code][lang]) for lang in quantity}}
                 for code in CITY_TITLES if code in cities
                 and all(requested_city(routing_text(quantity[lang].format(city=CITY_TITLES[code][lang]))) == code
                         for lang in quantity)]
        return asked + self.questions

    @property
    def count_ready(self):
        """Without a verified park definition there is nothing to check; the app API counts the parks either way."""
        return self.schema.dataset is None or (self.statistics_enabled and bool(self.catalog["joins"]))

    def diagnostics(self, question, cities, *, tools, menu_paths, cards, runs, fresh, count_ready, model_choice):
        """What the management page shows next to the catalog. ``question`` is empty when there is nothing to preview."""
        asset = bool(tools and tools.enabled("asset"))
        retrieval = None
        if question and fresh:
            tool = recognized_tool(tools, question)
            retrieval = ({"route": "tool", "tool": tool} if tool else
                         self.retrieval_preview(question, cities, count_ready=asset and count_ready))
        # Without the app API the definition is not checked, so it must not look like a second cause.
        return {"capabilities": self.capabilities(cities, tools, menu_paths, cards, fresh=fresh, model_choice=model_choice,
                                                  count_ready=count_ready or not asset),
                "cards": cards, "runs": runs, "index": self.retrieval_index(), "retrieval": retrieval}

    def capabilities(self, cities, tools, menu_paths, cards, *, fresh, count_ready, model_choice):
        """Show configuration and access checks separately from recent tool outcomes."""
        def feature(app, api, **checks):
            allowed = cities if app == "asset" else cities.for_app(app)
            return {"checks": {api: bool(tools and tools.enabled(app)), **checks, "cityAccess": bool(allowed)},
                    "cities": [title for code, title in CITY_TITLES.items() if code in allowed],
                    "menu": bool(menu_paths.get(app))}

        return {"parkCount": feature("asset", "assetApi", schemaReady=fresh,
                                     parkTables=ANSWER_DOMAIN in self.schema.layer.domains, parkDefinition=count_ready),
                "facilityCounts": feature("asset", "assetApi"),
                "licenses": feature("bvd", "bvdApi"),
                "redZone": feature("bvd-statistics", "bvdApi", modelChoice=model_choice),
                "guide": {"checks": {"reviewedCards": bool(cards and cards["reviewed"])}}}

    def retrieval_preview(self, question, cities, *, count_ready):
        """Explain the schema route without calling a model, a database or an app."""
        normalized = routing_text(question)
        match = self.schema.match(normalized)
        route = route_normalized(normalized, match.topic if match else None)
        if route != "schema" or not match:
            return {"route": route}
        domain, topic = match
        status = self.schema.status(domain)
        result = {"route": route, "domain": domain, "topic": topic, "status": status}
        if topic == "quantity" and domain == ANSWER_DOMAIN:
            if not count_ready:
                return {**result, "reason": "countUnavailable"}
            city = requested_city(normalized)
            if not city:
                return {**result, "reason": "cityRequired"}
            if city not in cities:
                return {**result, "reason": "city_forbidden"}
            return {**result, "method": "api", "city": CITY_TITLES[city]}
        if status in {"drift", "unavailable"}:
            return {**result, "reason": status}
        if topic == "quantity":
            return {**result, "reason": "noMetric"}
        passages = self.schema.answer_passages(match, normalized)
        if not passages:
            return {**result, "reason": "noDefinition"}
        method, keys = self.schema.index.select(normalized, domain)
        if len(passages) == 1 and passages[0].id in (domain, domain + "-definition"):
            method, keys = "domain", []
        lang = language(question) or "en"
        return {**result, "method": method, "tables": [self.schema.datasets[key]["table"] for key in keys],
                "passages": [{"id": passage.id, "title": passage.title,
                              "text": safe_text(passage.text.get(lang) or passage.text["en"])}
                             for passage in passages]}

    def retrieval_index(self):
        index = self.schema.index
        return {"maxTables": MAX_TABLES, "maxColumnTables": MAX_COLUMN_TABLES, "minTermLength": MIN_TERM_LENGTH,
                "domains": {name: {"aliases": domain["aliases"], "datasets": {
                    dataset["table"]: {"id": dataset["id"], "names": index.names[dataset["id"]],
                                       "terms": [term for term, _ in index.columns[dataset["id"]]],
                                       "limits": dataset["limits"]}
                    for dataset in domain["datasets"]}}
                    for name, domain in self.schema.layer.domains.items()}}

    def inspect(self, question, cities):
        examples = [CITY_TITLES[city] for city in CITY_TITLES if city in cities and self.catalog["joins"]]
        if not question:
            return {**self.catalog, "cities": examples, "preview": None, "suggestedQuestions": self.suggested_questions(cities)}
        normalized = routing_text(question)
        city = requested_city(normalized)
        if self.schema.topic(normalized) != "quantity" or city is None:
            preview = {"status": "unsupported"}
        elif city not in cities:
            preview = {"status": "city_forbidden"}
        elif not self.catalog["joins"]:
            preview = {"status": "source_unavailable"}
        else:
            # Keep the production aggregate unchanged. SUM reproduces the assistant's read path.
            grouped = self.mapper_sql.replace("#{amanaCode}", "$1")
            sql = "WITH park_statistics AS (\n" + indent(grouped, "  ") + "\n)\nSELECT SUM(cnt) AS park_row_count\nFROM park_statistics;"
            preview = {"status": "ready", "dataset": self.schema.dataset["id"],
                       "metric": self.schema.definition["id"], "city": CITY_TITLES[city],
                       "parameters": [{"placeholder": "$1", "name": "amanaCode", "value": city}], "sql": sql}
        return {**self.catalog, "cities": examples, "preview": preview, "suggestedQuestions": self.suggested_questions(cities)}
