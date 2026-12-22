"""Map the existing answer routes to Skills.

Routing itself stays in ``KnowledgeAnswer.handle`` (regex and semantic match, unchanged). The handler
reports the route it actually took through ``observe``; this module records it per request thread and
turns it into a Skill, so the response names the real owner even when a guidance rule overrides the
first guess. Choosing a Skill before running (needed for the new asset Skill) arrives with P3.
"""

import re
from threading import local

from app.agent.knowledge_answer import language, route_normalized, routing_text
from app.agent.map_planner import detect_cities
from app.agent.runner import ToolNotAllowed, strip_agent_fields
from app.agent.workflows import asset_aggregate, asset_followup, asset_query


class RouteRecorder:
    def __init__(self):
        self._local = local()

    def observe(self, trace):
        self._local.route = trace.get("route")

    def take(self):
        route = getattr(self._local, "route", None)
        self._local.route = None
        return route


def run_legacy(ctx, skills, recorder, call):
    """Run the existing /plan flow as one step, then bind the run to the Skill that owns its route."""
    recorder.take()
    result = ctx.step("plan", call)
    skill = skills.for_route(recorder.take())
    if skill is None:
        raise ToolNotAllowed
    ctx.set_skill(skill)
    skills.check_steps(skill, result)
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
