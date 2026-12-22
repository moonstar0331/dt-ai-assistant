"""Asset Analysis tools run by the agent.

``aggregate_assets`` reads the existing ``GET /api/asset/statistics`` (no ``assetType``, so one row per
municipality and facility type) with the caller's own session cookie and sums ``cnt`` per facility type.
Every number comes from that response; no model writes or edits a value.

``query_assets`` runs one of the approved parameter templates (``QUERY_TEMPLATES``) over the same response.
A template names its parameters and their limits; there is no free-form query, so nothing can write, join
other tables or read more rows than the template allows.
"""

from datetime import datetime, timezone
from http.client import HTTPException
import json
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


class AssetError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class AssetTools:
    def __init__(self, statistics):
        # ``statistics`` is the configured ParkStatistics: it already validated the URL and owns the opener.
        self._url = statistics.url
        self._opener = statistics.opener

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
