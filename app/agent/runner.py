"""Run one agent request with step limits, a deadline, cancellation and a sentence-free trace.

The runner knows nothing about skills or tools yet. A handler receives a ``RunContext`` and performs
its work through ``ctx.step`` so every unit of work is counted, timed and cancellable. The trace keeps
step names, durations and error types only: never user text, coordinates or model output (D6).
"""

from dataclasses import dataclass, field
from secrets import token_hex
import sys
from threading import Event, Lock
from time import monotonic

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
    def __init__(self, state, *, max_steps, max_tool_calls, deadline):
        self._state = state
        self._max_steps = max_steps
        self._max_tool_calls = max_tool_calls
        self._deadline = deadline
        self._allowed = None

    def set_skill(self, skill):
        """Bind the run to a Skill; later tool calls are limited to what it declares."""
        self._state.skill = skill.name
        self._allowed = skill.allowed_tools

    def call_tool(self, name, fn):
        if self._allowed is None or name not in self._allowed:
            raise ToolNotAllowed
        return self.step(name, fn, tool=True)

    def step(self, name, fn, *, tool=False):
        state = self._state
        if state.cancel.is_set():
            raise RunCanceled
        if len(state.trace) >= self._max_steps or (tool and state.tool_calls >= self._max_tool_calls):
            raise RunLimitError
        if monotonic() >= self._deadline:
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


def strip_agent_fields(payload):
    """Remove agent-only fields so the remainder is a valid ``/plan`` body."""
    if not isinstance(payload, dict) or "conversationId" not in payload:
        return payload
    conversation_id = payload["conversationId"]
    if (not isinstance(conversation_id, str) or not 0 < len(conversation_id) <= MAX_CONVERSATION_ID
            or any(0xD800 <= ord(char) <= 0xDFFF for char in conversation_id)):
        raise InvalidRequest
    return {key: value for key, value in payload.items() if key != "conversationId"}


class AgentRunner:
    def __init__(self, *, max_steps=MAX_STEPS, max_tool_calls=MAX_TOOL_CALLS, timeout=RUN_TIMEOUT):
        self._limits = {"max_steps": max_steps, "max_tool_calls": max_tool_calls}
        self._timeout = timeout
        self._active = {}
        self._lock = Lock()

    def run(self, skill, handler):
        """Execute ``handler(ctx)`` and return the response envelope. Never raises for handler failures."""
        state = RunState(run_id="r-" + token_hex(8), skill=skill)
        with self._lock:
            self._active[state.run_id] = state
        state.status = RUNNING
        ctx = RunContext(state, deadline=monotonic() + self._timeout, **self._limits)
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
        envelope.update(status=state.status, skill=state.skill, trace=state.trace)
        return envelope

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
