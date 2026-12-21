"""Short-lived storage for tool results that a follow-up question can refer to.

Callers use the ``ResultStore`` protocol only, so the in-memory implementation can be replaced by
Redis/Valkey later (P8) without touching the Skills. A result is bound to the member who created it and
to a city; anyone else, an expired id or a city the member can no longer see gets ``None``, the same as
an unknown id.
"""

from copy import deepcopy
import json
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import Any, Protocol

TTL_SECONDS = 30 * 60
MAX_ENTRIES = 200
MAX_PER_MEMBER = 20
MAX_BYTES = 64 * 1024


class ResultStore(Protocol):
    def put(self, member_id: int, city: str, value: dict[str, Any]) -> str: ...

    def get(self, member_id: int, result_id: str, cities: Any) -> dict[str, Any] | None: ...


class MemoryResultStore:
    def __init__(self, *, ttl=TTL_SECONDS, max_entries=MAX_ENTRIES, max_per_member=MAX_PER_MEMBER,
                 max_bytes=MAX_BYTES, clock=monotonic):
        self._ttl, self._max_entries, self._max_per_member = ttl, max_entries, max_per_member
        self._max_bytes, self._clock = max_bytes, clock
        self._entries = {}
        self._lock = Lock()

    def put(self, member_id, city, value):
        if len(json.dumps(value, ensure_ascii=False).encode("utf-8")) > self._max_bytes:
            raise ValueError("result too large")
        result_id = "res-" + token_urlsafe(16)
        with self._lock:
            self._purge()
            mine = [key for key, entry in self._entries.items() if entry[0] == member_id]
            # Oldest first: dicts keep insertion order.
            for key in mine[: max(0, len(mine) - self._max_per_member + 1)]:
                del self._entries[key]
            while len(self._entries) >= self._max_entries:
                del self._entries[next(iter(self._entries))]
            self._entries[result_id] = (member_id, city, self._clock() + self._ttl, value)
        return result_id

    def get(self, member_id, result_id, cities):
        with self._lock:
            self._purge()
            entry = self._entries.get(result_id) if isinstance(result_id, str) else None
        if entry is None or entry[0] != member_id or entry[1] not in (cities or ()):
            return None
        return deepcopy(entry[3])

    def _purge(self):
        now = self._clock()
        for key in [key for key, entry in self._entries.items() if entry[2] <= now]:
            del self._entries[key]
