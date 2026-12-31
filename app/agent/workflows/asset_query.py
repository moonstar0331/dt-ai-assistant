"""Deterministic workflow: one facility type per municipality, with the declared ``query_assets`` tool."""

from app.agent.runner import RunOutput
from app.agent.workflows.asset_aggregate import SOURCE
from app.agent.workflows.asset_followup import TYPE_LABELS
from app.tools.park_statistics import CITY_TITLES

LIMIT = 10
HEADERS = {"ko": ("지자체", "건수"), "en": ("Municipality", "Count"), "ar": ("البلدية", "العدد")}
UNSPECIFIED = {"ko": "(지자체 미지정)", "en": "(No municipality)", "ar": "(بلا بلدية)"}
ANSWER = {
    "ko": "{city}의 {type} 지자체별 건수입니다(상위 {shown}곳{more}, {type} 합계 {total:,}건).{most} 자산 분석 통계 행의 합계이며 {planned}고유 시설 수와 다를 수 있습니다. 조회 시각은 {at}입니다.",
    "en": "{type} counts by municipality for {city} (top {shown}{more}; {type} total {total:,}).{most} These sum Asset Analysis statistics rows{planned} and can differ from the number of distinct facilities. Retrieved at {at}.",
    "ar": "عدد {type} حسب البلدية في {city} (أعلى {shown}{more}؛ مجموع {type} {total:,}).{most} هذا مجموع صفوف إحصاءات تحليل الأصول {planned}وقد يختلف عن عدد المنشآت الفريدة. وقت الاستعلام {at}.",
}
MOST = {"ko": " {scope}가장 많은 지자체는 {names}({each}{count:,}건)입니다.", "en": " {scope}he most are in {names} ({count:,}{each}).",
        "ar": " {scope}العدد الأكبر في {names} ({count:,}{each})."}
NAMED_ONLY = {"ko": "이름이 확인된 지자체 중 ", "en": "Among named municipalities, t", "ar": "من بين البلديات المعروفة الاسم، "}
EACH = {"ko": "각 ", "en": " each", "ar": " لكل منها"}
PLANNED = {"ko": "계획 공원을 포함할 수 있고 ", "en": ", may include planned parks", "ar": "وقد يشمل الحدائق المخططة "}
MAX_TIED = 3
MORE = {"ko": ", 나머지는 생략", "en": ", the rest omitted", "ar": "، مع حذف الباقي"}
EMPTY = {"ko": "{city}에서 {type} 통계 자료가 없습니다.", "en": "Asset Analysis returned no {type} statistics for {city}.",
         "ar": "لم يرجع تحليل الأصول إحصاءات {type} في {city}."}


def _most(groups, lang):
    """Name the municipality with the most, which the table alone leaves to the reader.

    Nothing is named after a long tie, or when two rows share a name: their sum could change the order.
    """
    named = [(group, count) for group, count in groups if group and count]
    names = [group for group, count in named if count == named[0][1]]
    if not 0 < len(names) <= MAX_TIED or len({group for group, _ in named}) < len(named):
        return ""
    scope = NAMED_ONLY[lang] if not groups[0][0] else "T" if lang == "en" else ""
    return MOST[lang].format(scope=scope, names=("، " if lang == "ar" else ", ").join(names), count=named[0][1],
                             each=EACH[lang] if len(names) > 1 else "")


def run(ctx, skill, tools, store, *, lang, city, kind, cities, member_id, session_cookie, revision=0):
    ctx.set_skill(skill)
    data = tools.call(ctx, "query_assets", {"city": city, "assetType": kind, "limit": LIMIT}, cities, session_cookie)
    name, type_name = CITY_TITLES[city][lang], TYPE_LABELS[kind][lang]
    warnings = ["unknown_asset_type_ignored"] if data["ignoredTypes"] else []
    if not data["groups"]:
        return RunOutput(answer=EMPTY[lang].format(city=name, type=type_name), sources=[SOURCE], warnings=warnings + ["empty"])
    header, count_header = HEADERS[lang]
    rows = [{"assetType": kind, "label": group or UNSPECIFIED[lang], "count": count} for group, count in data["groups"]]
    stored = {"city": city, "checkedAt": data["checkedAt"], "totals": data["totals"], "revision": revision}
    result_id = ctx.step("store_result", lambda: store.put(member_id, city, stored))
    if data["truncated"]:
        warnings.append("truncated")
    return RunOutput(
        answer=ANSWER[lang].format(city=name, type=type_name, shown=len(rows), more=MORE[lang] if data["truncated"] else "",
                                   total=data["totals"][kind], at=data["checkedAt"], most=_most(data["groups"], lang),
                                   planned=PLANNED[lang] if kind == "park" else ""),
        sources=[SOURCE],
        table={"columns": [{"key": "label", "title": header}, {"key": "count", "title": count_header}], "rows": rows},
        chart={"kind": "bar", "x": "label", "y": "count"}, resultId=result_id, warnings=warnings)
