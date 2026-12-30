"""Choose a Skill for each request.

Facility questions are recognized here. Every other question keeps its routing in ``KnowledgeAnswer.handle``
(regex and semantic match, unchanged), which reports the route it takes before doing any work; that route binds
the run to the Skill that owns it.
"""

import re

from app.agent.knowledge_answer import language, route_normalized, routing_text
from app.agent.map_planner import CITY_ALIASES, detect_cities
from app.agent.runner import RunOutput, ToolNotAllowed, strip_agent_fields
from app.agent.workflows import asset_aggregate, asset_followup, asset_park_area, asset_query
from app.tools.asset import park_tokens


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
    if route_normalized(normalized) != "plan" or not BREAKDOWN.search(normalized) or not AGGREGATE.search(normalized):
        return None
    return {"lang": language(text) or "ko", "cities": detect_cities(text)}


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
    rest = text
    for name in CITY_ARABIC_NAMES:
        rest = rest.replace(name, " ")
    runs = [run.strip() for run in ARABIC_RUN.findall(rest)]
    tokens = [token for run in runs for token in park_tokens(run)]
    query = " ".join(run for run in runs if park_tokens(run))[:MAX_QUERY]
    return {"lang": language(text) or "ko", "cities": detect_cities(text), "query": query, "tokens": tokens[:8]}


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


MUNICIPALITY = re.compile(r"지자체\s*별|\bby municipalit(?:y|ies)\b|\bper municipalit(?:y|ies)\b|حسب البلدية")


def query_request(payload):
    """Recognize "<facility type> counts per municipality". Returns ``{"lang", "type", "cities"}`` or ``None``."""
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 256:
        return None
    normalized = routing_text(text)
    kinds = [kind for kind, pattern in TYPE_WORDS.items() if pattern.search(normalized)]
    if (route_normalized(normalized) != "plan" or len(kinds) != 1 or not MUNICIPALITY.search(normalized)
            or not AGGREGATE.search(normalized)):
        return None
    return {"lang": language(text) or "ko", "type": kinds[0], "cities": detect_cities(text)}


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
