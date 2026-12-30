"""Deterministic workflow: "only the schools among them" after a facility-count table.

The follow-up reads the stored result (never the sentence) for the city, re-reads the statistics when the
client's map revision differs from the one the result was made at, and returns map actions in the existing
plan-step format. The wording says the steps are prepared; completion is reported by the browser's ACK.
"""

from app.agent.runner import RunOutput
from app.agent.workflows.asset_aggregate import SOURCE
from app.tools.asset import ASSET_TYPES
from app.tools.park_statistics import CITY_TITLES

ACTION_ID = "act-1"
TYPE_LABELS = {key: labels for key, labels in ASSET_TYPES.values()}
PREPARED = {
    "ko": "{city}의 {type} {count:,}건을 지도에 표시하는 단계를 준비했습니다. 실행 결과는 완료된 뒤 알려 드립니다.",
    "en": "Prepared the steps to show {count:,} {type} in {city} on the map. I will report the result once they finish.",
    "ar": "تم تجهيز خطوات عرض {count:,} من {type} في {city} على الخريطة. سأبلغك بالنتيجة بعد اكتمالها.",
}
NO_PREVIOUS = {
    "ko": "먼저 시설 유형별 집계를 요청해 주세요. 예를 들어 ‘메디나 시설 유형별로 집계해 줘’라고 입력해 주세요.",
    "en": "Ask for the facility counts by type first, for example ‘Count facilities by type in Madinah’.",
    "ar": "اطلب أولاً إحصاء المنشآت حسب النوع، مثلاً: إحصاء المنشآت حسب النوع في المدينة المنورة.",
}
EXPIRED = {
    "ko": "이전 집계 결과를 찾을 수 없거나 만료되었습니다. 다시 집계해 주세요.",
    "en": "The earlier counts were not found or have expired. Please run the count again.",
    "ar": "لم يتم العثور على الإحصاء السابق أو انتهت صلاحيته. يرجى إعادة الإحصاء.",
}
ZERO = {
    "ko": "{city}에는 {type} 자료가 0건이라 표시할 항목이 없습니다.",
    "en": "There are 0 {type} records in {city}, so there is nothing to show.",
    "ar": "لا توجد سجلات {type} في {city}، لذلك لا يوجد ما يمكن عرضه.",
}
NO_SERVICE = {
    "ko": "자산 분석 서비스를 열 수 없어 지도에 표시할 수 없습니다.",
    "en": "Asset Analysis is not available, so I cannot show this on the map.",
    "ar": "خدمة تحليل الأصول غير متاحة، لذلك لا يمكن العرض على الخريطة.",
}


def message(table, lang, **values):
    return RunOutput(answer=table[lang].format(**values), sources=[], warnings=[])


def run(ctx, skill, skills, tools, store, ledger, *, parsed, intent, context, cities, member_id, session_cookie):
    from app.agent.map_planner import ASSET_NAMES
    from app.tools.registry import normalize

    ctx.set_skill(skill)
    lang, kind = intent["lang"], intent["type"]
    state, catalog = parsed
    previous_id = context["previousResultId"]
    if previous_id is None:
        out = message(NO_PREVIOUS, lang)
        out["warnings"] = ["no_previous_result"]
        return out
    previous = store.get(member_id, previous_id, cities)
    if previous is not None and "totals" not in previous:
        # The last table was about something else (building licences), so "among them" has no facilities to refer to.
        out = message(NO_PREVIOUS, lang)
        out["warnings"] = ["no_previous_result"]
        return out
    if previous is None:
        out = message(EXPIRED, lang)
        out["warnings"] = ["result_expired"]
        return out
    city, totals, result_id, warnings = previous["city"], previous["totals"], previous_id, []
    if previous.get("revision") != context["revision"]:
        # The map changed since the table was made: read the statistics again instead of trusting the old table.
        data = ctx.call_tool("aggregate_assets", lambda timeout: tools.aggregate_assets(
            city, cities, session_cookie, timeout=timeout), city=city)
        totals = data["totals"]
        result_id = ctx.step("store_result", lambda: store.put(
            member_id, city, {"city": city, "checkedAt": data["checkedAt"], "totals": totals,
                              "revision": context["revision"]}))
        warnings.append("refreshed")
    name, type_name, count = CITY_TITLES[city][lang], TYPE_LABELS[kind][lang], totals[kind]
    if count == 0:
        out = message(ZERO, lang, city=name, type=type_name)
        out.update(resultId=result_id, warnings=warnings + ["empty_type"])
        return out
    steps = []
    asset_key = next((item["key"] for item in catalog["services"]
                      if any(normalize(label) in ASSET_NAMES for label in item["names"])), None)
    if not state["assetServiceOpen"]:
        if asset_key is None:
            out = message(NO_SERVICE, lang)
            out["warnings"] = warnings + ["asset_service_missing"]
            return out
        steps.append({"tool": "service.open", "args": {"service": asset_key}})
    if not state["assetServiceOpen"] or state["selectedCity"] != city:
        steps.append({"tool": "asset.selectCity", "args": {"amana": city}})
    steps.append({"tool": "asset.setFacilityType", "args": {"assetType": kind}})
    skills.check_steps(skill, {"steps": steps})
    ledger.register(member_id, ctx.run_id, [ACTION_ID])
    return RunOutput(answer=PREPARED[lang].format(city=name, type=type_name, count=count), sources=[SOURCE],
                     resultId=result_id, actions=[{"id": ACTION_ID, "kind": "plan", "steps": steps}], warnings=warnings)
