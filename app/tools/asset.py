"""Asset Analysis tools run by the agent.

``aggregate_assets`` reads the existing ``GET /api/asset/statistics`` (no ``assetType``, so one row per
municipality and facility type) with the caller's own session cookie and sums ``cnt`` per facility type.
Every number comes from that response; no model writes or edits a value.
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
        """Return ``{"city", "checkedAt", "totals": {key: count}, "ignoredTypes": bool}``."""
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
        totals = {key: 0 for key, _ in ASSET_TYPES.values()}
        ignored = False
        for row in rows:
            if not isinstance(row, dict) or type(row.get("cnt")) is not int or row["cnt"] < 0:
                raise AssetError("unavailable")
            known = ASSET_TYPES.get(row.get("assetType")) if isinstance(row.get("assetType"), str) else None
            if known is None:
                ignored = True
                continue
            totals[known[0]] += row["cnt"]
        return {"city": city, "checkedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "totals": totals, "ignoredTypes": ignored, "empty": not rows}
