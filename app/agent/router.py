"""Choose a Skill for each request.

Facility and building-licence questions are recognized here by word rules, and a question they miss can be given to the
local model (``chosen_request``). Every other question keeps its routing in ``KnowledgeAnswer.handle``
(regex and semantic match, unchanged), which reports the route it takes before doing any work; that route binds
the run to the Skill that owns it.
"""

import re

from app.agent.knowledge_answer import language, route_normalized, routing_text
from app.agent.map_planner import CITY_ALIASES, detect_cities, layer_cities
from app.agent.runner import RunOutput, ToolNotAllowed, strip_agent_fields
from app.agent.workflows import asset_aggregate, asset_followup, asset_park_area, asset_query, bvd_license, declared
from app.tools.asset import fold_arabic, park_tokens


def run_legacy(ctx, skills, plan, read_statistics=None):
    """Run the existing /plan flow as one step, bound to the Skill that owns its route before the answer is made.

    ``read_statistics(city, timeout)`` reads one park count; a city outside the session keeps the polite /plan answer.
    """
    from app.tools.park_statistics import ParkResult

    bound = []

    def bind(route):
        skill = skills.for_route(route)
        if skill is None:
            raise ToolNotAllowed
        ctx.set_skill(skill)
        bound.append(skill)

    def read_park_count(city):
        if city not in ctx.cities:
            return ParkResult("forbidden")
        return ctx.call_tool("park_statistics", lambda timeout: read_statistics(city, timeout), city=city)

    options = {} if read_statistics is None else {"read_park_count": read_park_count}
    result = ctx.step("plan", lambda: plan(on_route=bind, **options))
    if not bound:
        raise ToolNotAllowed
    skills.check_steps(bound[-1], result)
    return result


# A facility/asset noun is required: a bare "by type" also appears in layer, menu and table questions.
BREAKDOWN = re.compile(
    r"(?:시설|자산)\s*(?:유형|종류)\s*별|\b(?:facilit|asset)\w*[^.?!]{0,20}\bby (?:type|category)\b|"
    r"\bby (?:facility|asset) (?:type|category)\b|\bper (?:facility|asset) type\b|"
    r"(?:المنشآت|المرافق|الأصول) حسب")
AGGREGATE = re.compile(r"집계|통계|현황|건수|개수|몇\s*(?:개|건|곳)|\bcounts?\b|\btotals?\b|\bsummar\w*|\bbreakdown\b|\bstatistics?\b|إحصاء|إحصائيات|عدد")
# No tool has figures of another time or by district.
OTHER_TIME_OR_PLACE = (
    r"(?:구역|지역|동네?|구|연도|년도|월|주|분기)\s*(?:별|마다)|작년|재작년|지난\s*(?:해|달|주|분기)|올해|이번\s*[달주]|(?<!\d)(?:14|19|20)\d\d(?!\d)"
    r"|\b(?:by|per|each|every) (?:district|zone|area|region|neighbou?rhood|year|month|week)\b|\b(?:last|this|previous) (?:year|month|week)\b"
    r"|حسب (?:الحي|المنطق[ةه]|السن[ةه]|الشهر)|ال[أا]سبوع الماضي|العام الماضي|السن[ةه] الماضي[ةه]|هذا العام|هذه السن[ةه]")
OTHER_DIVISION = re.compile(OTHER_TIME_OR_PLACE)
# The statistics only count the facilities of today by type and municipality. These words ask for another figure, another
# time or another division, which must not get that count.
OTHER_FACILITY_FIGURES = re.compile(
    OTHER_TIME_OR_PLACE +
    r"|병상|침상|침대|학생|학급|교실|교사|교직원|의사|간호사|환자|직원(?!용)|의료진|인구|예산|인원|신도|방문객|방문자|이용객|이용자|면적|수용"
    r"|\b(?:beds?|students?|pupils?|classrooms?|teachers?|doctors?|nurses?|patients?|staff|employees?|visitors?|worshipp?ers?"
    r"|capacity|enrol?lments?|square|sizes?|surface|budgets?|population|areas? of)\b|(?<!the )(?<!this )(?<!selected )(?<!city )(?<!madinah )(?<!medina )(?<!makkah )(?<!mecca )\barea\b"
    r"|(?:^|\s)(?:و|ب|ل)?(?:ال|ل)?(?:سرير|[أا]سر[ةه]|طلاب|طلب[ةه]|طالب|فصول|معلم|[أا]طباء|طبيب|مرضى|ممرض|موظف|زوار|سكان|ميزاني|مصلين|مساح[ةه]|سع[ةه])")
# Places without figures that the map planner does not know. Not every place is listed.
OTHER_PLACE = re.compile(
    r"담맘|타이프|타부크|얀부|아브하|지잔|자잔|나지란|하일(?!라이트)|부라이다|알코바르|젯다|카티프|주바일|알울라"
    r"|\b(?:dammam|ta'?if|jiddah|qatif|jubail|al-?ula|tabuk|yanbu|abha|jazan|jizan|najran|hail|buraidah|khobar)\b"
    r"|الدمام|الطائف|تبوك|ينبع|[أا]بها|جازان|نجران|حائل|بريد[ةه]|جيزان|الخبر|القطيف|الجبيل|العلا")


def asked_cities(text, normalized):
    """The places a question names. One without figures counts too: otherwise the answer would be for the selected city."""
    return sorted(layer_cities(text)) + (["other"] if OTHER_PLACE.search(normalized) else [])


def asset_request(payload):
    """Recognize "facility counts by type" requests. Returns ``{"lang", "cities"}`` or ``None``.

    Needs a facility/asset noun plus an aggregate word, and the existing router must send the text to the map
    planner (not knowledge or API notices). Questions that match a database topic could still reach this path
    when they also name facilities by type; the phrase list is kept narrow for that reason.
    """
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256:
        return None
    normalized = routing_text(text)
    if (route_normalized(normalized) != "plan" or not BREAKDOWN.search(normalized) or not AGGREGATE.search(normalized)
            or OTHER_FACILITY_FIGURES.search(normalized)):
        return None
    return {"lang": language(text) or "ko", "cities": asked_cities(text, normalized)}


def run_unavailable(ctx, skills, intent):
    """A facility-count request arrived but this server cannot serve it: say so instead of guessing a map plan."""
    ctx.set_skill(skills.for_route("asset"))
    return asset_aggregate.not_configured(intent["lang"])


def run_asset(ctx, skills, tools, store, payload, intent, cities, member_id, session_cookie, revision=0):
    """Facility counts by type: validate like /plan, choose one city, then aggregate and store the table."""
    from app.agent.map_planner import parse_body
    from app.tools.park_statistics import CITY_TITLES

    state = ctx.step("validate", lambda: parse_body(strip_agent_fields(payload))[1])
    lang, named = intent["lang"], intent["cities"]
    city = named[0] if len(named) == 1 else (state["selectedCity"] if not named else None)
    if city not in CITY_TITLES:
        ctx.set_skill(skills.for_route("asset"))
        return asset_aggregate.city_required(lang)
    return asset_aggregate.run(ctx, skills.for_route("asset"), tools, store, lang=lang, city=city,
                               cities=cities, member_id=member_id, session_cookie=session_cookie, revision=revision)


TYPE_WORDS = {
    "school": re.compile(r"학교|school|مدرس|مدارس"), "hospital": re.compile(r"병원|hospital|مستشف"),
    "park": re.compile(r"공원|\bparks?\b|حديق|حدائق"), "mosque": re.compile(r"모스크|mosque|مسجد|مساجد"),
}
REFERENCE = re.compile(r"그\s*중|이\s*중|위\s*(?:표|결과|집계)?\s*중|\bamong (?:them|these|those)\b|\bof (?:them|these|those)\b|من بينها|من بين هذه")
ONLY = re.compile(r"만\b|만\s|\bonly\b|فقط")
DISPLAY = re.compile(r"표시|보여|보기|\bshow\b|\bdisplay\b|عرض|أظهر")


def followup_request(payload):
    """Recognize "only <facility type> among them" for a facility-count table. Returns ``{"lang", "type"}`` or ``None``."""
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256:
        return None
    normalized = routing_text(text)
    kinds = [kind for kind, pattern in TYPE_WORDS.items() if pattern.search(normalized)]
    if (route_normalized(normalized) != "plan" or len(kinds) != 1 or not REFERENCE.search(normalized)
            or not ONLY.search(normalized) or not DISPLAY.search(normalized)):
        return None
    return {"lang": language(text) or "ko", "type": kinds[0]}


def run_followup(ctx, skills, tools, store, ledger, payload, intent, context, cities, member_id, session_cookie):
    from app.agent.map_planner import parse_body

    _, state, catalog = ctx.step("validate", lambda: parse_body(strip_agent_fields(payload)))
    return asset_followup.run(ctx, skills.for_route("asset"), skills, tools, store, ledger, parsed=(state, catalog),
                              intent=intent, context=context, cities=cities, member_id=member_id,
                              session_cookie=session_cookie)


AREA = re.compile(r"주변|영향권|이용권|버퍼|\baround\b|\bsurrounding\b|\bbuffer\b|\bcatchment\b|حول|محيط")
ARABIC_RUN = re.compile(r"[\u0600-\u06ff][\u0600-\u06ff\s]*")
MAX_QUERY = 64
CITY_ARABIC_NAMES = tuple(name for names in CITY_ALIASES.values() for name in names if "\u0600" <= name[0] <= "\u06ff")


def park_area_request(payload):
    """Recognize "show the area around <park>" for one park. Returns ``{"lang", "cities", "query", "tokens"}`` or ``None``.

    The park is named in Arabic (most parks are registered only in Arabic); without a name the request is still
    recognized so the user is told what to type instead of getting a map plan guess.
    """
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256:
        return None
    normalized = routing_text(text)
    others = [kind for kind, pattern in TYPE_WORDS.items() if kind != "park" and pattern.search(normalized)]
    if (route_normalized(normalized) != "plan" or others or not TYPE_WORDS["park"].search(normalized)
            or not AREA.search(normalized) or not DISPLAY.search(normalized)):
        return None
    return _park_area_intent(text, normalized)


def _park_area_intent(text, normalized):
    rest = text
    for name in CITY_ARABIC_NAMES:
        rest = rest.replace(name, " ")
    runs = [run.strip() for run in ARABIC_RUN.findall(rest)]
    tokens = [token for run in runs for token in park_tokens(run)]
    query = " ".join(run for run in runs if park_tokens(run))[:MAX_QUERY]
    # A park can be named after another city, so the Arabic part does not count as a place without figures.
    places = set(asked_cities(ARABIC_RUN.sub(" ", text), ARABIC_RUN.sub(" ", normalized))) | set(detect_cities(text))
    return {"lang": language(text) or "ko", "cities": sorted(places), "query": query, "tokens": tokens[:8]}


def run_park_area(ctx, skills, tools, ledger, payload, intent, cities, member_id, session_cookie):
    """Park surrounding area: validate like /plan, choose one city, then find the park and read its buffer."""
    from app.agent.map_planner import parse_body
    from app.tools.park_statistics import CITY_TITLES

    state = ctx.step("validate", lambda: parse_body(strip_agent_fields(payload))[1])
    lang, named = intent["lang"], intent["cities"]
    city = named[0] if len(named) == 1 else (state["selectedCity"] if not named else None)
    if city not in CITY_TITLES:
        ctx.set_skill(skills.for_route("asset"))
        return RunOutput(answer=asset_park_area.CITY_REQUIRED[lang], sources=[], warnings=["city_required"])
    return asset_park_area.run(ctx, skills.for_route("asset"), skills, tools, ledger, lang=lang, city=city,
                               query=intent["query"], tokens=intent["tokens"], cities=cities, member_id=member_id,
                               session_cookie=session_cookie)


MUNICIPALITY_WORD = re.compile(r"지자체|municipalit|بلدي")
MUNICIPALITY = re.compile(r"지자체\s*별|\bby municipalit(?:y|ies)\b|\bper municipalit(?:y|ies)\b|حسب البلدية")


def query_request(payload):
    """Recognize "<facility type> counts per municipality". Returns ``{"lang", "type", "cities"}`` or ``None``."""
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256:
        return None
    normalized = routing_text(text)
    kinds = [kind for kind, pattern in TYPE_WORDS.items() if pattern.search(normalized)]
    if (route_normalized(normalized) != "plan" or len(kinds) != 1 or not MUNICIPALITY.search(normalized)
            or not AGGREGATE.search(normalized) or OTHER_FACILITY_FIGURES.search(normalized)):
        return None
    return {"lang": language(text) or "ko", "type": kinds[0], "cities": asked_cities(text, normalized)}


def run_query(ctx, skills, tools, store, payload, intent, cities, member_id, session_cookie, revision=0):
    """Per-municipality counts: validate like /plan, choose one city, then run the approved template."""
    from app.agent.map_planner import parse_body
    from app.tools.park_statistics import CITY_TITLES

    state = ctx.step("validate", lambda: parse_body(strip_agent_fields(payload))[1])
    lang, named = intent["lang"], intent["cities"]
    city = named[0] if len(named) == 1 else (state["selectedCity"] if not named else None)
    if city not in CITY_TITLES:
        ctx.set_skill(skills.for_route("asset"))
        return asset_aggregate.city_required(lang)
    return asset_query.run(ctx, skills.for_route("asset"), tools, store, lang=lang, city=city, kind=intent["type"],
                           cities=cities, member_id=member_id, session_cookie=session_cookie, revision=revision)


BUILDING = re.compile(r"건물|건축|빌딩|\bbuildings?\b|\bncbm\b|مبنى|مباني|البناء")
LICENSE = re.compile(r"허가|라이[선센]스|licen[cs]|\bpermits?\b|رخص|ترخيص|تراخيص")
LICENSE_FIGURES = re.compile(
    r"현황|통계|집계|비율|개수|숫자|(?:건물|건축물|빌딩)\s*수|몇\s*(?:채|개|동|곳|퍼센트|%)|얼마나"
    r"|\bstatus\b|\bstatistics?\b|\bcounts?\b|\bnumber of\b|\bhow many\b|\bsummary\b|\bpercent(?:age)?\b"
    r"|حالة|[إا]حصاء|[إا]حصائيات|عدد|نسبة|(?:^|\s)كم\s")
PURPOSE = re.compile(r"용도\s*별|목적\s*별|\bby (?:building )?(?:purpose|use)\b|\bby building type\b|حسب (?:الغرض|الاستخدام)")
# Any negation asks for the other group. A missed one would show the opposite figures, so the list is broad.
UNLINKED = re.compile(r"없|않|못|안\s*(?:된|되|받|한|나|난|났|떨어)|미\s*(?:인허가|허가|연결|등록|발급)|무허가"
                      r"|\bun(?:licen[cs]ed|permitted|linked)\b|\bwithout\b|\bno\b|\bnot\b|n['’]t\b|\black(?:s|ing)?\b|\bmissing\b"
                      r"|بدون|بلا|غير|ليس|لا\s|لم\s")
# Screens, meanings, freshness, data fields and layers belong to the planner, the cards or the database descriptions.
NOT_FIGURES = re.compile(
    r"뭐(?:야|예요|에요)|무엇|무슨\s*뜻|의미|어디서|어떻게\s*(?:보|봐|확인|찾|조회)|메뉴|항목|컬럼|필드|스키마|테이블|레이어"
    r"|열어|화면|사용법|실시간|갱신|언제|왜|불법"
    r"|\b(?:meaning|means?|define|definition|explain|where|why|when|how (?:do|can|should|to)|menu|columns?|fields?|schema"
    r"|layers?|open|go to|screen|page|real[- ]?time|live|updated?|illegal)\b"
    r"|كيف|أين|معنى|اشرح|حقول|أعمدة|طبقة|طبقات|افتح|شاشة|لماذا|متى|مخالف")
DEFINITION = re.compile(r"\bwhat (?:is|are)\b|\bما ه[يو]\b")
# Figures the API has under another meaning (licences issued) or not at all (a year, a district).
OTHER_LICENSE_FIGURES = re.compile(
    r"건수|몇\s*건|발급\s*(?:건|수|현황|통계)|유형\s*별|종류\s*별|(?:구역|지역|동|구|연도|년도|월)\s*별|작년|지난\s*(?:해|달)|올해"
    r"|(?<!\d)(?:14|19|20)\d\d(?!\d)|\bissued\b|\bby (?:license |permit )?type\b"
    r"|\b(?:how many|number of) (?:building )?(?:licen[cs]es|permits)\b|\b(?:licen[cs]e|permit) counts?\b"
    r"|\b(?:by|per) (?:district|zone|area|region|neighbou?rhood|year|month)\b|\b(?:last|this) (?:year|month)\b"
    r"|عدد (?:ال)?(?:رخص|تراخيص)|حسب (?:النوع|نوع|الحي|المنطقة|السنة|الشهر)|الصادرة")


def license_request(payload):
    """Recognize building-licence figures. Returns ``{"lang", "cities", "view"}`` or ``None``.

    These questions reach the planner, the knowledge cards or the database descriptions today, and none of those can
    give a number, so every route except the API notice is taken over. A question this figure would answer only in
    part or under another meaning is left alone.
    """
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256:
        return None
    normalized = routing_text(text)
    by_purpose = PURPOSE.search(normalized)
    if (not BUILDING.search(normalized) or not LICENSE.search(normalized)
            or not (by_purpose or LICENSE_FIGURES.search(normalized)) or NOT_FIGURES.search(normalized)
            or OTHER_LICENSE_FIGURES.search(normalized) or MUNICIPALITY.search(normalized) or route_normalized(normalized) == "api_notice"):
        return None
    cities = sorted(layer_cities(text))
    if not cities and DEFINITION.search(normalized):
        return None
    view = "summary" if not by_purpose else "unlinked" if UNLINKED.search(normalized) else "linked"
    # ``layer_cities`` also knows places without figures (Jeddah, Riyadh), so they are not answered with another city.
    return {"lang": language(text) or "ko", "cities": cities, "view": view}


# The code checks the division too: the model can overlook it.
DIVISION_WORDS = {"municipality": MUNICIPALITY_WORD, "building_purpose": PURPOSE}


def _declared_intent(tool, text, normalized, lang):
    """Refuse what a declared answer cannot give. Its own words (``choice.refuse``) come on top of the shared rules."""
    cities = asked_cities(text, normalized)
    # "By red zone" is not a division by zone.
    rest = tool.choice.words.sub(" ", fold_arabic(normalized))
    if (OTHER_DIVISION.search(rest) or NOT_FIGURES.search(normalized)
            or any(words.search(normalized) and group not in tool.choice.group_by for group, words in DIVISION_WORDS.items())
            or (tool.choice.refuse and tool.choice.refuse.search(fold_arabic(text)))
            or (not cities and DEFINITION.search(normalized))):
        return None
    return "declared", {"lang": lang, "cities": cities, "tool": tool}


def chosen_request(chooser, payload, subjects):
    """Ask the local model about a question the word rules missed. Returns ``(kind, intent)`` or ``None``.

    The model only names the tool and how the figures are divided. The facility type, the city and the licence group are
    read by the same code as for a recognized question. The exclusions of the word rules apply too, because the model can
    overlook a year, a district or a word that changes the figure. ``subjects`` are the tools whose subject the question
    names (``subject_tools``): only they may answer it.
    """
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256:
        return None
    normalized = routing_text(text)
    path = route_normalized(normalized)
    # "Among them" needs the earlier result, which the model does not see.
    if path == "api_notice" or REFERENCE.search(normalized):
        return None
    choice = chooser.choose(text, subjects)
    if choice is None:
        return None
    declaration, group = choice
    tool, lang = declaration.name, language(text) or "ko"
    if declaration.answer is not None:
        return _declared_intent(declaration, text, normalized, lang)
    if tool == "building_license_status":
        cities = sorted(layer_cities(text))
        if (OTHER_LICENSE_FIGURES.search(normalized) or NOT_FIGURES.search(normalized)
                or MUNICIPALITY_WORD.search(normalized) or (not cities and DEFINITION.search(normalized))):
            return None
        view = "summary" if group == "none" else "unlinked" if UNLINKED.search(normalized) else "linked"
        return "license", {"lang": lang, "cities": cities, "view": view}
    if OTHER_FACILITY_FIGURES.search(normalized):
        return None
    kinds = [kind for kind, pattern in TYPE_WORDS.items() if pattern.search(normalized)]
    if tool == "aggregate_assets" and not MUNICIPALITY_WORD.search(normalized):
        return "asset", {"lang": lang, "cities": asked_cities(text, normalized)}
    if tool == "query_assets" and len(kinds) == 1:
        return "query", {"lang": lang, "type": kinds[0], "cities": asked_cities(text, normalized)}
    if tool == "search_parks" and path == "plan" and kinds == ["park"]:  # it draws on the map, so only for a command
        return "area", _park_area_intent(text, normalized)
    return None  # the existing path answers the number of parks


def asked_subjects(tools, payload):
    """The declared tools whose subject the question names. The word rules do not know them, so they must not answer it."""
    return tools.subjects(payload.get("text")) if tools is not None and isinstance(payload, dict) else frozenset()


def recognized_tool(tools, text):
    """The tool that the word rules of /agent/run pick for ``text``, or ``None`` when the model or the planner decides."""
    payload = {"text": text}
    if asked_subjects(tools, payload):
        return None
    if query_request(payload):
        return "query_assets"
    if asset_request(payload):
        return "aggregate_assets"
    if park_area_request(payload):
        return "search_parks"
    if tools is not None and tools.enabled("bvd") and license_request(payload):
        return "building_license_status"
    return None


def run_chosen(ctx, skills, tools, store, ledger, payload, chooser, otherwise, *, cities, license_cities, member_id,
               session_cookie, revision):
    """Let the model choose, then run the same workflow as for a recognized question, or ``otherwise(ctx)``."""
    kind, intent = ctx.step("choose", lambda: chosen_request(chooser, payload, asked_subjects(tools, payload))) or (None, None)
    if kind == "declared":
        return run_declared(ctx, skills, tools, payload, intent, cities, session_cookie)
    if kind == "license":
        ctx.cities = license_cities  # this menu has its own city right
        return run_license(ctx, skills, tools, store, payload, intent, cities, member_id, session_cookie)
    if kind == "asset":
        return run_asset(ctx, skills, tools, store, payload, intent, cities, member_id, session_cookie, revision)
    if kind == "query":
        return run_query(ctx, skills, tools, store, payload, intent, cities, member_id, session_cookie, revision)
    if kind == "area" and ledger is not None:
        return run_park_area(ctx, skills, tools, ledger, payload, intent, cities, member_id, session_cookie)
    return otherwise(ctx)


def run_declared(ctx, skills, tools, payload, intent, cities, session_cookie):
    """A tool with a declared answer: validate like /plan, choose the one city the question names, then read it."""
    from app.agent.map_planner import parse_body
    from app.tools.park_statistics import CITY_TITLES

    lang, named, tool = intent["lang"], intent["cities"], intent["tool"]
    ctx.step("validate", lambda: parse_body(strip_agent_fields(payload)))
    skill = skills.for_tool(tool.name)
    if skill is None:
        raise ToolNotAllowed
    city = named[0] if len(named) == 1 else None
    if city not in CITY_TITLES:
        ctx.set_skill(skill)
        return declared.city_required(lang)
    ctx.cities = tools.cities(tool.name, cities)  # the menu of the app that owns the tool
    return declared.run(ctx, skill, tools, tool, lang=lang, city=city, cities=cities, session_cookie=session_cookie)


def run_license(ctx, skills, tools, store, payload, intent, cities, member_id, session_cookie):
    """Building licence status: validate like /plan, choose one city, then read it.

    The city selected in Asset Analysis is not used: it belongs to another screen, and falling back to it would answer a
    question about an unknown place with the figures of that city.
    """
    from app.agent.map_planner import parse_body
    from app.tools.park_statistics import CITY_TITLES

    lang, named = intent["lang"], intent["cities"]
    ctx.step("validate", lambda: parse_body(strip_agent_fields(payload)))
    city = named[0] if len(named) == 1 else None
    if city not in CITY_TITLES:
        ctx.set_skill(skills.for_route("bvd"))
        return bvd_license.city_required(lang)
    return bvd_license.run(ctx, skills.for_route("bvd"), tools, store, lang=lang, city=city, view=intent["view"],
                           cities=cities, member_id=member_id, session_cookie=session_cookie)


NCBM = re.compile(r"\bncbm(?![a-z0-9])", re.IGNORECASE)
SCREEN = re.compile(r"화면|대시보드|\bscreen\b|\bdashboard\b|شاشة|لوحة")
OPEN = re.compile(r"열어|열기|띄워|보고\s*싶|볼래|\bopen\b|\bview\b|\bsee\b|افتح|فتح|[أا]رني")
# "in NCBM", "on the dashboard": without it, a sentence with figure words asks for the figures again.
IN_NCBM = re.compile(r"ncbm\s*(?:에서|에|으로|로)|화면|대시보드|\b(?:in|on) (?:the )?ncbm\b|\bscreen\b|\bdashboard\b|(?:في|على)\s+ncbm|شاشة|لوحة")
# The whole sentence must consist of these words. Another place, a second command, a negation or a complaint leaves a
# word over, and the planner gets the request. A list of forbidden words could never be complete.
SCREEN_WORD = re.compile(
    r"(?:ncbm|그|이|이거|그거|이것|그것|방금|아까|위|결과|도시|건물|건축물|인허가|허가|현황|통계|자료|내용|숫자|화면|대시보드)*"
    r"(?:을|를|은|는|이|가|의|에|에서|으로|로|도)?"
    r"|(?:보여|열어|띄워|표시해)?(?:줘|줘요|주세요|줄래|줄래요|줄|주실래요|주시겠어요)?|열기|보기|보고|볼래|볼래요|싶어|싶어요|싶습니다|수|있어|있어요|있나요|좀|다시|바로|이제"
    r"|show|display|open|view|see|it|this|that|them|these|those|the|results?|in|on|to|me|please|can|could|would|you|i|i'd|like|want"
    r"|now|again|screen|dashboard|buildings?|licen[cs]es?|licen[cs]ing|permits?|status|statistics|figures|data|of|for|'s"
    r"|افتح|فتح|اعرض|اعرضها|اعرضه|[أا]ظهر|[أا]ظهرها|عرض|[أا]رني|هل|يمكنك|من|فضلك|لي|ذلك|هذا|هذه|النتيجة|النتائج|في|على|شاشة|لوحة"
    r"|حالة|رخص|رخصة|المباني|مباني|البناء|[إا]حصاءات|[إا]حصائيات|بيانات")


def license_screen_request(payload, context, store, member_id, cities):
    """Recognize "show it in NCBM" after a building-licence answer. Returns ``{"lang", "city"}`` or ``None``.

    The city comes from the stored result, never from the sentence. Without such a result, or when the sentence names
    another place, the request stays with the planner, which can open NCBM without choosing a city.
    """
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256 or context["previousResultId"] is None:
        return None
    normalized = routing_text(text)
    named = NCBM.search(normalized) or (LICENSE.search(normalized) and SCREEN.search(normalized))
    # A polite question ("열어 줄래?") has the knowledge route; asking how to open it leaves "how" over below.
    if (route_normalized(normalized) == "api_notice" or not named or not (OPEN.search(normalized) or DISPLAY.search(normalized))
            or (LICENSE_FIGURES.search(normalized) and not IN_NCBM.search(normalized))):
        return None
    previous = store.get(member_id, context["previousResultId"], cities)
    if previous is None or previous.get("kind") != bvd_license.RESULT_KIND:
        return None
    rest = normalized.replace("’", "'")
    for name in sorted(CITY_ALIASES[previous["city"]], key=len, reverse=True):
        rest = rest.replace(routing_text(name), " ")
    if not all(SCREEN_WORD.fullmatch(word) for word in re.findall(r"[\w']+", rest)):
        return None
    # The Latin name alone would make a short Korean or Arabic request look English.
    return {"lang": language(NCBM.sub(" ", text)) or "ko", "city": previous["city"]}


def run_license_screen(ctx, skills, ledger, payload, intent, member_id):
    from app.agent.map_planner import parse_body

    catalog = ctx.step("validate", lambda: parse_body(strip_agent_fields(payload)))[2]
    return bvd_license.open_screen(ctx, skills.for_route("bvd"), skills, ledger, lang=intent["lang"], city=intent["city"],
                                   services=catalog["services"], member_id=member_id)
