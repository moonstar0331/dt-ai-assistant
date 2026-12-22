"""Read one permitted city-wide park statistic through the existing Asset Analysis API."""

from dataclasses import dataclass
from datetime import datetime, timezone
from http.client import HTTPException
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request

from app.retrieval.card_format import unique_object
from app.agent.map_planner import CITY_ALIASES

MAX_RESPONSE_BYTES = 512 * 1024
LOOPBACK_HOSTS = frozenset(("localhost", "127.0.0.1", "::1"))
TIMEOUT_SECONDS = 3
COUNT_PATTERNS = (
    re.compile(r"(?P<city>메카|메디나)(?:시)?(?:에는|에서|에|의|는)?\s*(?:전체\s*)?공원(?:이|은)?\s*"
               r"(?:(?:총\s*)?몇\s*(?:개|곳|건|군데)\s*(?:야|인가요|인가|예요|입니까|있어|있나요|있는지\s*알려\s*줘)?"
               r"|(?:수|개수)(?:를|가|는)?\s*(?:알려\s*줘|보여\s*줘|집계해\s*줘|얼마야)?)[?!.]*"),
    re.compile(r"(?:(?:show me|tell me)\s+)?(?:how many parks (?:are (?:there )?)?in|"
               r"(?:count|number of) (?:all )?parks in) (?P<city>makkah|mecca|madinah|medina)[?!.]*"),
    re.compile(r"how many parks does (?P<city>makkah|mecca|madinah|medina) have[?!.]*"),
    re.compile(r"(?:كم\s+(?:عدد\s+)?|عدد\s+)(?:الحدائق|حديقة|المنتزهات|منتزه) في "
               r"(?P<city>مكة|المدينة المنورة)[؟?!.]*"),
)
CITY_TITLES = {
    "002001": {"ko": "메카", "en": "Makkah", "ar": "مكة"},
    "003001": {"ko": "메디나", "en": "Madinah", "ar": "المدينة المنورة"},
}
STATS_SOURCE = {"id": "park-statistics", "title": {"ko": "자산 분석 공원 통계", "en": "Asset Analysis park statistics"}}


def requested_city(normalized):
    for pattern in COUNT_PATTERNS:
        if match := pattern.fullmatch(normalized):
            return next(code for code, names in CITY_ALIASES.items() if match["city"] in names)
    return None


def allowed_cities(member, role, menu_path):
    if type(member.get("approvalState")) is not int or member["approvalState"] != 1:
        return frozenset()
    if "effectiveCity" not in member:
        return frozenset()
    city = member["effectiveCity"]
    if member.get("primaryType") == "ADMIN":
        if city is None:
            return frozenset(CITY_TITLES)
        return frozenset((city,)) if isinstance(city, str) and city in CITY_TITLES else frozenset()
    if (member.get("primaryType") not in ("USER", "PARTNER") or not isinstance(city, str) or city not in CITY_TITLES
            or not menu_path or not isinstance(role, dict) or not isinstance(role.get("menus"), list)):
        return frozenset()
    return (frozenset((city,)) if any(isinstance(menu, dict) and menu.get("remotePath") == menu_path
                                     and menu.get("canRead") is True for menu in role["menus"]) else frozenset())


@dataclass(frozen=True)
class ParkResult:
    status: str
    count: int | None = None
    checked_at: str | None = None


class ParkStatistics:
    def __init__(self, url, auth_url, *, opener):
        parsed, auth = urlsplit(url), urlsplit(auth_url)

        def origin(parts):
            return parts.scheme, parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)

        # A local setup serves the auth gateway and the asset backend on different ports of this machine. The session
        # cookie then still never leaves the host, so loopback-to-loopback may differ in port (not in scheme).
        both_loopback = parsed.hostname in LOOPBACK_HOSTS and auth.hostname in LOOPBACK_HOSTS
        same_origin = origin(parsed) == origin(auth) or (both_loopback and parsed.scheme == auth.scheme)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None
                or parsed.query or parsed.fragment or "\\" in parsed.path
                or not parsed.path.endswith("/api/asset/statistics") or not same_origin):
            raise ValueError("--asset-stats-url은 인증 서버와 출처가 같은 자산 statistics 주소여야 합니다"
                             "(로컬에서는 둘 다 localhost·127.0.0.1이면 포트가 달라도 됩니다).")
        self.url = url
        self.opener = opener

    def read(self, city, cities, session_cookie):
        if city not in cities or city not in CITY_TITLES:
            return ParkResult("forbidden")
        query = urlencode({"amanaCode": city, "assetType": "park"})
        request = Request(f"{self.url}?{query}", headers={"Cookie": f"JWT-TOKEN={session_cookie}",
                                                        "Accept": "application/json"})
        try:
            with self.opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                return ParkResult("unavailable")
            result = json.loads(raw, object_pairs_hook=unique_object)
        except HTTPError as error:
            error.close()
            return ParkResult("forbidden" if error.code in (401, 403) else "unavailable")
        except (OSError, HTTPException, ValueError, RecursionError):
            return ParkResult("unavailable")
        if not isinstance(result, dict):
            return ParkResult("unavailable")
        if result.get("code") in (401, 403):
            return ParkResult("forbidden")
        rows = result.get("data")
        if result.get("code") != 200 or not isinstance(rows, list):
            return ParkResult("unavailable")
        if not rows:
            return ParkResult("empty")
        if any(not isinstance(row, dict) or type(row.get("cnt")) is not int or row["cnt"] < 0 for row in rows):
            return ParkResult("unavailable")
        return ParkResult("ok", sum(row["cnt"] for row in rows), datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))


def format_count(result, city, lang):
    name = CITY_TITLES[city][lang]
    if result.status == "ok":
        return {
            "ko": f"{name} 자산 분석 통계에서 공원은 {result.count:,}건입니다. 계획 공원을 포함한 통계 행의 합계이며 고유 공원 개수와 다를 수 있습니다. 조회 시각은 {result.checked_at}입니다.",
            "en": f"Asset Analysis reports {result.count:,} park records for {name}, including planned parks. This counts statistics rows and may differ from the number of distinct parks. Retrieved at {result.checked_at}.",
            "ar": f"تعرض إحصاءات تحليل الأصول {result.count:,} سجل للحدائق في {name} بما فيها الحدائق المخططة. هذا مجموع صفوف الإحصاءات وقد يختلف عن عدد الحدائق الفريدة. وقت الاستعلام {result.checked_at}.",
        }[lang]
    if result.status == "empty":
        return {"ko": f"{name}에서 조회된 공원 통계 자료가 없습니다.",
                "en": f"Asset Analysis returned no park statistics for {name}.",
                "ar": f"لم يرجع تحليل الأصول بيانات لإحصاءات الحدائق في {name}."}[lang]
    if result.status == "forbidden":
        return {"ko": "현재 계정으로 이 도시의 공원 통계를 조회할 수 없습니다.",
                "en": "Your current account cannot view park statistics for this city.",
                "ar": "حسابك الحالي لا يملك صلاحية الاطلاع على إحصاءات الحدائق لهذه المدينة."}[lang]
    return {"ko": "자산 분석 통계를 불러오지 못했습니다. 잠시 후 다시 요청해 주세요.",
            "en": "Park statistics are temporarily unavailable. Please try again shortly.",
            "ar": "تعذر جلب إحصاءات الحدائق. يرجى المحاولة مرة أخرى بعد قليل."}[lang]


CITY_REQUIRED = {
    "ko": "메카나 메디나 한 도시의 전체 공원 통계 건수를 물어보세요. 예를 들어 ‘메디나에 공원이 몇 개야?’라고 입력해 주세요.",
    "en": "Ask for the overall park statistics for one city, Makkah or Madinah. For example, ‘How many parks are in Madinah?’",
    "ar": "اطلب إجمالي إحصاءات الحدائق لمدينة واحدة، مكة أو المدينة المنورة. مثلاً: كم حديقة في المدينة المنورة؟",
}
