"""Deterministic workflows: building licence status of one city, and the NCBM screen of that city as a follow-up.

No model is involved. "Unlinked" means that no licence record was matched to the building's location, so the
wording never calls such a building illegal.
"""

from app.agent.runner import RunOutput
from app.tools.bvd import top_purposes
from app.tools.park_statistics import CITY_TITLES
from app.tools.registry import normalize

SOURCE = {"id": "ncbm-license-statistics", "title": {"ko": "NCBM 건물 인허가 통계", "en": "NCBM building license statistics",
                                                     "ar": "إحصاءات رخص المباني في NCBM"}}
COLUMNS = {"ko": ("구분", "건물 수"), "en": ("Status", "Buildings"), "ar": ("الحالة", "عدد المباني")}
PURPOSE_COLUMN = {"ko": "건물 용도", "en": "Building purpose", "ar": "الغرض من المبنى"}
LABELS = {
    "total": {"ko": "전체 건물", "en": "All buildings", "ar": "جميع المباني"},
    "linked": {"ko": "인허가 연결", "en": "License linked", "ar": "مرتبط برخصة"},
    "unlinked": {"ko": "인허가 미연결", "en": "No license linked", "ar": "غير مرتبط برخصة"},
}
ANSWER = {
    "ko": "{city}의 건물 {total:,}채 중 인허가 자료가 연결된 건물은 {linked:,}채, 연결되지 않은 건물은 {unlinked:,}채입니다.",
    "en": "Of {total:,} buildings in {city}, {linked:,} have a linked license record and {unlinked:,} do not.",
    "ar": "من أصل {total:,} مبنى في {city}، يوجد {linked:,} مبنى مرتبط بسجل رخصة و{unlinked:,} مبنى غير مرتبط.",
}
PURPOSE_ANSWER = {
    "linked": {
        "ko": "{city}에서 인허가 자료가 연결된 건물 {count:,}채의 용도별 수입니다. 연결되지 않은 건물은 ‘인허가 없는 건물을 용도별로’라고 물어보세요.",
        "en": "Buildings with a linked license record in {city} by purpose ({count:,} in total). Ask for ‘unlicensed buildings by purpose’ to see the others.",
        "ar": "المباني المرتبطة بسجل رخصة في {city} حسب الغرض (المجموع {count:,}). لعرض المباني الأخرى اسأل عن ‘المباني بدون رخصة حسب الغرض’.",
    },
    "unlinked": {
        "ko": "{city}에서 인허가 자료가 연결되지 않은 건물 {count:,}채의 용도별 수입니다.",
        "en": "Buildings without a linked license record in {city} by purpose ({count:,} in total).",
        "ar": "المباني غير المرتبطة بسجل رخصة في {city} حسب الغرض (المجموع {count:,}).",
    },
}
UNLINKED_NOTE = {
    "ko": "미연결은 건물 위치에 맞는 인허가 자료를 찾지 못했다는 뜻이며 불법 건물이라는 뜻이 아닙니다.",
    "en": "Not linked means no license record matched the building's location. It does not mean the building is illegal.",
    "ar": "عدم الارتباط يعني أنه لم يُعثر على سجل رخصة مطابق لموقع المبنى، ولا يعني أن المبنى مخالف.",
}
BASIS = {
    True: {"ko": "정착지(Informal Settlements)를 뺀 건물 수입니다.", "en": "Informal settlements are excluded.",
           "ar": "لا تشمل الأرقام المستوطنات العشوائية."},
    False: {"ko": "정착지(Informal Settlements)를 포함한 건물 수입니다.", "en": "Informal settlements are included.",
            "ar": "تشمل الأرقام المستوطنات العشوائية."},
}
AS_OF = {
    "ko": "실시간 값이 아니라 NCBM이 {at}에 집계한 결과입니다.",
    "en": "This is not live data: NCBM calculated it at {at}.",
    "ar": "هذه ليست بيانات مباشرة، بل نتيجة حسبها NCBM في {at}.",
}
AS_OF_UNKNOWN = {
    "ko": "실시간 값이 아니라 NCBM의 마지막 집계 결과이며, 집계 시각은 확인되지 않았습니다.",
    "en": "This is not live data but the last NCBM calculation, whose time is not available.",
    "ar": "هذه ليست بيانات مباشرة بل آخر نتيجة حسبها NCBM، ووقت الحساب غير متاح.",
}
UNSPECIFIED = {"ko": "(용도 미지정)", "en": "(No purpose)", "ar": "(بلا غرض)"}
REST = {"ko": "그 외 용도 합계", "en": "All other purposes", "ar": "مجموع الأغراض الأخرى"}
EMPTY = {"ko": "{city}에서 조회된 건물 인허가 통계 자료가 없습니다.", "en": "NCBM returned no building license statistics for {city}.",
         "ar": "لم يرجع NCBM إحصاءات رخص المباني في {city}."}
CITY_REQUIRED = {
    "ko": "건물 인허가 현황은 메카와 메디나 중 한 도시씩 볼 수 있습니다. 예를 들어 ‘메디나 건물 인허가 현황 알려줘’라고 입력해 주세요.",
    "en": "Building license status covers one city at a time, Makkah or Madinah. For example, ‘Building license status in Madinah’.",
    "ar": "تتوفر حالة رخص المباني لمدينة واحدة في كل مرة، مكة أو المدينة المنورة. مثلاً: حالة رخص المباني في المدينة المنورة.",
}

ACTION_ID = "act-1"
RESULT_KIND = "building-license"
PREPARED = {
    "ko": "{city}의 NCBM 대시보드를 여는 단계를 준비했습니다. 실행 결과는 완료된 뒤 알려 드립니다.",
    "en": "Prepared the steps to open the NCBM dashboard for {city}. I will report the result once they finish.",
    "ar": "تم تجهيز خطوات فتح لوحة NCBM في {city}. سأبلغك بالنتيجة بعد اكتمالها.",
}
NO_SERVICE = {
    "ko": "사용할 수 있는 메뉴에서 NCBM을 찾지 못해 화면을 열 수 없습니다.",
    "en": "NCBM is not among your available services, so I cannot open the screen.",
    "ar": "لا توجد خدمة NCBM ضمن الخدمات المتاحة لك، لذلك لا يمكن فتح الشاشة.",
}
SEVERAL_SERVICES = {
    "ko": "NCBM이라는 메뉴가 여러 개라 어느 것을 열지 정할 수 없습니다. 메뉴에서 직접 열어 주세요.",
    "en": "Several of your services are named NCBM, so I cannot tell which one to open. Please open it from the menu.",
    "ar": "توجد أكثر من خدمة باسم NCBM، لذلك لا يمكنني تحديد أيها أفتح. يرجى فتحها من القائمة.",
}


def city_required(lang):
    return RunOutput(answer=CITY_REQUIRED[lang], sources=[], warnings=["city_required"])


def run(ctx, skill, tools, store, *, lang, city, view, cities, member_id, session_cookie):
    """``view`` is ``"summary"``, or the figure to split by purpose: ``"linked"`` or ``"unlinked"``."""
    ctx.set_skill(skill)
    data = ctx.call_tool("building_license_status", lambda timeout: tools.building_license_status(
        city, cities, session_cookie, timeout=timeout), city=city)
    name, counts = CITY_TITLES[city][lang], data["counts"]
    if counts is None or (view != "summary" and not data["purposes"]):
        return RunOutput(answer=EMPTY[lang].format(city=name), sources=[SOURCE], warnings=["empty"])
    label_title, count_title = COLUMNS[lang]
    if view == "summary":
        answer = [ANSWER[lang].format(city=name, **counts), UNLINKED_NOTE[lang]]
        rows = [{"assetType": key, "label": LABELS[key][lang], "count": counts[key]} for key in LABELS]
    else:
        label_title = PURPOSE_COLUMN[lang]
        top, rest = top_purposes(data["purposes"], view)
        rows = [{"assetType": view, "label": label or UNSPECIFIED[lang], "count": count} for label, count in top]
        if rest is not None:
            rows.append({"assetType": view, "label": REST[lang], "count": rest})
        answer = [PURPOSE_ANSWER[view][lang].format(city=name, count=sum(row["count"] for row in rows))]
        if view == "unlinked":
            answer.append(UNLINKED_NOTE[lang])
    answer.append(BASIS[data["settlementsExcluded"]][lang])
    answer.append(AS_OF[lang].format(at=data["asOf"]) if data["asOf"] else AS_OF_UNKNOWN[lang])
    # Only the city is kept: a follow-up opens the screen, which reads its own figures.
    result_id = ctx.step("store_result", lambda: store.put(member_id, city, {"kind": RESULT_KIND, "city": city}))
    return RunOutput(
        answer=" ".join(answer), sources=[SOURCE], resultId=result_id,
        table={"columns": [{"key": "label", "title": label_title}, {"key": "count", "title": count_title}], "rows": rows},
        chart={"kind": "bar", "x": "label", "y": "count"}, warnings=[] if data["asOf"] else ["as_of_unknown"])


def open_screen(ctx, skill, skills, ledger, *, lang, city, services, member_id):
    """Prepare "open NCBM, then its dashboard for ``city``". The browser runs the steps and reports the result."""
    ctx.set_skill(skill)
    keys = [item["key"] for item in services if any("ncbm" in normalize(label) for label in item["names"])]
    if not keys:
        return RunOutput(answer=NO_SERVICE[lang], sources=[], warnings=["ncbm_service_missing"])
    if len(keys) > 1:
        return RunOutput(answer=SEVERAL_SERVICES[lang], sources=[], warnings=["ncbm_service_ambiguous"])
    steps = [{"tool": "service.open", "args": {"service": keys[0]}}, {"tool": "ncbm.selectCity", "args": {"amana": city}}]
    skills.check_steps(skill, {"steps": steps})
    ledger.register(member_id, ctx.run_id, [ACTION_ID])
    return RunOutput(answer=PREPARED[lang].format(city=CITY_TITLES[city][lang]), sources=[],
                     actions=[{"id": ACTION_ID, "kind": "plan", "steps": steps}])
