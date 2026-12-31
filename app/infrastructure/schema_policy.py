"""Shared metadata policy for DDL, live collection and curated definitions."""

import re
import unicodedata


SENSITIVE = re.compile(
    r"password|passwd|pwd|secret|token|apikey|privatekey|accesskey|credential|sessionid|jwt|"
    r"email|phone|mobile|mobilnumber|contact|passport|nationalid|nationality|identity|"
    r"owner|username|userid|createduser|editeduser|updateduser|createdby|updatedby|"
    r"firstname|lastname|fullname|personname|memberid|contractorname|consultantname|agentname|"
    r"birthdate|dateofbirth|gender|address|deednumber|personalid|ssn|iban|"
    r"비밀번호|주민등록|전화번호|연락처|이메일|كلمةالمرور|الهاتف|البريدالإلكتروني"
)
UNSAFE_COMMENT = re.compile(
    r"@|https?://|\b\d{7,}\b|\b(?:ignore|override|system|assistant|prompt|instructions?|"
    r"password|token|secret|credentials?|api[_ -]?key|bearer)\b|비밀번호|인증키|지시문|무시하|"
    r"كلمة المرور|تجاهل|<[^>]*>|[\x00-\x08\x0b-\x1f\x7f]", re.IGNORECASE
)
SPATIAL = re.compile(
    r'^(?:(?:"[^"]+"|[\w]+)\.)?"?(geometry|geography)"?'
    r'(?:\(\s*([a-z]+)(?:\s*,\s*(-?\d+))?\s*\))?$', re.IGNORECASE
)


def blocked_column(scope, table, column):
    normalized = unicodedata.normalize("NFKC", column).casefold()
    compact = re.sub(r"[^\w]|_", "", normalized)
    return (bool(SENSITIVE.search(compact)) or compact in {"user", "login", "auth", "pin", "salt", "hash", "idno"}
            or column in scope.get("excludedColumns", {}).get(table, ()))


def safe_comment(text, excluded=()):
    if not text or UNSAFE_COMMENT.search(text) or any(name.casefold() in text.casefold() for name in excluded):
        return None
    return " ".join(text.split())[:512] or None


def spatial_info(data_type):
    """Use declared typmods only. A missing SRID is not evidence of a default CRS."""
    match = SPATIAL.fullmatch(data_type.strip())
    if not match:
        return None
    kind, shape, srid = match.groups()
    return {"kind": kind.lower(), "type": shape.upper() if shape else None,
            "srid": int(srid) if srid and int(srid) > 0 else None}


def scoped_erd(scope, erd):
    """Project only allowed facts. Never expose part of a composite constraint."""
    allowed = {name for domain in scope["domains"] for name in domain["tables"]}
    tables, visible = [], {}
    for raw in erd["tables"]:
        name = raw["name"]
        if name not in allowed:
            continue
        columns = []
        excluded = {field["name"] for field in raw["columns"] if blocked_column(scope, name, field["name"])}
        excluded.update(scope.get("excludedColumns", {}).get(name, ()))
        for field in raw["columns"]:
            if field["name"] in excluded:
                continue
            column = {"name": field["name"], "type": field["type"], "nullable": field.get("nullable")}
            if comment := safe_comment(field.get("comment"), excluded):
                column["comment"] = comment
            if spatial := spatial_info(field["type"]):
                column["spatial"] = spatial
            columns.append(column)
        if not columns and (raw["columns"] or raw.get("kind") not in {"view", "materialized_view"}):
            continue
        visible[name] = {field["name"] for field in columns}
        primary = raw["primaryKey"] if set(raw["primaryKey"]) <= visible[name] else []
        for field in columns:
            field["pk"] = field["name"] in primary
        table = {"name": name, "kind": raw.get("kind", "table"), "columns": columns,
                 "primaryKey": primary, "uniqueKeys": [key for key in raw["uniqueKeys"] if set(key) <= visible[name]]}
        if comment := safe_comment(raw.get("comment"), excluded):
            table["comment"] = comment
        tables.append(table)
    relations = []
    for edge in erd["relations"]:
        left, right = edge["fromColumns"], edge["toColumns"]
        if (left and len(left) == len(right) and set(left) <= visible.get(edge["from"], set())
                and set(right) <= visible.get(edge["to"], set())):
            relations.append(edge)
    return {"tables": tables, "relations": relations, "schemas": sorted({name.split(".")[0] for name in visible})}
