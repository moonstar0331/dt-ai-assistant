"""Read the approved PostgreSQL schema using a metadata-only transaction."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import re

from app.infrastructure.schema_policy import scoped_erd

KINDS = {"r": "table", "p": "partitioned_table", "v": "view", "m": "materialized_view", "f": "foreign_table"}

APPROVED = """
WITH approved AS (
    SELECT c.oid, c.relkind, n.nspname || '.' || c.relname AS name
    FROM pg_catalog.json_to_recordset(%s::json) AS wanted(schema_name text, table_name text)
    JOIN pg_catalog.pg_namespace n ON n.nspname = wanted.schema_name
    JOIN pg_catalog.pg_class c ON c.relnamespace = n.oid AND c.relname = wanted.table_name
    WHERE c.relkind IN ('r', 'p', 'v', 'm', 'f')
      AND pg_catalog.has_schema_privilege(n.oid, 'USAGE')
      AND pg_catalog.has_table_privilege(c.oid, 'SELECT')
)
"""

COLUMNS = APPROVED + """
SELECT t.name, t.relkind, pg_catalog.obj_description(t.oid, 'pg_class'), a.attname,
       pg_catalog.format_type(a.atttypid, a.atttypmod), pg_catalog.col_description(t.oid, a.attnum),
       NOT (a.attnotnull OR typ.typnotnull)
FROM approved t
JOIN pg_catalog.pg_attribute a ON a.attrelid = t.oid AND a.attnum > 0 AND NOT a.attisdropped
JOIN pg_catalog.pg_type typ ON typ.oid = a.atttypid
WHERE pg_catalog.has_column_privilege(t.oid, a.attnum, 'SELECT')
ORDER BY t.name, a.attnum
"""

KEYS = APPROVED + """
SELECT t.name, k.conname, k.contype,
       ARRAY(SELECT a.attname FROM pg_catalog.unnest(k.conkey) WITH ORDINALITY AS col(num, pos)
             JOIN pg_catalog.pg_attribute a ON a.attrelid = k.conrelid AND a.attnum = col.num ORDER BY col.pos),
       target.name,
       ARRAY(SELECT a.attname FROM pg_catalog.unnest(k.confkey) WITH ORDINALITY AS col(num, pos)
             JOIN pg_catalog.pg_attribute a ON a.attrelid = k.confrelid AND a.attnum = col.num ORDER BY col.pos)
FROM approved t
JOIN pg_catalog.pg_constraint k ON k.conrelid = t.oid
LEFT JOIN approved target ON target.oid = k.confrelid
WHERE k.convalidated AND (k.contype IN ('p', 'u') OR (k.contype = 'f' AND target.oid IS NOT NULL))
ORDER BY t.name, k.conname
"""


class PostgresUnavailable(RuntimeError):
    pass


def collect_postgres(cursor, scope):
    names = sorted(table for domain in scope["domains"] for table in domain["tables"])
    approved = json.dumps([dict(zip(("schema_name", "table_name"), name.split(".", 1))) for name in names])
    cursor.execute(COLUMNS, (approved,))
    tables = {}
    for name, kind, comment, column, data_type, description, nullable in cursor.fetchall():
        table = tables.setdefault(name, {"name": name, "kind": KINDS[kind], "columns": [],
                                         "primaryKey": [], "uniqueKeys": []})
        if comment is not None:
            table["comment"] = comment
        field = {"name": column, "type": data_type, "nullable": nullable}
        if description is not None:
            field["comment"] = description
        table["columns"].append(field)
    cursor.execute(KEYS, (approved,))
    relations = []
    for table, name, kind, source_columns, target, target_columns in cursor.fetchall():
        if kind == "p":
            tables[table]["primaryKey"] = source_columns
        elif kind == "u":
            tables[table]["uniqueKeys"].append(source_columns)
        elif target in tables:
            relations.append({"name": name, "from": table, "fromColumns": source_columns,
                              "to": target, "toColumns": target_columns})
    return scoped_erd(scope, {"tables": list(tables.values()), "relations": relations})


class PostgresSchema:
    def __init__(self, source_id, dsn):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", source_id) or not dsn:
            raise ValueError("Set a source id and MAP_ASSISTANT_POSTGRES_DSN")
        try:
            import psycopg
        except ImportError:
            raise ValueError("Install tools/requirements-postgres.txt for PostgreSQL mode") from None
        self.source_id = source_id
        self.dsn = dsn
        self.driver = psycopg

    def read(self, scope):
        try:
            with self.driver.connect(self.dsn, connect_timeout=4, autocommit=True) as connection:
                with connection.transaction(), connection.cursor() as cursor:
                    cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                    cursor.execute("SET LOCAL statement_timeout = '4s'")
                    cursor.execute("SET LOCAL search_path = pg_catalog")
                    erd = collect_postgres(cursor, scope)
        except (self.driver.Error, ValueError):
            # Driver diagnostics may contain connection parameters. Only publish a fixed reason.
            raise PostgresUnavailable("postgres_unavailable") from None
        digest = sha256(json.dumps(erd, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        erd["source"] = {"kind": "postgres", "id": self.source_id, "version": digest,
                         "collectedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "status": "ready"}
        return erd
