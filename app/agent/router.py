"""Map the existing answer routes to Skills.

Routing itself stays in ``KnowledgeAnswer.handle`` (regex and semantic match, unchanged). The handler
reports the route it actually took through ``observe``; this module records it per request thread and
turns it into a Skill, so the response names the real owner even when a guidance rule overrides the
first guess. Choosing a Skill before running (needed for the new asset Skill) arrives with P3.
"""

from threading import local

from app.agent.runner import ToolNotAllowed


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
