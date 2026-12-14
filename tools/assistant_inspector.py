"""Inspect the schema and compile a read-only SQL preview from the park statistic definition."""

from textwrap import dedent, indent
from xml.etree import ElementTree

from knowledge_answer import routing_text
from park_statistics import CITY_TITLES, requested_city
from schema_catalog import ROOT, read_erd, read_table

MAPPER_ID = "getStatisticsParkByClassification"
JOINS = (
    {"left": "ncdt.asset_park", "leftColumn": "DISTRICTBALADI", "type": "INNER JOIN",
     "right": "ncdt.bbistrictS", "rightColumn": "DISTRICTCO",
     "sql": 'INNER JOIN "bbistrictS" AS d ON f."DISTRICTBALADI" = d."DISTRICTCO"'},
    {"left": "ncdt.bbistrictS", "leftColumn": "ORIGINALLA", "type": "LEFT JOIN",
     "right": "ncdt.bbMunicipalityS", "rightColumn": "ORIGINALLA",
     "sql": 'LEFT JOIN "bbMunicipalityS" AS m ON d."ORIGINALLA" = m."ORIGINALLA"'},
)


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
EXPECTED_TOPIC = {"quantity": "quantity", "definition": "definition", "duplicates": "definition", "metadata": "metadata"}


def park_mapper_sql(path):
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
            or any(join["sql"] not in flat_sql for join in JOINS)):
        raise ValueError("Park statistics SQL no longer matches the preview")
    return sql


class AssistantInspector:
    def __init__(self, schema, *, ddl_path=None):
        self.schema = schema
        dataset, definition = schema.dataset, schema.definition
        self.mapper_sql = None
        try:
            self.mapper_sql = park_mapper_sql(ROOT.parent / definition["source"])
        except (OSError, ValueError, ElementTree.ParseError):
            pass

        metadata = schema.metadata
        schema_source = ddl_path.name if ddl_path is not None else dataset["source"]
        self.catalog = {
            "schema": {"table": dataset["table"], "source": schema_source,
                       "status": schema.metadata_status, "sha256": metadata["ddl_sha256"] if metadata else None,
                       "comment": metadata["comment"] if metadata else None,
                       "fields": [{"name": name, "meaning": meaning,
                                   **(metadata["columns"].get(name, {}) if metadata else {})}
                                  for name, meaning in dataset["fields"].items()],
                       "columnCount": len(metadata["columns"]) if metadata else None,
                       "uniqueKeys": metadata["unique_keys"] if metadata else [],
                       "limits": dataset["limits"]},
            "semantic": {key: definition[key] for key in ("id", "dimensions", "definition", "entity_key_candidate")},
            "mapper": {"source": definition["source"], "id": MAPPER_ID, "sql": self.mapper_sql},
            "joins": [],
            "erd": None,
        }
        self.questions = self.semantic_questions(schema)
        source = ddl_path if ddl_path is not None else ROOT.parent / dataset["source"]
        try:
            erd = read_erd(source)
        except (OSError, ValueError):
            erd = None
        if erd is not None:
            tables = {table["name"] for table in erd["tables"]}
            erd["relations"] = [{**relation, "kind": "foreign"} for relation in erd["relations"]]
            # The statistics query joins tables that the DDL does not link with a foreign key.
            erd["relations"] += [{"name": None, "kind": "query", "from": join["left"], "fromColumns": [join["leftColumn"]],
                                  "to": join["right"], "toColumns": [join["rightColumn"]]}
                                 for join in JOINS if {join["left"], join["right"]} <= tables]
            # The diagram does not use comments, so they stay out of the response.
            erd["tables"] = [{"name": table["name"], "primaryKey": table["primaryKey"],
                              "columns": [{key: column[key] for key in ("name", "type", "pk")} for column in table["columns"]]}
                             for table in erd["tables"]]
            self.catalog["erd"] = {key: value for key, value in erd.items() if key != "ddl_sha256"}
        if schema.metadata_status == "verified" and self.mapper_sql:
            source = ddl_path if ddl_path is not None else ROOT.parent / dataset["source"]
            tables = {metadata["table"]: metadata}
            try:
                for join in JOINS:
                    tables[join["right"]] = read_table(source, join["right"])
                    if (tables[join["right"]]["ddl_sha256"] != metadata["ddl_sha256"]
                            or join["leftColumn"] not in tables[join["left"]]["columns"]
                            or join["rightColumn"] not in tables[join["right"]]["columns"]):
                        raise ValueError("Park statistics join columns do not match the DDL")
            except (OSError, ValueError):
                return
            self.catalog["joins"] = [{key: value for key, value in join.items() if key != "sql"} for join in JOINS]

    @staticmethod
    def semantic_questions(schema):
        """Derive suggested questions from the semantic layer; each must route to the answer path it promises."""
        definition = schema.definition
        wanted = [("definition", definition["id"]), ("metadata", schema.dataset["id"])]
        if definition["entity_key_candidate"]:
            wanted.insert(1, ("duplicates", definition["id"]))
        questions = []
        for kind, source in wanted:
            text = QUESTION_TEMPLATES[kind]
            if all(schema.topic(routing_text(text[lang])) == EXPECTED_TOPIC[kind] for lang in text):
                questions.append({"id": kind, "kind": kind, "source": source, "text": text})
        return questions

    def suggested_questions(self, cities):
        quantity = QUESTION_TEMPLATES["quantity"]
        metric = self.schema.definition["id"]
        asked = [{"id": f"quantity-{code}", "kind": "quantity", "source": metric, "city": code,
                  "text": {lang: quantity[lang].format(city=CITY_TITLES[code][lang]) for lang in quantity}}
                 for code in CITY_TITLES if code in cities
                 and all(requested_city(routing_text(quantity[lang].format(city=CITY_TITLES[code][lang]))) == code
                         for lang in quantity)]
        return asked + self.questions

    def inspect(self, question, cities):
        examples = [CITY_TITLES[city] for city in CITY_TITLES if city in cities]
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
