"""Collect one table's physical metadata from a PostgreSQL schema snapshot."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PLATFORM_DDL = ROOT.parent / "KSA-MSA/ksa-platform-db/schema/dev/platform.sql"
SQL_TOKEN = re.compile(
    r"(?P<skip>\s+|--[^\r\n]*|/\*[\s\S]*?\*/|^[ \t]*\\[^\r\n]*)"
    r"|(?P<dollar>(?P<tag>\$(?:[A-Za-z_][A-Za-z0-9_]*)?\$)[\s\S]*?(?P=tag))"
    r"|(?P<escaped>[Ee]'(?:''|\\[\s\S]|[^'\\])*')|(?P<string>'(?:''|[^'])*')"
    r'|(?P<identifier>"(?:""|[^"])*"|[A-Za-z_][A-Za-z0-9_$]*)|(?P<other>.)',
    re.MULTILINE,
)
TABLE_CONSTRAINT = {"CONSTRAINT", "PRIMARY", "UNIQUE", "FOREIGN", "CHECK", "EXCLUDE"}


def statements(sql):
    statement = []
    for token in SQL_TOKEN.finditer(sql):
        if token.lastgroup == "skip":
            continue
        if token.group() == ";":
            if statement:
                yield statement
                statement = []
        else:
            statement.append(token)
    if statement:
        yield statement


def identifier(token):
    if token.lastgroup != "identifier":
        return None
    value = token.group()
    return value[1:-1].replace('""', '"') if value.startswith('"') else value.lower()


def item_list(tokens, offset):
    level, start = 1, offset + 1
    for index in range(start, len(tokens)):
        token = tokens[index].group()
        if token == "(":
            level += 1
        elif token == ")":
            level -= 1
            if level == 0:
                if start < index:
                    yield tokens[start:index]
                return
        elif token == "," and level == 1:
            yield tokens[start:index]
            start = index + 1
    raise ValueError("DDL 목록의 닫는 괄호를 찾을 수 없습니다.")


def key_columns(item):
    words = [token.group().upper() for token in item]
    offset = 2 if words[:1] == ["CONSTRAINT"] else 0
    if words[offset:offset + 2] == ["PRIMARY", "KEY"]:
        offset += 2
    elif words[offset:offset + 1] == ["UNIQUE"]:
        offset += 1
        if words[offset:offset + 2] == ["NULLS", "DISTINCT"]:
            offset += 2
        elif words[offset:offset + 3] == ["NULLS", "NOT", "DISTINCT"]:
            offset += 3
    else:
        return None
    if words[offset:offset + 1] != ["("]:
        return None
    columns = [identifier(part[0]) if len(part) == 1 else None for part in item_list(item, offset)]
    return columns if columns and all(columns) else None


def comment_value(token):
    if token.group().upper() == "NULL":
        return None
    if token.lastgroup == "string":
        return token.group()[1:-1].replace("''", "'")
    if token.lastgroup == "dollar":
        length = len(token["tag"])
        return token.group()[length:-length]
    raise ValueError("테이블 또는 컬럼 코멘트 형식을 읽을 수 없습니다.")


def collect_table(sql, qualified_name):
    schema, separator, name = qualified_name.partition(".")
    if not separator or not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part) for part in (schema, name)):
        raise ValueError("수집 대상은 DDL에서 쓰는 대소문자를 따르는 schema.table 형식이어야 합니다.")

    def matches(tokens, offset):
        return (len(tokens) >= offset + 3 and identifier(tokens[offset]) == schema
                and tokens[offset + 1].group() == "." and identifier(tokens[offset + 2]) == name)

    def add_constraint(item):
        constraints.append(sql[item[0].start():item[-1].end()].strip())
        if columns_in_key := key_columns(item):
            unique_keys.append(columns_in_key)

    columns, column_comments, constraints, unique_keys = {}, {}, [], []
    table_comment = None
    for tokens in statements(sql):
        words = [token.group().upper() for token in tokens[:10]]
        if words[:2] == ["CREATE", "TABLE"]:
            offset = 5 if words[2:5] == ["IF", "NOT", "EXISTS"] else 2
            if matches(tokens, offset) and words[offset + 3:offset + 4] == ["("]:
                if columns:
                    raise ValueError(f"{qualified_name} 정의가 중복됩니다.")
                for item in item_list(tokens, offset + 3):
                    if item[0].group().upper() in TABLE_CONSTRAINT:
                        add_constraint(item)
                    elif column := identifier(item[0]):
                        columns[column] = {"ddl": sql[item[0].end():item[-1].end()].strip(), "comment": None}
        elif words[:2] == ["ALTER", "TABLE"]:
            offset = 3 if words[2:3] == ["ONLY"] else 2
            if matches(tokens, offset) and words[offset + 3:offset + 5] == ["ADD", "CONSTRAINT"]:
                add_constraint(tokens[offset + 4:])
        elif words[:3] == ["COMMENT", "ON", "TABLE"] and matches(tokens, 3) and words[6:7] == ["IS"]:
            table_comment = comment_value(tokens[7])
        elif words[:3] == ["COMMENT", "ON", "COLUMN"] and matches(tokens, 3) and words[6:7] == ["."]:
            if (column := identifier(tokens[7])) and words[8:9] == ["IS"]:
                column_comments[column] = comment_value(tokens[9])

    if not columns:
        raise ValueError(f"DDL에서 {qualified_name} 테이블을 찾을 수 없습니다.")
    for column, details in columns.items():
        details["comment"] = column_comments.get(column)
    return {"table": qualified_name, "comment": table_comment, "columns": columns,
            "constraints": constraints, "unique_keys": unique_keys}


def read_table(path, qualified_name):
    raw = path.read_bytes()
    return {**collect_table(raw.decode("utf-8-sig"), qualified_name), "ddl_sha256": sha256(raw).hexdigest()}


TYPE_END = {"NOT", "NULL", "DEFAULT", "PRIMARY", "UNIQUE", "REFERENCES", "CHECK", "CONSTRAINT", "GENERATED", "COLLATE"}


def qualified_name(tokens, offset, default_schema):
    """Read `[schema.]table` at offset and return (name, next offset)."""
    first = identifier(tokens[offset])
    if len(tokens) > offset + 2 and tokens[offset + 1].group() == "." and identifier(tokens[offset + 2]):
        return f"{first}.{identifier(tokens[offset + 2])}", offset + 3
    return f"{default_schema}.{first}", offset + 1


def column_list(tokens, offset):
    columns = [identifier(part[0]) if len(part) == 1 else None for part in item_list(tokens, offset)]
    return columns if columns and all(columns) else None


def collect_erd(sql):
    """Collect every table with its columns, primary keys and foreign keys from a schema snapshot."""
    tables, relations, column_comments = {}, [], {}

    def constraint(table, item):
        words = [token.group().upper() for token in item]
        name = identifier(item[1]) if words[:1] == ["CONSTRAINT"] else None
        offset = 2 if name else 0
        if words[offset:offset + 2] == ["PRIMARY", "KEY"] and words[offset + 2:offset + 3] == ["("]:
            tables[table]["primaryKey"] = column_list(item, offset + 2) or []
        elif words[offset:offset + 1] == ["UNIQUE"] and (unique := key_columns(item)):
            tables[table]["uniqueKeys"].append(unique)
        elif words[offset:offset + 2] == ["FOREIGN", "KEY"] and words[offset + 2:offset + 3] == ["("]:
            local = column_list(item, offset + 2)
            close = next(index for index in range(offset + 3, len(item)) if item[index].group() == ")")
            if local and words[close + 1:close + 2] == ["REFERENCES"]:
                target, after = qualified_name(item, close + 2, table.split(".")[0])
                remote = column_list(item, after) if words[after:after + 1] == ["("] else None
                if remote:
                    relations.append({"name": name, "from": table, "fromColumns": local, "to": target, "toColumns": remote})

    for tokens in statements(sql):
        words = [token.group().upper() for token in tokens[:10]]
        if words[:2] == ["CREATE", "TABLE"]:
            offset = 5 if words[2:5] == ["IF", "NOT", "EXISTS"] else 2
            table, after = qualified_name(tokens, offset, "public")
            if tokens[after].group() != "(":
                continue
            tables[table] = {"name": table, "columns": [], "primaryKey": [], "uniqueKeys": []}
            for item in item_list(tokens, after):
                if item[0].group().upper() in TABLE_CONSTRAINT:
                    constraint(table, item)
                elif column := identifier(item[0]):
                    end = next((index for index in range(1, len(item)) if item[index].group().upper() in TYPE_END), len(item))
                    kind = sql[item[1].start():item[end - 1].end()] if end > 1 else ""
                    tables[table]["columns"].append({"name": column, "type": kind})
        elif words[:2] == ["ALTER", "TABLE"]:
            offset = 3 if words[2:3] == ["ONLY"] else 2
            table, after = qualified_name(tokens, offset, "public")
            if table in tables and tokens[after].group().upper() == "ADD" and tokens[after + 1].group().upper() == "CONSTRAINT":
                constraint(table, tokens[after + 1:])
        elif words[:3] == ["COMMENT", "ON", "TABLE"]:
            table, after = qualified_name(tokens, 3, "public")
            if table in tables and words[after:after + 1] == ["IS"]:
                tables[table]["comment"] = comment_value(tokens[after + 1])
        elif words[:3] == ["COMMENT", "ON", "COLUMN"] and words[6:7] == ["."] and words[8:9] == ["IS"]:
            # COMMENT ON COLUMN schema.table.column IS '...'
            table, _ = qualified_name(tokens, 3, "public")
            if table in tables and (column := identifier(tokens[7])):
                column_comments[(table, column)] = comment_value(tokens[9])
    keys = {table: set(entry["primaryKey"]) for table, entry in tables.items()}
    for entry in tables.values():
        entry["columns"] = [{**column, "pk": column["name"] in keys[entry["name"]],
                             **({"comment": comment} if (comment := column_comments.get((entry["name"], column["name"]))) else {})}
                            for column in entry["columns"]]
    known = [relation for relation in relations if relation["to"] in tables]
    return {"tables": list(tables.values()), "relations": known}


def read_erd(path):
    raw = path.read_bytes()
    return {**collect_erd(raw.decode("utf-8-sig")), "ddl_sha256": sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ddl", type=Path, default=PLATFORM_DDL)
    parser.add_argument("--table", default="ncdt.asset_park")
    args = parser.parse_args()
    try:
        table = read_table(args.ddl, args.table)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(table, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
