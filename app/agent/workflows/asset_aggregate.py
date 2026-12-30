"""Deterministic workflow: facility counts by type for one city.

The server validates the request, calls ``aggregate_assets`` with the user's own session, stores the table
under a ``resultId`` and wording is plain code. No model is involved, so no number can be invented.
"""

from app.agent.runner import RunOutput
from app.tools.asset import ASSET_TYPES
from app.tools.park_statistics import CITY_TITLES

SOURCE = {"id": "asset-statistics", "title": {"ko": "자산 분석 통계", "en": "Asset Analysis statistics",
                                              "ar": "إحصاءات تحليل الأصول"}}
COLUMNS = {"ko": ("시설 유형", "건수"), "en": ("Facility type", "Count"), "ar": ("نوع المنشأة", "العدد")}
CITY_REQUIRED = {
    "ko": "집계할 도시를 한 곳만 알려 주세요. 예를 들어 ‘메디나 시설 유형별로 집계해 줘’라고 입력해 주세요.",
    "en": "Tell me one city to summarize, Makkah or Madinah. For example, ‘Count facilities by type in Madinah’.",
    "ar": "حدّد مدينة واحدة للتجميع، مكة أو المدينة المنورة. مثلاً: إحصاء المنشآت حسب النوع في المدينة المنورة.",
}
ANSWER = {
    "ko": "{city}의 시설 유형별 건수입니다(합계 {total:,}건). 자산 분석 통계 행의 합계이며 계획 공원을 포함할 수 있고 고유 시설 수와 다를 수 있습니다. 조회 시각은 {at}입니다.",
    "en": "Facility counts by type for {city} (total {total:,}). These sum Asset Analysis statistics rows, may include planned parks and can differ from the number of distinct facilities. Retrieved at {at}.",
    "ar": "عدد المنشآت حسب النوع في {city} (المجموع {total:,}). هذا مجموع صفوف إحصاءات تحليل الأصول وقد يشمل الحدائق المخططة وقد يختلف عن عدد المنشآت الفريدة. وقت الاستعلام {at}.",
}
EMPTY = {"ko": "{city}에서 조회된 시설 통계 자료가 없습니다.", "en": "Asset Analysis returned no facility statistics for {city}.",
         "ar": "لم يرجع تحليل الأصول بيانات إحصاءات المنشآت في {city}."}


NOT_CONFIGURED = {
    "ko": "이 서버에는 시설 통계 조회가 설정되어 있지 않아 집계할 수 없습니다. 관리자에게 자산 통계 주소(--asset-stats-url) 설정을 요청해 주세요.",
    "en": "Facility statistics are not configured on this server, so I cannot count them. Ask an administrator to set the asset statistics URL (--asset-stats-url).",
    "ar": "إحصاءات المنشآت غير مهيأة على هذا الخادم، لذلك لا يمكن إجراء الإحصاء. اطلب من المسؤول ضبط عنوان إحصاءات الأصول (--asset-stats-url).",
}


def not_configured(lang):
    return RunOutput(answer=NOT_CONFIGURED[lang], sources=[], warnings=["asset_not_configured"])


def city_required(lang):
    return RunOutput(answer=CITY_REQUIRED[lang], sources=[], warnings=["city_required"])


def run(ctx, skill, tools, store, *, lang, city, cities, member_id, session_cookie, revision=0):
    ctx.set_skill(skill)
    data = ctx.call_tool("aggregate_assets", lambda timeout: tools.aggregate_assets(
        city, cities, session_cookie, timeout=timeout), city=city)
    name = CITY_TITLES[city][lang]
    warnings = ["unknown_asset_type_ignored"] if data["ignoredTypes"] else []
    if data["empty"]:
        return RunOutput(answer=EMPTY[lang].format(city=name), sources=[SOURCE], warnings=warnings + ["empty"])
    type_title, count_title = COLUMNS[lang]
    rows = [{"assetType": key, "label": labels[lang], "count": data["totals"][key]} for key, labels in ASSET_TYPES.values()]
    table = {"columns": [{"key": "label", "title": type_title}, {"key": "count", "title": count_title}], "rows": rows}
    stored = {"city": city, "checkedAt": data["checkedAt"], "totals": data["totals"], "revision": revision}
    result_id = ctx.step("store_result", lambda: store.put(member_id, city, stored))
    return RunOutput(
        answer=ANSWER[lang].format(city=name, total=sum(data["totals"].values()), at=data["checkedAt"]),
        sources=[SOURCE], table=table, chart={"kind": "bar", "x": "label", "y": "count"},
        resultId=result_id, warnings=warnings)
