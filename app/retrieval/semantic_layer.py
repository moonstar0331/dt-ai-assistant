"""Load the hand-written semantic domains and check them against the DDL catalog (E-32.2).

Each file in knowledge/semantics/domains/ describes one domain from knowledge/schema/scope.json: aliases, dataset field
labels, the joins the DDL does not declare, and metric definitions. The DDL stays the source of truth for tables,
columns and keys, so a definition that no longer matches it is marked `drift` instead of being served.
"""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from app.retrieval.card_format import CARD_ID, unique_object
from app.infrastructure.schema_catalog import ROOT
from app.infrastructure.schema_policy import blocked_column
from app.infrastructure.schema_scope import SCOPE_PATH, ScopeError, build_catalog, catalog_from_erd, load_scope

DOMAINS = ROOT / "knowledge/semantics/domains"


LABEL_BY = {"comment", "comment-of-same-name", "name-rule", "manual"}


def localized(value):
    """Korean and English text are required; Arabic is optional. `by` records where a field label came from."""
    return (isinstance(value, dict) and {"ko", "en"} <= value.keys() <= {"ko", "en", "ar", "by"}
            and all(isinstance(value[lang], str) and value[lang].strip() for lang in value.keys() - {"by"})
            and value.get("by", "manual") in LABEL_BY)


def trilingual(value):
    return localized(value) and "ar" in value


def check_domain(domain, scope_domain, scope_tables):
    """Structural checks that need no DDL. Returns the first problem found.

    Datasets must use the domain's own tables; joins may reach any table in the approved scope (parks join districts).
    """
    if domain.get("version") != 1 or domain.get("domain") != scope_domain["id"]:
        return "버전 또는 도메인 이름이 범위 정의와 맞지 않습니다."
    aliases = domain.get("aliases")
    if not isinstance(aliases, list) or not aliases or not all(isinstance(alias, str) and alias.strip() for alias in aliases):
        return "검색 별칭이 필요합니다."
    tables = set(scope_domain["tables"])
    fields_of = {}
    for dataset in domain.get("datasets", []):
        fields = dataset.get("fields")
        if (not CARD_ID.fullmatch(str(dataset.get("id"))) or dataset.get("table") not in tables or not localized(dataset.get("title"))
                or not isinstance(fields, dict) or not fields or not all(localized(label) for label in fields.values())
                or not localized(dataset.get("limits"))):
            return f"데이터셋 {dataset.get('id')!r} 정의가 올바르지 않거나 범위 밖 테이블을 가리킵니다."
        if not (trilingual(dataset["title"]) and trilingual(dataset["limits"]) and all(map(trilingual, fields.values()))):
            return f"데이터셋 {dataset['id']!r}의 제목·한계·항목에 한국어, 영어, 아랍어가 모두 필요합니다."
        fields_of[dataset["id"]] = fields
    if not fields_of:
        return "데이터셋이 하나 이상 필요합니다."
    for join in domain.get("joins", []):
        if (not {"id", "left", "leftColumn", "type", "right", "rightColumn", "source", "sql"} <= join.keys()
                or not {join["left"], join["right"]} <= scope_tables):
            return f"조인 {join.get('id')!r} 정의가 올바르지 않거나 범위 밖 테이블을 가리킵니다."
    for metric in domain.get("metrics", []):
        fields = fields_of.get(metric.get("dataset"))
        if (not CARD_ID.fullmatch(str(metric.get("id"))) or fields is None or not localized(metric.get("title"))
                or not localized(metric.get("definition")) or metric.get("query_status") != "definition-only"
                or not metric.get("entity_key_candidate")
                or not set(metric["entity_key_candidate"]) <= fields.keys() or not set(metric.get("dimensions", [])) <= fields.keys()):
            return f"지표 {metric.get('id')!r} 정의가 데이터셋 항목과 맞지 않습니다."
    return None


def visible_definitions(domains, scope):
    """Keep excluded fields out of labels, definitions and mapper previews as well."""
    for domain in domains.values():
        fields = {}
        for dataset in domain["datasets"]:
            table = dataset["table"]
            dataset["fields"] = {key: value for key, value in dataset["fields"].items()
                                 if not blocked_column(scope, table, key)}
            fields[dataset["id"]] = dataset["fields"]
        joins = domain.get("joins", [])
        domain["joins"] = [join for join in joins if all(
            not blocked_column(scope, join[side], join[side + "Column"]) for side in ("left", "right"))]
        domain["metrics"] = [metric for metric in domain.get("metrics", [])
                             if len(joins) == len(domain["joins"])
                             and set(metric["entity_key_candidate"] + metric["dimensions"]) <= fields[metric["dataset"]].keys()]
    return domains


def check_against_ddl(domain, tables):
    """Compare a domain with the DDL tables. Returns the list of mismatches."""
    problems = []
    for dataset in domain["datasets"]:
        table = tables.get(dataset["table"])
        if table is None:
            problems.append(f"{dataset['table']} 테이블이 DDL에 없습니다.")
            continue
        columns = {column["name"] for column in table["columns"]}
        for field in dataset["fields"]:
            if field not in columns:
                problems.append(f"{dataset['table']}에 {field} 컬럼이 없습니다.")
    for join in domain.get("joins", []):
        for side in ("left", "right"):
            table = tables.get(join[side])
            if table is None:
                problems.append(f"조인 {join['id']}의 {join[side]} 테이블이 DDL에 없습니다.")
            elif join[side + "Column"] not in {column["name"] for column in table["columns"]}:
                problems.append(f"조인 {join['id']}의 {join[side]}에 {join[side + 'Column']} 컬럼이 없습니다.")
    datasets = {dataset["id"]: dataset for dataset in domain["datasets"]}
    for metric in domain.get("metrics", []):
        table = tables.get(datasets[metric["dataset"]]["table"])
        if table is None:
            continue
        expected = set(metric["entity_key_candidate"])
        if not any(set(key) == expected for key in (table["primaryKey"], *table["uniqueKeys"])):
            problems.append(f"{table['name']}에 {sorted(expected)} 조합의 기본 키 또는 유니크 제약이 없습니다.")
    return problems


class SemanticLayer:
    def __init__(self, domains, status, problems, catalog, titles=None):
        self.titles = titles or {}
        self.domains = domains
        self.status = status
        self.problems = problems
        self.catalog = catalog

    @classmethod
    def load(cls, folder=DOMAINS, *, scope_path=SCOPE_PATH, ddl_path=None, live_erd=None, live_scope=None):
        scope = load_scope(scope_path)
        scope_domains = {domain["id"]: domain for domain in scope["domains"]}
        scope_tables = {table for scope_domain in scope["domains"] for table in scope_domain["tables"]}
        titles = {scope_domain["id"]: scope_domain["title"] for scope_domain in scope["domains"]}
        domains = {}
        for path in sorted(folder.glob("*.json")):
            domain = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
            scope_domain = scope_domains.get(domain.get("domain"))
            if scope_domain is None:
                raise ScopeError(f"{path.name}: 범위(scope.json)에 없는 도메인입니다.")
            if domain["domain"] in domains:
                raise ScopeError(f"{path.name}: 도메인 {domain['domain']}이(가) 중복됩니다.")
            if problem := check_domain(domain, scope_domain, scope_tables):
                raise ScopeError(f"{path.name}: {problem}")
            domains[domain["domain"]] = domain
        ids = [item["id"] for domain in domains.values() for item in (*domain["datasets"], *domain.get("metrics", []))]
        if len(ids) != len(set(ids)):
            raise ScopeError("데이터셋·지표 식별자가 도메인 사이에서 중복됩니다.")

        domains = visible_definitions(domains, live_scope or scope)
        if live_erd is not None:
            return cls.from_live(domains, live_scope or scope, live_erd)

        source = ddl_path if ddl_path is not None else ROOT.parent / scope["source"]
        status, problems, catalog = {}, {}, None
        if ddl_path is None and not source.is_file():
            # No DDL next to this checkout: serve the curated descriptions without verification.
            return cls(domains, dict.fromkeys(domains, "curated"), {name: [] for name in domains}, None, titles)
        try:
            catalog = build_catalog(scope, source, strict=False)
        except (OSError, ValueError):
            return cls(domains, dict.fromkeys(domains, "unavailable"), {name: [] for name in domains}, None, titles)
        tables = {table["name"]: table for domain in catalog["domains"] for table in domain["tables"]}
        for name, domain in domains.items():
            problems[name] = check_against_ddl(domain, tables)
            status[name] = "drift" if problems[name] else "verified"
            for dataset in domain["datasets"]:
                if table := tables.get(dataset["table"]):
                    dataset["comments"] = {field["name"]: field["comment"] for field in table["columns"]
                                           if field.get("comment")}
        return cls(domains, status, problems, catalog, titles)

    @classmethod
    def from_live(cls, templates, scope, erd):
        catalog = catalog_from_erd(scope, erd)
        tables = {table["name"]: table for domain in catalog["domains"] for table in domain["tables"]}
        source = catalog["source"]["id"]
        domains, problems, titles = {}, {}, {}
        for current in catalog["domains"]:
            name, title = current["id"], current["title"]
            template = templates.get(name, {})
            known = {item["table"]: item for item in template.get("datasets", [])}
            datasets = []
            for table in current["tables"]:
                qualified = table["name"]
                item = known.get(qualified)
                if item:
                    item = deepcopy(item)
                else:
                    label = " ".join((table["comment"] or qualified.rsplit(".", 1)[-1].replace("_", " ")).split())[:180]
                    label = label or qualified
                    key = sha256(qualified.encode()).hexdigest()[:16]
                    item = {"id": f"table-{key}", "table": qualified,
                            "title": dict.fromkeys(title, label), "fields": {},
                            "limits": dict.fromkeys(title, "")}
                item["source"] = source
                item["comments"] = {column["name"]: " ".join(column["comment"].split())[:180]
                                    for column in table["columns"] if column.get("comment")}
                fields = item["fields"]
                item["fields"] = {
                    column["name"]: fields.get(column["name"]) or dict.fromkeys(
                        title, item["comments"].get(column["name"]) or column["name"].replace("_", " "))
                    for column in table["columns"]
                }
                datasets.append(item)
            if not datasets:
                continue
            joins = [join for join in template.get("joins", [])
                     if {join["left"], join["right"]} <= tables.keys()
                     and not check_against_ddl({"datasets": [], "joins": [join]}, tables)]
            metrics = []
            invalid = []
            dataset_by_id = {item["id"]: item for item in datasets}
            for metric in template.get("metrics", []):
                if metric["dataset"] not in dataset_by_id:
                    continue
                fields = dataset_by_id[metric["dataset"]]["fields"]
                refs = set(metric["dimensions"]) | set(metric["entity_key_candidate"])
                candidate = {"datasets": datasets, "metrics": [metric]}
                joins_match = metric["id"] != "park-count-definition" or len(joins) == len(template.get("joins", []))
                if joins_match and refs <= fields.keys() and not check_against_ddl(candidate, tables):
                    metrics.append(metric)
                else:
                    invalid.append(metric["id"])
            domains[name] = {"datasets": datasets, "joins": joins, "metrics": metrics,
                             "aliases": list(dict.fromkeys([*title.values(), *template.get("aliases", [])]))}
            problems[name] = invalid
            titles[name] = title
        return cls(domains, dict.fromkeys(domains, "verified"), problems, catalog, titles)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ddl", type=Path, default=None)
    args = parser.parse_args()
    try:
        layer = SemanticLayer.load(ddl_path=args.ddl)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    for name, domain in layer.domains.items():
        print(f"{name:<16} {layer.status[name]:<10} 데이터셋 {len(domain['datasets'])} · 조인 {len(domain.get('joins', []))}"
              f" · 지표 {len(domain.get('metrics', []))}")
        for problem in layer.problems[name]:
            print(f"  - {problem}")


if __name__ == "__main__":
    main()
