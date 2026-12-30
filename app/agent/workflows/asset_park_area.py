"""Deterministic workflow: show the surrounding area of one named park on the map.

The server finds the park by its (mostly Arabic) name in the city's park list, reads that park's ready-made buffer
polygon and hands it to the browser as one ``map.showGeoJson`` step. The radius is fixed inside the asset service
(by park classification); the user cannot ask for another one. No model is involved and the wording is plain code,
and it says the step is prepared: completion is reported by the browser's ACK.
"""

import json

from app.agent.runner import RunOutput
from app.tools.asset import buffer_radius
from app.tools.park_statistics import CITY_TITLES

ACTION_ID = "act-1"
MAX_GEOJSON_CHARS = 60_000  # inside the 64 KB response budget of a stored result
SOURCE = {"id": "asset-park-buffer", "title": {"ko": "자산 분석 공원 주변 영역", "en": "Asset Analysis park surrounding area",
                                               "ar": "المنطقة المحيطة بالحديقة في تحليل الأصول"}}
CITY_REQUIRED = {
    "ko": "공원을 찾을 도시를 한 곳만 알려 주세요. 예를 들어 ‘메디나 حديقة إدمان 주변 영역 보여줘’라고 입력해 주세요.",
    "en": "Tell me one city, Makkah or Madinah. For example, ‘Show the area around حديقة إدمان in Madinah’.",
    "ar": "حدّد مدينة واحدة، مكة أو المدينة المنورة. مثلاً: أظهر المنطقة المحيطة بحديقة إدمان في المدينة المنورة.",
}
NEEDS_NAME = {
    "ko": "주변 영역을 볼 공원 이름을 아랍어로 입력해 주세요. 공원 이름은 대부분 아랍어로만 등록되어 있습니다. 예: ‘메디나 حديقة إدمان 주변 영역 보여줘’",
    "en": "Type the park's name in Arabic; most parks are registered only in Arabic. For example: ‘Show the area around حديقة إدمان in Madinah’.",
    "ar": "اكتب اسم الحديقة بالعربية. مثلاً: أظهر المنطقة المحيطة بحديقة إدمان في المدينة المنورة.",
}
NOT_FOUND = {
    "ko": "{city}에서 ‘{query}’와 일치하는 공원을 찾지 못했습니다. 이름의 철자를 확인해 주세요.",
    "en": "No park in {city} matches ‘{query}’. Please check the spelling.",
    "ar": "لم يتم العثور على حديقة في {city} تطابق ‘{query}’. يرجى التحقق من الإملاء.",
}
AMBIGUOUS = {
    "ko": "{city}에서 ‘{query}’와 일치하는 공원이 {total}곳입니다. 이름을 더 구체적으로 입력해 주세요. 일부: {names}",
    "en": "{total} parks in {city} match ‘{query}’. Please type a more specific name. Some of them: {names}",
    "ar": "توجد {total} حديقة في {city} تطابق ‘{query}’. يرجى كتابة اسم أدق. بعضها: {names}",
}
NO_BUFFER = {
    "ko": "‘{name}’ 공원의 주변 영역 자료가 없습니다.",
    "en": "There is no surrounding-area data for the park ‘{name}’.",
    "ar": "لا توجد بيانات للمنطقة المحيطة بالحديقة ‘{name}’.",
}
PREPARED = {
    "ko": "{city} ‘{name}’ 공원의 주변 영역(공원 외곽에서 시스템에 고정된 반경 {radius}m)을 지도에 표시하는 단계를 준비했습니다. 반경은 바꿀 수 없습니다. 실행 결과는 완료된 뒤 알려 드립니다.",
    "en": "Prepared the step to show the surrounding area of ‘{name}’ in {city} on the map (a fixed {radius} m from the park's outline; the radius cannot be changed). I will report the result once it finishes.",
    "ar": "تم تجهيز خطوة عرض المنطقة المحيطة بالحديقة ‘{name}’ في {city} على الخريطة (نصف قطر ثابت {radius} م من حدود الحديقة ولا يمكن تغييره). سأبلغك بالنتيجة بعد اكتمالها.",
}


def message(table, lang, warning, **values):
    return RunOutput(answer=table[lang].format(**values), sources=[], warnings=[warning])


def run(ctx, skill, skills, tools, ledger, *, lang, city, query, tokens, cities, member_id, session_cookie):
    ctx.set_skill(skill)
    city_name = CITY_TITLES[city][lang]
    if not tokens:
        return message(NEEDS_NAME, lang, "park_name_required")
    found = ctx.call_tool("search_parks", lambda timeout: tools.search_parks(
        city, tokens, cities, session_cookie, timeout=timeout), city=city)
    if found["total"] == 0:
        return message(NOT_FOUND, lang, "park_not_found", city=city_name, query=query)
    if found["total"] > 1:
        names = " · ".join(name for _, name, _ in found["matches"])
        return message(AMBIGUOUS, lang, "park_ambiguous", city=city_name, query=query, total=found["total"], names=names)
    unq_id, name, classification = found["matches"][0]
    polygon = ctx.call_tool("park_buffer", lambda timeout: tools.park_buffer(
        city, unq_id, cities, session_cookie, timeout=timeout), city=city)
    if polygon is None:
        return message(NO_BUFFER, lang, "no_buffer", name=name)
    geojson = json.dumps(polygon, separators=(",", ":"))
    if len(geojson) > MAX_GEOJSON_CHARS:
        return message(NO_BUFFER, lang, "buffer_too_large", name=name)
    steps = [{"tool": "map.showGeoJson", "args": {"geojson": geojson, "name": name}}]
    skills.check_steps(skill, {"steps": steps})
    ledger.register(member_id, ctx.run_id, [ACTION_ID])
    return RunOutput(answer=PREPARED[lang].format(city=city_name, name=name, radius=buffer_radius(classification)),
                     sources=[SOURCE], actions=[{"id": ACTION_ID, "kind": "plan", "steps": steps}], warnings=[])
