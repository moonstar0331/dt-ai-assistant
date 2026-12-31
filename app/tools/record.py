"""Read declared figures from one row of an API reply: the ``read`` part of a declaration, instead of an adapter."""

from dataclasses import dataclass
import json

from app.retrieval.card_format import unique_object
from app.tools.platform_api import Adapter, ToolError


@dataclass(frozen=True)
class RecordSource:
    city: str  # the field of a row that holds its city code
    where: dict  # other fields that pick the row: field -> text
    json: str | None  # the field that holds the figures as JSON text; without it they are fields of the row


def record_adapter(source, fields):
    """Return ``{field: figure}`` of the one matching row, or ``None`` when the city has no such row.

    Two matching rows or a figure that is not a count make the reply unusable: choosing one would be a guess.
    """
    def answer(data, arguments):
        if not isinstance(data, list) or any(not isinstance(row, dict) for row in data):
            raise ToolError("unavailable")
        rows = [row for row in data if row.get(source.city) == arguments["city"]
                and all(row.get(field) == value for field, value in source.where.items())
                and (source.json is None or row.get(source.json) is not None)]
        if not rows:
            return None
        record = rows[0] if source.json is None else _parsed(rows[0][source.json])
        if len(rows) > 1 or not isinstance(record, dict):
            raise ToolError("unavailable")
        figures = {field: record.get(field) for field in fields}
        if any(type(value) is not int or value < 0 for value in figures.values()):
            raise ToolError("unavailable")
        return figures

    return Adapter(answer, filters_city=True)


def _parsed(text):
    try:
        return json.loads(text, object_pairs_hook=unique_object)
    except (TypeError, ValueError, RecursionError):
        raise ToolError("unavailable") from None
