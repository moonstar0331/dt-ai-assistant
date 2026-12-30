"""The one place that calls an app API for the agent.

``ToolExecutor`` finds the tool in the declarations (``registry/apps``), checks that the session may read the city in
the app that owns the tool, checks the input, sends the declared request within the declared limits and lets the
adapter turn the reply into figures. Neither a model nor a user can choose a host, a path or a method.
"""

import json
from math import inf
from threading import Lock
from time import monotonic
from urllib.parse import urlencode
from urllib.request import Request

from app.tools.adapters import ADAPTERS
from app.tools.app_registry import valid_input
from app.tools.platform_api import ToolError, fetch_data, same_platform


class ToolExecutor:
    def __init__(self, apps, app_urls, auth_url, *, opener, clock=monotonic):
        """``app_urls`` is ``{app: address before the tool paths}``; an app without one is off."""
        self._tools = {}
        for app, base in app_urls.items():
            for tool in apps[app].tools.values():
                url = base + tool.path
                if not same_platform(url, auth_url, tool.path):
                    raise ValueError(f"{app} 앱의 주소는 인증 서버와 출처가 같아야 합니다"
                                     "(로컬에서는 둘 다 localhost·127.0.0.1이면 포트가 달라도 됩니다).")
                self._tools[tool.name] = (app, tool, url)
        self._apps = frozenset(app_urls)
        self._opener, self._clock = opener, clock
        self._cache, self._cache_lock = {}, Lock()

    def enabled(self, app):
        return app in self._apps

    def call(self, ctx, name, arguments, session, session_cookie):
        """Run a tool as a step of an agent run, within the Skill's rights and the time that is left."""
        return ctx.call_tool(name, lambda timeout: self.run(name, arguments, session, session_cookie, timeout=timeout),
                             city=arguments["city"])

    def run(self, name, arguments, session, session_cookie, *, timeout=inf):
        """Return the adapter's figures, or raise ``ToolError`` or ``TimeoutError``.

        ``session.for_app(app)`` holds the cities the caller may read; anything without it may read nothing.
        """
        if name not in self._tools:
            raise ToolError("unavailable")
        app, tool, url = self._tools[name]
        city = arguments.get("city") if isinstance(arguments, dict) else None
        if not hasattr(session, "for_app") or not isinstance(city, str) or city not in session.for_app(app):
            raise ToolError("forbidden")
        if not valid_input(tool.input_schema, arguments):
            raise ToolError("invalid_input")
        adapter = ADAPTERS[tool.adapter]
        sent = {**tool.constants, **{field: arguments[source] for field, source in tool.arguments.items()}}
        # The city is part of the key even when the API does not take it: an entry never serves another city.
        key = (name, city, json.dumps(sent, sort_keys=True))
        # Shared by all users who may read the city, so only for replies that are the same for each of them.
        if tool.cache_seconds:
            with self._cache_lock:
                cached = self._cache.get(key)
            if cached and cached[0] > self._clock():
                return adapter.answer(cached[1], arguments)
        data = fetch_data(self._opener, _request(tool.method, url, sent, session_cookie),
                          max_bytes=tool.max_response_bytes, timeout=min(tool.timeout_seconds, timeout))
        reduced = adapter.reduce(data)
        if tool.cache_seconds:
            with self._cache_lock:
                now = self._clock()
                self._cache = {old: entry for old, entry in self._cache.items() if entry[0] > now}
                self._cache[key] = (now + tool.cache_seconds, reduced)
        return adapter.answer(reduced, arguments)


def _request(method, url, sent, session_cookie):
    headers = {"Cookie": f"JWT-TOKEN={session_cookie}", "Accept": "application/json"}
    if method == "POST":
        return Request(url, data=json.dumps(sent).encode("utf-8"), method="POST",
                       headers={**headers, "Content-Type": "application/json"})
    return Request(f"{url}?{urlencode(sent)}" if sent else url, headers=headers)
