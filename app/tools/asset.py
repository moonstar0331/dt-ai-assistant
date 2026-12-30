"""Turn Asset Analysis replies into figures. The declaration is ``registry/apps/asset.json``.

Every number comes from the reply; no model writes or edits a value. The facility counts read one row per
municipality and facility type and sum ``cnt``. The park list is large (several MB), so only
``(unqId, name, classification)`` and the folded name are kept. The park buffer is a ready-made GeoJSON polygon whose
radius is fixed inside that service.
"""

from datetime import datetime, timezone
import json
import math
import re
import unicodedata

from app.retrieval.card_format import unique_object
from app.tools.platform_api import Adapter, ToolError

# API row value -> (stable key, labels)
ASSET_TYPES = {
    "School": ("school", {"ko": "학교", "en": "Schools", "ar": "المدارس"}),
    "Hospital": ("hospital", {"ko": "병원", "en": "Hospitals", "ar": "المستشفيات"}),
    "Park": ("park", {"ko": "공원", "en": "Parks", "ar": "الحدائق"}),
    "Mosque": ("mosque", {"ko": "모스크", "en": "Mosques", "ar": "المساجد"}),
}


MAX_NAME = 64  # the browser rejects longer labels
MAX_PARK_MATCHES = 5
MAX_ID = 64
MAX_POLYGONS = 500  # the browser's GeoJSON limits; larger input would be rejected there
MAX_POSITIONS = 50_000
# Radius (m) the asset service applies per park classification (from its mapper SQL; the caller cannot change it).
BUFFER_RADIUS = {1: 800, 2: 800, 3: 800, 4: 300}
DEFAULT_BUFFER_RADIUS = 800
_ARABIC_MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")
_ARABIC_LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
GENERIC_PARK_WORDS = frozenset({
    "حديقه", "حدائق", "منتزه", "متنزه", "حول", "في", "من", "قرب", "محيط", "منطقه", "نطاق", "عرض", "اظهر", "اعرض", "ال"})


def fold_arabic(value):
    """Compare Arabic names without vowel marks, tatweel and the common letter variants."""
    text = _ARABIC_MARKS.sub("", unicodedata.normalize("NFKC", value)).translate(_ARABIC_LETTERS)
    return " ".join(text.casefold().split())


def park_tokens(value):
    """Search tokens of an Arabic park name: folded, without generic words (park, around, ...) and one-letter noise."""
    return [token for token in fold_arabic(value).split() if len(token) >= 2 and token not in GENERIC_PARK_WORDS]


def buffer_radius(classification):
    return BUFFER_RADIUS.get(classification, DEFAULT_BUFFER_RADIUS) if type(classification) is int else DEFAULT_BUFFER_RADIUS


def _rows(data):
    if not isinstance(data, list):
        raise ToolError("unavailable")
    if any(not isinstance(row, dict) or type(row.get("cnt")) is not int or row["cnt"] < 0 for row in data):
        raise ToolError("unavailable")
    return data


def _park_count(rows, arguments):
    """Return ``{"count", "checkedAt"}``; ``count`` is ``None`` when the API has no rows for the city."""
    return {"count": sum(row["cnt"] for row in rows) if rows else None, "checkedAt": _now()}


def _by_type(rows, arguments):
    """Return ``{"city", "checkedAt", "totals": {key: count}, "ignoredTypes": bool, "empty": bool}``."""
    return {"city": arguments["city"], "checkedAt": _now(), **_totals(rows), "empty": not rows}


def _by_municipality(rows, arguments):
    """The fields of ``_by_type`` plus ``groups`` (``[(name, count)]``, largest first) and ``truncated``."""
    grouped = {}
    for row in rows:
        known = ASSET_TYPES.get(row.get("assetType")) if isinstance(row.get("assetType"), str) else None
        if known is None or known[0] != arguments["assetType"]:
            continue
        # Group on the raw name pair so two different municipalities never merge; only the label is cleaned.
        pair = (row.get("municipality2"), row.get("municipality1"))
        grouped[pair] = grouped.get(pair, 0) + row["cnt"]
    named = [(_name(pair[0]) or _name(pair[1]), count, pair) for pair, count in grouped.items()]
    ordered = sorted(named, key=lambda item: (-item[1], item[0] or "", str(item[2])))
    ordered = [(name, count) for name, count, _ in ordered]
    return {**_by_type(rows, arguments), "groups": ordered[:arguments["limit"]],
            "truncated": len(ordered) > arguments["limit"]}


def _park_names(data):
    rows = data.get("park") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ToolError("unavailable")
    parks = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("unqId"), str) or not 0 < len(row["unqId"]) <= MAX_ID:
            continue
        name = _name(row.get("parksandrecreationNameAr")) or _name(row.get("parksandrecreationNameEn"))
        if name:
            parks.append((row["unqId"], name, row.get("classification") if type(row.get("classification")) is int else None,
                          fold_arabic(name)))
    return parks


def _matching_parks(parks, arguments):
    """Parks whose folded name holds every token. Returns ``{"total", "matches": [(unqId, name, class)]}``."""
    tokens = arguments["tokens"]
    found = [park for park in parks if all(token in park[3] for token in tokens)]
    joined = " ".join(tokens)
    # A name equal to the query (with or without the word "park") wins over longer names that only contain it.
    exact = [park for park in found if park[3] in (joined, f"حديقه {joined}")]
    chosen = sorted(exact or found, key=lambda park: (len(park[3]), park[0]))
    return {"total": len(chosen), "matches": [park[:3] for park in chosen[:MAX_PARK_MATCHES]]}


def _buffer_polygon(data, arguments):
    """The GeoJSON polygon (``{"type", "coordinates"}``) of one park's buffer, or ``None`` when there is none."""
    if not isinstance(data, dict):
        raise ToolError("unavailable")
    raw = data.get("assetBuffer")
    if raw is None:
        return None
    try:
        return _polygon_geometry(json.loads(raw, object_pairs_hook=unique_object) if isinstance(raw, str) else None)
    except (ValueError, RecursionError):
        raise ToolError("unavailable") from None


def _position(value):
    return (isinstance(value, list) and len(value) >= 2 and all(type(n) in (int, float) and math.isfinite(n) for n in value[:2])
            and abs(value[0]) <= 180 and abs(value[1]) <= 90)


def _polygon_geometry(geometry):
    """A Polygon/MultiPolygon with sane coordinates, reduced to ``{"type", "coordinates"}``; anything else is an error."""
    if not isinstance(geometry, dict) or not isinstance(geometry.get("coordinates"), list):
        raise ToolError("unavailable")
    kind = geometry.get("type")
    polygons = [geometry["coordinates"]] if kind == "Polygon" else geometry["coordinates"] if kind == "MultiPolygon" else None
    if not polygons or len(polygons) > MAX_POLYGONS:
        raise ToolError("unavailable")
    positions = 0
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            raise ToolError("unavailable")
        for ring in polygon:
            if not isinstance(ring, list) or len(ring) < 4 or not all(_position(p) for p in ring):
                raise ToolError("unavailable")
            positions += len(ring)
    if positions > MAX_POSITIONS:
        raise ToolError("unavailable")
    return {"type": kind, "coordinates": geometry["coordinates"]}


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _name(value):
    """A municipality name from the API, cleaned for display; ``None`` when it is missing."""
    if not isinstance(value, str):
        return None
    cleaned = "".join(char for char in value if char.isprintable()).strip()
    return cleaned[:MAX_NAME] or None


def _totals(rows):
    totals = {key: 0 for key, _ in ASSET_TYPES.values()}
    ignored = False
    for row in rows:
        known = ASSET_TYPES.get(row.get("assetType")) if isinstance(row.get("assetType"), str) else None
        if known is None:
            ignored = True
            continue
        totals[known[0]] += row["cnt"]
    return {"totals": totals, "ignoredTypes": ignored}


ADAPTERS = {
    "park_count": Adapter(_park_count, _rows),
    "assets_by_type": Adapter(_by_type, _rows),
    "assets_by_municipality": Adapter(_by_municipality, _rows),
    "park_names": Adapter(_matching_parks, _park_names),
    "park_buffer": Adapter(_buffer_polygon),
}
