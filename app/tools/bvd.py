"""Read-only building licence figures of one city from the BVD (NCBM) API.

The API takes no parameters and returns every city from the last successful daily batch. Only the rows of the
requested, permitted city are looked at; nothing about another city leaves this module.
"""

from datetime import datetime

from app.tools.platform_api import Adapter, ToolError

# Like the NCBM screen: the ten largest purposes, then the rest as one figure.
TOP_PURPOSES = 10
MAX_LABEL = 64
COUNTS = {"total": "totalBuildingCount", "linked": "spatialJoinedCount", "unlinked": "notSpatialJoinedCount"}


def _license_status(data, arguments):
    """Return ``{"city", "asOf", "counts", "settlementsExcluded", "purposes"}``; ``counts`` is ``None`` without data.

    ``purposes`` holds ``{"label", "linked", "unlinked", "total"}`` in the order of the API.
    """
    city = arguments["city"]
    if not isinstance(data, dict):
        raise ToolError("unavailable")
    totals = _city_rows(data, "ncbmBuildingLicenseStats", city)
    if not totals:
        return {"city": city, "asOf": None, "counts": None, "settlementsExcluded": False, "purposes": []}
    types = _city_rows(data, "ncbmBuildingLicenseTypeStats", city)
    excluded = _excludes_settlements(totals + types)
    purposes = [{"label": _label(row.get("type")), **_counts(row, excluded)} for row in types]
    return {"city": city, "asOf": _as_of(_city_rows(data, "ncbmLicenseStats", city)),
            "counts": _counts(totals[-1], excluded), "settlementsExcluded": excluded, "purposes": purposes}


def _city_rows(data, name, city):
    rows = data.get(name)
    if rows is None:
        return []
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ToolError("unavailable")
    return [row for row in rows if row.get("amanaCode") == city]


def _excludes_settlements(rows):
    """Whether these rows carry the figures without informal settlements. A mixture cannot be described truthfully."""
    present = {row.get(f"{key}PisExcluded") is not None for row in rows for key in COUNTS.values()}
    if len(present) != 1:
        raise ToolError("unavailable")
    return present.pop()


def _counts(row, excluded):
    counts = {name: row.get(f"{key}PisExcluded" if excluded else key) for name, key in COUNTS.items()}
    if any(type(value) is not int or value < 0 for value in counts.values()):
        raise ToolError("unavailable")
    return counts


def _label(value):
    return value.strip()[:MAX_LABEL] if isinstance(value, str) else ""


def _as_of(rows):
    """When the batch wrote its figures. Building rows have no time, the licence rows of the same batch do."""
    times = []
    for row in rows:
        try:
            times.append(datetime.fromisoformat(row["createdAt"]))
        except (KeyError, TypeError, ValueError):
            continue
    # The API sends no time zone, so the text is kept as it is and never converted.
    return max(times, key=lambda time: time.replace(tzinfo=None)).strftime("%Y-%m-%d %H:%M") if times else None


def top_purposes(purposes, key):
    """``([(label, count)], rest)`` like the chart of the NCBM screen; ``rest`` is ``None`` when nothing is left over."""
    ordered = sorted(purposes, key=lambda purpose: -purpose[key])
    rest = ordered[TOP_PURPOSES:]
    return ([(purpose["label"], purpose[key]) for purpose in ordered[:TOP_PURPOSES]],
            sum(purpose[key] for purpose in rest) if rest else None)


ADAPTERS = {"license_status": Adapter(_license_status, filters_city=True)}
