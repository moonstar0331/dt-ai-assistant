"""Build the DDL-derived catalog for the tables the assistant may describe (E-32.1).

The approved allowlist lives in knowledge/schema/scope.json. Everything not listed there stays out of every answer.
"""

import argparse
import json
from pathlib import Path
import re

from app.retrieval.card_format import unique_object
from app.infrastructure.schema_policy import scoped_erd
from app.infrastructure.schema_catalog import PLATFORM_DDL, ROOT, read_erd

SCOPE_PATH = ROOT / "knowledge/schema/scope.json"
LANGUAGES = ("ko", "en", "ar")
# Platform tables that hold personal data or secrets must never be allowlisted, even by mistake.
FORBIDDEN = re.compile(
    r"^[^.]+\.ksa_(member|external_token_info|menu\w*|\w*_log|\w*_usage\w*|deploy\w*|partner\w*|dt_\w+|gateway\w*)$",
    re.IGNORECASE)
MEASURE_TYPES = re.compile(r"^(smallint|integer|bigint|numeric|decimal|real|double precision)\b")
IDENTIFIER_NAME = re.compile(r"(^|_)(id|code|fid|gid|objectid)$|^(id|fid|gid|objectid)$|_id$|_code$", re.IGNORECASE)


class ScopeError(ValueError):
    pass


def load_scope(path=SCOPE_PATH):
    scope = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    domains = scope.get("domains")
    if scope.get("version") != 1 or not isinstance(domains, list) or not domains:
        raise ScopeError("scope.json 형식이 올바르지 않습니다.")
    seen_domains, seen_tables = set(), {}
    for domain in domains:
        title = domain.get("title")
        if (not isinstance(domain.get("id"), str) or not re.fullmatch(r"[a-z0-9-]+", domain["id"])
                or domain["id"] in seen_domains or not isinstance(title, dict)
                or title.keys() != set(LANGUAGES) or not all(isinstance(text, str) and text.strip() for text in title.values())
                or not isinstance(domain.get("tables"), list) or not domain["tables"]):
            raise ScopeError(f"도메인 {domain.get('id')!r} 정의가 올바르지 않습니다.")
        seen_domains.add(domain["id"])
        for table in domain["tables"]:
            if not isinstance(table, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z0-9_]+", table):
                raise ScopeError(f"테이블 이름 형식이 올바르지 않습니다: {table!r}")
            if FORBIDDEN.fullmatch(table) or table.lower().startswith(("pg_", "information_schema.")):
                raise ScopeError(f"플랫폼 운영 테이블은 범위에 넣을 수 없습니다: {table}")
            if table in seen_tables:
                raise ScopeError(f"{table} 이(가) {seen_tables[table]}와 {domain['id']}에 중복됩니다.")
            seen_tables[table] = domain["id"]
    excluded = scope.get("excludedColumns", {})
    if (not isinstance(excluded, dict) or any(
            table not in seen_tables or not isinstance(columns, list)
            or not all(isinstance(name, str) and name.strip() for name in columns)
            for table, columns in excluded.items())):
        raise ScopeError("excludedColumns에는 허용 테이블과 제외할 컬럼 이름 목록이 필요합니다.")
    return scope


def column_role(column, primary_key, foreign_columns):
    """Classify a column from its type and name. These are candidates for the semantic layer, not decisions."""
    kind = column["type"].lower()
    if column.get("spatial"):
        return "spatial"
    if column["name"] in primary_key or column["name"] in foreign_columns or IDENTIFIER_NAME.search(column["name"]):
        return "identifier"
    if kind.startswith(("timestamp", "date", "time")):
        return "time"
    if MEASURE_TYPES.match(kind):
        return "measure"
    return "dimension"


def build_catalog(scope, ddl_path=PLATFORM_DDL, *, strict=True):
    """Return the allowlisted tables with DDL facts.

    A table in the allowlist that the DDL no longer has raises in strict mode. Otherwise it is skipped and listed
    under `missing`, so one dropped table only affects the domain that depends on it.
    """
    return catalog_from_erd(scope, read_erd(ddl_path), strict=strict)


def catalog_from_erd(scope, erd, *, strict=False):
    raw = erd
    erd = scoped_erd(scope, raw)
    tables = {table["name"]: table for table in erd["tables"]}
    missing = sorted(name for domain in scope["domains"] for name in domain["tables"] if name not in tables)
    if missing and strict:
        raise ScopeError("스키마에 없는 테이블이 범위에 있습니다: " + ", ".join(missing))
    allowed = {name: domain["id"] for domain in scope["domains"] for name in domain["tables"] if name in tables}
    relations = erd["relations"]
    # An in-scope table must not expose a link to an out-of-scope table, so those foreign keys are only counted.
    hidden = sum(1 for relation in raw["relations"] if (relation["from"] in allowed) != (relation["to"] in allowed))
    foreign = {}
    for relation in relations:
        foreign.setdefault(relation["from"], set()).update(relation["fromColumns"])
    domains = []
    for domain in scope["domains"]:
        entries = []
        for name in (name for name in domain["tables"] if name in tables):
            table = tables[name]
            columns = [{**column, "role": column_role(column, table["primaryKey"], foreign.get(name, set()))}
                       for column in table["columns"]]
            entries.append({"name": name, "kind": table["kind"], "comment": table.get("comment"), "primaryKey": table["primaryKey"],
                            "uniqueKeys": table["uniqueKeys"], "columns": columns})
        domains.append({"id": domain["id"], "title": domain["title"], "tables": entries})
    return {"source": raw.get("source", scope.get("source")), "ddl_sha256": raw.get("ddl_sha256"),
            "schemas": erd["schemas"], "domains": domains,
            "relations": relations, "hiddenRelations": hidden, "missing": missing}


def summary(catalog):
    lines = []
    for domain in catalog["domains"]:
        tables = domain["tables"]
        roles = {}
        for table in tables:
            for column in table["columns"]:
                roles[column["role"]] = roles.get(column["role"], 0) + 1
        commented = sum(1 for table in tables if table["comment"])
        columns = sum(len(table["columns"]) for table in tables)
        with_comment = sum(1 for table in tables for column in table["columns"] if column.get("comment"))
        lines.append(f"{domain['id']:<17} 테이블 {len(tables):>2} (코멘트 {commented}) · 컬럼 {columns:>4} (코멘트 {with_comment})"
                     f" · {', '.join(f'{role} {count}' for role, count in sorted(roles.items()))}")
    total = sum(len(domain["tables"]) for domain in catalog["domains"])
    lines.append(f"합계: 테이블 {total}개 · 범위 안 FK 관계 {len(catalog['relations'])}개 · 범위 밖과 이어진 FK {catalog['hiddenRelations']}개(숨김)")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", type=Path, default=SCOPE_PATH)
    parser.add_argument("--ddl", type=Path, default=PLATFORM_DDL)
    parser.add_argument("--json", action="store_true", help="print the full catalog instead of the summary")
    args = parser.parse_args()
    try:
        catalog = build_catalog(load_scope(args.scope), args.ddl)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(catalog, ensure_ascii=False, indent=2) if args.json else summary(catalog))


if __name__ == "__main__":
    main()
