"""Describe what one row of a table is and how its rows are told apart, from the DDL keys alone (E-34).

The sentences carry no row counts: they state the declared primary key and unique constraints, or that there are none.
Key columns are named by their labels, not their physical names, so an answer never needs an internal identifier.
"""

LANGS = ("ko", "en", "ar")
ROW = {
    "ko": "{title}: 한 행은 이 테이블의 레코드 하나입니다.",
    "en": "{title}: one row is one record of this table.",
    "ar": "{title}: الصف الواحد هو سجل واحد من هذا الجدول.",
}
PRIMARY = {
    "ko": "기본 키는 {keys}입니다.",
    "en": "The primary key is {keys}.",
    "ar": "المفتاح الأساسي هو {keys}.",
}
UNIQUE = {
    "ko": "고유 제약은 {keys}입니다.",
    "en": "The unique constraint is {keys}.",
    "ar": "القيد الفريد هو {keys}.",
}
NO_KEY = {
    "ko": "기본 키와 고유 제약이 없어 같은 대상이 여러 행으로 들어 있을 수 있습니다. 고유 개수를 세려면 합의한 식별 기준이 필요합니다.",
    "en": "It has no primary key or unique constraint, so the same entity can appear in several rows. Counting distinct entities needs an agreed identification rule.",
    "ar": "لا يحتوي على مفتاح أساسي ولا قيد فريد، لذلك قد يظهر الكيان نفسه في عدة صفوف. ويتطلب حساب الكيانات الفريدة معيار تعريف متفقاً عليه.",
}
ROWS_ARE_RESULT_ROWS = {
    "ko": "행 수는 조회 결과의 행을 그대로 센 값이며, 이 설명에는 실제 건수가 없습니다.",
    "en": "A row count counts the result rows as they are, and this description holds no actual figures.",
    "ar": "يُحتسب عدد الصفوف بعدد صفوف نتيجة الاستعلام كما هي، ولا تتضمن هذه الصياغة أرقاماً فعلية.",
}
DOMAIN = {
    "ko": "{title}의 테이블 {total}개 중 기본 키가 있는 테이블은 {primary}개, 유니크 제약만 있는 테이블은 {unique}개, 둘 다 없는 테이블은 {none}개입니다. 테이블을 지정하면 그 테이블의 키를 설명합니다.",
    "en": "Of the {total} tables in {title}, {primary} have a primary key, {unique} have only a unique constraint, and {none} have neither. Name a table to get its key.",
    "ar": "من بين {total} جدولاً في {title}، لدى {primary} منها مفتاح أساسي، ولدى {unique} قيد فريد فقط، ولا يوجد لدى {none} أي منهما. حدّد جدولاً لتعرف مفتاحه.",
}


def keys_text(columns, dataset, lang):
    labels = [dataset["fields"][name][lang] if name in dataset["fields"] and lang in dataset["fields"][name] else None
              for name in columns]
    return "(" + ", ".join(labels) + ")" if None not in labels else None


def table_definition(dataset, table):
    """Per-language sentences for one dataset; `table` is its DDL catalog entry."""
    text = {}
    for lang in LANGS:
        parts = [ROW[lang].format(title=dataset["title"][lang])]
        groups = [(PRIMARY, [table["primaryKey"]] if table["primaryKey"] else []), (UNIQUE, table["uniqueKeys"])]
        for template, keys in groups:
            rendered = [keys_text(key, dataset, lang) for key in keys]
            if keys and None not in rendered:
                parts.append(template[lang].format(keys="; ".join(rendered)))
        if len(parts) == 1:
            parts.append(NO_KEY[lang])
        parts.append(ROWS_ARE_RESULT_ROWS[lang])
        text[lang] = " ".join(parts)
    return text


def domain_definition(title, tables):
    """Per-language sentences summarizing the keys of a domain's DDL catalog entries."""
    primary = sum(bool(table["primaryKey"]) for table in tables)
    unique = sum(not table["primaryKey"] and bool(table["uniqueKeys"]) for table in tables)
    counts = {"total": len(tables), "primary": primary, "unique": unique, "none": len(tables) - primary - unique}
    return {lang: DOMAIN[lang].format(title=title[lang], **counts) + " " + ROWS_ARE_RESULT_ROWS[lang] for lang in LANGS}
