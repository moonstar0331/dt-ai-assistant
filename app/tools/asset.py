"""Asset Analysis tools run by the agent.

``aggregate_assets`` reads the existing ``GET /api/asset/statistics`` (no ``assetType``, so one row per
municipality and facility type) with the caller's own session cookie and sums ``cnt`` per facility type.
Every number comes from that response; no model writes or edits a value.

``query_assets`` runs one of the approved parameter templates (``QUERY_TEMPLATES``) over the same response.
A template names its parameters and their limits; there is no free-form query, so nothing can write, join
other tables or read more rows than the template allows.

``search_parks`` finds parks of one city by name in ``POST /api/asset/list``. That response is large (several MB), so
only ``(unqId, name, classification)`` is kept, per city, for a short time; no other field is read or stored.
``park_buffer`` reads ``GET /api/asset/buffer`` for one park: a ready-made GeoJSON polygon whose radius is fixed
inside that service. Neither tool takes a radius, a query or a geometry from the caller.
"""

from datetime import datetime, timezone
from http.client import HTTPException
import json
import math
import re
from threading import Lock
from time import monotonic
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request

from app.retrieval.card_format import unique_object
from app.tools.park_statistics import CITY_TITLES, MAX_RESPONSE_BYTES, TIMEOUT_SECONDS

# API row value -> (stable key, labels)
ASSET_TYPES = {
    "School": ("school", {"ko": "학교", "en": "Schools", "ar": "المدارس"}),
    "Hospital": ("hospital", {"ko": "병원", "en": "Hospitals", "ar": "المستشفيات"}),
    "Park": ("park", {"ko": "공원", "en": "Parks", "ar": "الحدائق"}),
    "Mosque": ("mosque", {"ko": "모스크", "en": "Mosques", "ar": "المساجد"}),
}


MAX_GROUPS = 20
MAX_NAME = 64  # the browser rejects longer labels
QUERY_TEMPLATES = {
    # Facility count of one type per municipality, largest first.
    "by_municipality": {"city": "city code", "assetType": "school|hospital|park|mosque", "limit": f"1..{MAX_GROUPS}"},
}


PARK_LIST_MAX_BYTES = 16 * 1024 * 1024  # one city is about 6 MB
PARK_LIST_TIMEOUT_SECONDS = 15
PARK_CACHE_TTL_SECONDS = 30 * 60
MAX_PARK_MATCHES = 5
MAX_ID = 64
BUFFER_MAX_BYTES = 256 * 1024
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


class AssetError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class AssetTools:
    def __init__(self, statistics, *, clock=monotonic):
        # ``statistics`` is the configured ParkStatistics: it already validated the URL and owns the opener.
        self._url = statistics.url
        self._opener = statistics.opener
        # The URL ends with ``/api/asset/statistics`` (checked by ParkStatistics); the sibling endpoints share its prefix.
        self._base = self._url[: -len("statistics")]
        self._clock = clock
        self._parks = {}
        self._parks_lock = Lock()

    def aggregate_assets(self, city, cities, session_cookie):
        """Return ``{"city", "checkedAt", "totals": {key: count}, "ignoredTypes": bool, "empty": bool}``."""
        rows = self._rows(city, cities, session_cookie)
        return {"city": city, "checkedAt": _now(), **_totals(rows), "empty": not rows}

    def query_assets(self, template, params, cities, session_cookie):
        """Run an approved template. Returns the aggregate fields plus ``groups`` (``[(name, count)]``)."""
        if (template not in QUERY_TEMPLATES or not isinstance(params, dict) or params.keys() != QUERY_TEMPLATES[template].keys()):
            raise AssetError("invalid_input")
        kind, limit = params["assetType"], params["limit"]
        if (not isinstance(params["city"], str) or kind not in {key for key, _ in ASSET_TYPES.values()}
                or type(limit) is not int or not 1 <= limit <= MAX_GROUPS):
            raise AssetError("invalid_input")
        rows = self._rows(params["city"], cities, session_cookie)
        grouped = {}
        for row in rows:
            known = ASSET_TYPES.get(row.get("assetType")) if isinstance(row.get("assetType"), str) else None
            if known is None or known[0] != kind:
                continue
            # Group on the raw name pair so two different municipalities never merge; only the label is cleaned.
            pair = (row.get("municipality2"), row.get("municipality1"))
            grouped[pair] = grouped.get(pair, 0) + row["cnt"]
        named = [(_name(pair[0]) or _name(pair[1]), count, pair) for pair, count in grouped.items()]
        ordered = sorted(named, key=lambda item: (-item[1], item[0] or "", str(item[2])))
        ordered = [(name, count) for name, count, _ in ordered]
        return {"city": params["city"], "checkedAt": _now(), **_totals(rows), "empty": not rows,
                "groups": ordered[:limit], "truncated": len(ordered) > limit}

    def search_parks(self, city, tokens, cities, session_cookie):
        """Parks of ``city`` whose folded name holds every token. Returns ``{"total", "matches": [(unqId, name, class)]}``."""
        if (not isinstance(tokens, list) or not 1 <= len(tokens) <= 8
                or any(not isinstance(token, str) or not 2 <= len(token) <= MAX_NAME for token in tokens)):
            raise AssetError("invalid_input")
        parks = self._park_names(city, cities, session_cookie)
        found = [park for park in parks if all(token in park[3] for token in tokens)]
        joined = " ".join(tokens)
        # A name equal to the query (with or without the word "park") wins over longer names that only contain it.
        exact = [park for park in found if park[3] in (joined, f"حديقه {joined}")]
        chosen = sorted(exact or found, key=lambda park: (len(park[3]), park[0]))
        return {"total": len(chosen), "matches": [park[:3] for park in chosen[:MAX_PARK_MATCHES]]}

    def park_buffer(self, city, unq_id, cities, session_cookie):
        """The GeoJSON polygon (``{"type", "coordinates"}``) of one park's buffer, or ``None`` when there is none."""
        if city not in cities or city not in CITY_TITLES:
            raise AssetError("forbidden")
        if not isinstance(unq_id, str) or not 0 < len(unq_id) <= MAX_ID:
            raise AssetError("invalid_input")
        query = urlencode({"type": "park", "amanaCode": city, "unqId": unq_id})
        data = self._call(Request(f"{self._base}buffer?{query}", headers=self._headers(session_cookie)), BUFFER_MAX_BYTES,
                          TIMEOUT_SECONDS)
        if not isinstance(data, dict):
            raise AssetError("unavailable")
        raw = data.get("assetBuffer")
        if raw is None:
            return None
        try:
            return _polygon_geometry(json.loads(raw, object_pairs_hook=unique_object) if isinstance(raw, str) else None)
        except (ValueError, RecursionError):
            raise AssetError("unavailable") from None

    def _park_names(self, city, cities, session_cookie):
        if city not in cities or city not in CITY_TITLES:
            raise AssetError("forbidden")
        with self._parks_lock:
            cached = self._parks.get(city)
            if cached and cached[0] > self._clock():
                return cached[1]
        body = json.dumps({"amanaCode": city}).encode("utf-8")
        request = Request(f"{self._base}list", data=body, method="POST",
                          headers={**self._headers(session_cookie), "Content-Type": "application/json"})
        data = self._call(request, PARK_LIST_MAX_BYTES, PARK_LIST_TIMEOUT_SECONDS)
        rows = data.get("park") if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise AssetError("unavailable")
        parks = []
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("unqId"), str) or not 0 < len(row["unqId"]) <= MAX_ID:
                continue
            name = _name(row.get("parksandrecreationNameAr")) or _name(row.get("parksandrecreationNameEn"))
            if name:
                parks.append((row["unqId"], name, row.get("classification") if type(row.get("classification")) is int else None,
                              fold_arabic(name)))
        with self._parks_lock:
            self._parks[city] = (self._clock() + PARK_CACHE_TTL_SECONDS, parks)
        return parks

    def _headers(self, session_cookie):
        return {"Cookie": f"JWT-TOKEN={session_cookie}", "Accept": "application/json"}

    def _call(self, request, max_bytes, timeout):
        """Send one request and return the ``data`` of the standard ``{code, data}`` reply."""
        try:
            with self._opener.open(request, timeout=timeout) as response:
                raw = response.read(max_bytes + 1)
            if len(raw) > max_bytes:
                raise AssetError("unavailable")
            result = json.loads(raw, object_pairs_hook=unique_object)
        except HTTPError as error:
            error.close()
            raise AssetError("forbidden" if error.code in (401, 403) else "unavailable") from None
        except (OSError, HTTPException, ValueError, RecursionError):
            raise AssetError("unavailable") from None
        if not isinstance(result, dict):
            raise AssetError("unavailable")
        if result.get("code") in (401, 403):
            raise AssetError("forbidden")
        if result.get("code") != 200:
            raise AssetError("unavailable")
        return result.get("data")

    def _rows(self, city, cities, session_cookie):
        if city not in cities or city not in CITY_TITLES:
            raise AssetError("forbidden")
        request = Request(f"{self._url}?{urlencode({'amanaCode': city})}",
                          headers={"Cookie": f"JWT-TOKEN={session_cookie}", "Accept": "application/json"})
        try:
            with self._opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise AssetError("unavailable")
            result = json.loads(raw, object_pairs_hook=unique_object)
        except HTTPError as error:
            error.close()
            raise AssetError("forbidden" if error.code in (401, 403) else "unavailable") from None
        except (OSError, HTTPException, ValueError, RecursionError):
            raise AssetError("unavailable") from None
        if not isinstance(result, dict):
            raise AssetError("unavailable")
        if result.get("code") in (401, 403):
            raise AssetError("forbidden")
        rows = result.get("data")
        if result.get("code") != 200 or not isinstance(rows, list):
            raise AssetError("unavailable")
        if any(not isinstance(row, dict) or type(row.get("cnt")) is not int or row["cnt"] < 0 for row in rows):
            raise AssetError("unavailable")
        return rows


def _position(value):
    return (isinstance(value, list) and len(value) >= 2 and all(type(n) in (int, float) and math.isfinite(n) for n in value[:2])
            and abs(value[0]) <= 180 and abs(value[1]) <= 90)


def _polygon_geometry(geometry):
    """A Polygon/MultiPolygon with sane coordinates, reduced to ``{"type", "coordinates"}``; anything else is an error."""
    if not isinstance(geometry, dict) or not isinstance(geometry.get("coordinates"), list):
        raise AssetError("unavailable")
    kind = geometry.get("type")
    polygons = [geometry["coordinates"]] if kind == "Polygon" else geometry["coordinates"] if kind == "MultiPolygon" else None
    if not polygons or len(polygons) > MAX_POLYGONS:
        raise AssetError("unavailable")
    positions = 0
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            raise AssetError("unavailable")
        for ring in polygon:
            if not isinstance(ring, list) or len(ring) < 4 or not all(_position(p) for p in ring):
                raise AssetError("unavailable")
            positions += len(ring)
    if positions > MAX_POSITIONS:
        raise AssetError("unavailable")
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
