"""Run one agent request with step limits, a deadline, cancellation and a sentence-free trace.

A handler receives a ``RunContext`` and performs its work through ``ctx.step`` so every unit of work is counted,
timed and cancellable. ``ctx.call_tool`` is the one gate for server tools: the Skill must declare the tool, a
data tool needs a city the session may read, and the tool is told how much time is left. The trace keeps
step names, durations and error types only: never user text, coordinates or model output (D6).
"""

from collections import deque
from dataclasses import dataclass, field
from secrets import token_hex
import sys
from threading import Event, Lock
from time import monotonic, time

QUEUED, RUNNING, SUCCEEDED, PARTIAL, FAILED, CANCELED = (
    "QUEUED", "RUNNING", "SUCCEEDED", "PARTIAL", "FAILED", "CANCELED")

MAX_STEPS = 6
MAX_TOOL_CALLS = 4
RUN_TIMEOUT = 30.0
# Failures a user can retry as is. Validation and limit failures need a different request.
RECOVERABLE = {"timeout", "unavailable", "busy"}
MAX_CONVERSATION_ID = 64
KNOWN_ERRORS = {"invalid_input", "invalid_reply", "unavailable", "timeout", "limit_exceeded", "forbidden"}


class RunCanceled(Exception):
    pass


class RunLimitError(Exception):
    code = "limit_exceeded"


class ToolNotAllowed(Exception):
    code = "forbidden"


class RunOutput(dict):
    """A handler result whose keys become top-level response fields (instead of nesting under ``result``)."""


class InvalidRequest(Exception):
    code = "invalid_input"


@dataclass
class RunState:
    run_id: str
    skill: str
    status: str = QUEUED
    tool_calls: int = 0
    trace: list = field(default_factory=list)
    cancel: Event = field(default_factory=Event)


class RunContext:
    def __init__(self, state, *, max_steps, max_tool_calls, timeout, cities):
        self._state = state
        self._max_steps = max_steps
        self._max_tool_calls = max_tool_calls
        self._started = monotonic()
        self._timeout = timeout
        self._tools = None
        self.cities = cities

    @property
    def run_id(self):
        return self._state.run_id

    def set_skill(self, skill):
        """Bind the run to a Skill: its declared tools, and its own limits where they are tighter than the server's."""
        self._state.skill = skill.name
        self._tools = skill.allowed_tools
        self._max_steps = min(self._max_steps, skill.limits["maxSteps"])
        self._max_tool_calls = min(self._max_tool_calls, skill.limits["maxToolCalls"])
        self._timeout = min(self._timeout, skill.limits["timeoutSeconds"])

    def remaining(self):
        """Seconds left for this run, counted from its start."""
        return self._started + self._timeout - monotonic()

    def call_tool(self, name, fn, *, city=None):
        """Run ``fn(timeout)`` if the Skill declares the tool and, for a data tool, the session may read ``city``."""
        tool = (self._tools or {}).get(name)
        if tool is None or (tool.kind == "data" and city not in self.cities):
            raise ToolNotAllowed
        return self.step(name, lambda: fn(self.remaining()), tool=True)

    def step(self, name, fn, *, tool=False):
        state = self._state
        if state.cancel.is_set():
            raise RunCanceled
        if len(state.trace) >= self._max_steps or (tool and state.tool_calls >= self._max_tool_calls):
            raise RunLimitError
        if self.remaining() <= 0:
            raise TimeoutError
        if tool:
            state.tool_calls += 1
        started = monotonic()
        entry = {"step": name, "ms": 0.0, "ok": False}
        state.trace.append(entry)
        try:
            result = fn()
            entry["ok"] = True
            return result
        finally:
            entry["ms"] = round((monotonic() - started) * 1000, 1)


def _valid_id(value):
    return (isinstance(value, str) and 0 < len(value) <= MAX_CONVERSATION_ID
            and not any(0xD800 <= ord(char) <= 0xDFFF for char in value))


def map_context(payload):
    """Validate the optional ``mapContext`` and return ``{"revision": int, "previousResultId": str | None}``.

    ``revision`` counts the map changes the client has applied; ``previousResultId`` is the result a follow-up
    question refers to. Anything else (extent, selection) is not accepted yet.
    """
    context = payload.get("mapContext") if isinstance(payload, dict) else None
    if context is None:
        return {"revision": 0, "previousResultId": None}
    if (not isinstance(context, dict) or context.keys() != {"revision", "previousResultId"}
            or type(context["revision"]) is not int or not 0 <= context["revision"] <= 10**9
            or (context["previousResultId"] is not None and not _valid_id(context["previousResultId"]))):
        raise InvalidRequest
    return {"revision": context["revision"], "previousResultId": context["previousResultId"]}


def strip_agent_fields(payload):
    """Remove agent-only fields so the remainder is a valid ``/plan`` body."""
    if not isinstance(payload, dict) or not payload.keys() & {"conversationId", "mapContext"}:
        return payload
    if "conversationId" in payload and not _valid_id(payload["conversationId"]):
        raise InvalidRequest
    map_context(payload)
    return {key: value for key, value in payload.items() if key not in ("conversationId", "mapContext")}


class AgentRunner:
    def __init__(self, *, max_steps=MAX_STEPS, max_tool_calls=MAX_TOOL_CALLS, timeout=RUN_TIMEOUT):
        self._limits = {"max_steps": max_steps, "max_tool_calls": max_tool_calls, "timeout": timeout}
        self._active = {}
        self._recent = deque(maxlen=20)
        self._lock = Lock()

    def run(self, skill, handler, *, cities=()):
        """Execute ``handler(ctx)`` and return the response envelope. Never raises for handler failures.

        ``cities`` are the city codes the verified session may read.
        """
        state = RunState(run_id="r-" + token_hex(8), skill=skill)
        with self._lock:
            self._active[state.run_id] = state
        state.status = RUNNING
        ctx = RunContext(state, cities=cities or (), **self._limits)
        envelope = {"runId": state.run_id}
        try:
            result = handler(ctx)
            if state.cancel.is_set():
                raise RunCanceled
            state.status = SUCCEEDED
            if isinstance(result, RunOutput):
                envelope.update({"actions": [], "warnings": [], **result})
            else:
                envelope.update(result=result, actions=[], warnings=[])
        except RunCanceled:
            state.status = CANCELED
        except Exception as error:
            state.status = FAILED
            kind = _error_type(error)
            if kind == "unavailable" and not isinstance(getattr(error, "code", None), str):
                print(f"Agent run failed ({type(error).__name__})", file=sys.stderr)
            step = "skill-check" if isinstance(error, ToolNotAllowed) else (state.trace[-1]["step"] if state.trace else None)
            envelope.update(error=kind, failedStep=step,
                            recoverable=kind in RECOVERABLE, executed=bool(state.trace))
        finally:
            with self._lock:
                self._active.pop(state.run_id, None)
                # Keep only diagnostic metadata, independent of the response and its lifetime.
                self._recent.appendleft({
                    "finishedAt": int(time() * 1000), "status": state.status,
                    "error": envelope.get("error"), "failedStep": envelope.get("failedStep"),
                    "steps": [dict(step) for step in state.trace],
                })
        envelope.update(status=state.status, skill=state.skill, trace=state.trace)
        return envelope

    def recent_runs(self):
        with self._lock:
            return list(self._recent)

    def cancel(self, run_id):
        """Ask an active run to stop before its next step. Returns False for an unknown or finished run."""
        with self._lock:
            state = self._active.get(run_id)
        if state is None:
            return False
        state.cancel.set()
        return True


def _error_type(error):
    if isinstance(error, TimeoutError):
        return "timeout"
    code = getattr(error, "code", None)
    return code if code in KNOWN_ERRORS else "unavailable"
