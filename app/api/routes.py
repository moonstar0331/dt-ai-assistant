"""HTTP endpoints and platform session validation."""

from http import HTTPStatus
from http.client import HTTPException
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sys
from threading import BoundedSemaphore
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


MAX_PLAN_REQUEST_BYTES = 64 * 1024
INFERENCE_TIMEOUT = 8


class ApiError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status = status
        self.code = code


class Cities(frozenset):
    """The city codes a verified session may read in Asset Analysis, plus its member id (used to bind stored results).

    Every other app has a menu permission of its own: ``for_app(name)`` holds the cities the session may read there.
    """

    def __new__(cls, cities, member_id, apps=None):
        instance = super().__new__(cls, cities)
        instance.member_id = member_id
        instance._apps = {name: frozenset(allowed) for name, allowed in (apps or {}).items()}
        return instance

    def for_app(self, name):
        return self._apps.get(name, frozenset())


class NoRedirect(HTTPRedirectHandler):
    # The session cookie belongs to the configured authentication service.
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def session_verifier(auth_url, *, menu_paths=None, admin_only=False):
    from app.retrieval.card_format import unique_object
    from app.tools.park_statistics import allowed_cities

    url = urlsplit(auth_url)
    if (url.scheme not in {"http", "https"} or not url.hostname or url.username is not None
            or not url.path.endswith("/api/get/user-context") or url.query or url.fragment):
        raise ValueError("--auth-url must be the trusted GET user-context endpoint")
    menu_paths = {"asset": None, **(menu_paths or {})}
    opener = build_opener(ProxyHandler({}), NoRedirect())

    def verify(token):
        request = Request(auth_url, headers={"Cookie": f"JWT-TOKEN={token}", "Accept": "application/json"})
        try:
            with opener.open(request, timeout=3) as response:
                context = json.loads(response.read(256 * 1024), object_pairs_hook=unique_object)
        except HTTPError as error:
            error.close()
            if error.code in {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN}:
                raise ApiError(HTTPStatus.UNAUTHORIZED, "unauthorized") from error
            raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "auth_unavailable") from error
        except (OSError, HTTPException, ValueError, RecursionError) as error:
            raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "auth_unavailable") from error

        if isinstance(context, dict):
            if context.get("code") in (401, 403):
                raise ApiError(HTTPStatus.UNAUTHORIZED, "unauthorized")
            data = context.get("data")
            if context.get("code") == 200 and isinstance(data, dict):
                member = data.get("member")
                account = data.get("account")
                if (isinstance(member, dict) and type(member.get("memberId")) is int
                        and member["memberId"] > 0 and isinstance(account, dict)
                        and isinstance(account.get("email"), str)):
                    apps = {name: allowed_cities(member, data.get("role"), path) for name, path in menu_paths.items()}
                    cities = apps["asset"]
                    if admin_only and (member.get("primaryType") != "ADMIN" or not cities):
                        raise ApiError(HTTPStatus.FORBIDDEN, "admin_required")
                    return Cities(cities, member["memberId"], apps)
        raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "auth_unavailable")

    return verify


AGENT_ERROR_STATUS = {"invalid_input": HTTPStatus.BAD_REQUEST, "invalid_reply": HTTPStatus.BAD_GATEWAY,
                      "unavailable": HTTPStatus.SERVICE_UNAVAILABLE, "timeout": HTTPStatus.GATEWAY_TIMEOUT,
                      "limit_exceeded": HTTPStatus.SERVICE_UNAVAILABLE, "forbidden": HTTPStatus.FORBIDDEN}


def create_server(address, verify_session, *, plan, park_statistics=None, inspector=None, verify_admin=None,
                  live_schema=None, agent_runner=None, skills=None, app_tools=None, result_store=None, action_ledger=None,
                  tool_chooser=None, knowledge_admin=None, card_status=None, menu_paths=None):
    from app.agent.map_planner import PlanError

    inference_slot = BoundedSemaphore(1)

    class AssistantHandler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(6)
            super().setup()

        def send_json(self, status, value):
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            try:
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                # The browser can leave before the model finishes.
                pass

        def do_GET(self):
            if self.path == "/health":
                health = {"status": "ready"}
                if live_schema is not None:
                    snapshot = live_schema.current
                    erd = snapshot.inspector.catalog["erd"]
                    health["schema"] = {"status": snapshot.status, "tables": len(erd["tables"]) if erd else 0}
                self.send_json(HTTPStatus.OK, health)
            else:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

        def do_POST(self):
            try:
                snapshot = live_schema.current if live_schema is not None else None
                view = snapshot.inspector if snapshot is not None else inspector
                if self.path == "/suggestions" and view is not None:
                    if self.read_json() != {}:
                        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input")
                    cities = verify_session(self.session_token())
                    questions = view.suggested_questions(cities or ()) if snapshot is None or snapshot.status == "ready" else []
                    selected = [next((item["text"] for item in questions if item["kind"] == kind), None)
                                for kind in ("metadata", "quantity")]
                    self.send_json(HTTPStatus.OK, {"questions": [item for item in selected if item is not None]})
                    return
                if self.path == "/inspect" and view is not None and verify_admin is not None:
                    payload = self.read_json()
                    cities = verify_admin(self.session_token())
                    if (not isinstance(payload, dict) or not payload.keys() <= {"question", "refresh"}
                            or not isinstance(payload.get("question"), str) or len(payload["question"]) > 256
                            or type(payload.get("refresh", False)) is not bool
                            or any(0xD800 <= ord(char) <= 0xDFFF for char in payload["question"])):
                        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input")
                    if live_schema is not None and payload.get("refresh", False):
                        snapshot = live_schema.refresh()
                        view = snapshot.inspector
                    fresh = snapshot is None or snapshot.status == "ready"
                    key = payload["question"].strip()
                    result = view.inspect(key if fresh else "", cities)
                    if not fresh:
                        result = {**result, "source": {**result["source"], "status": snapshot.status},
                                  "suggestedQuestions": [], "cities": [],
                                  "preview": {"status": "source_unavailable"} if key else None}
                    if card_status is not None:
                        try:
                            cards = card_status()
                        except (OSError, ValueError):
                            cards = None  # an unreadable card must not hide the rest of the page
                        result = {**result, "diagnostics": view.diagnostics(
                            key, cities, tools=app_tools, menu_paths=menu_paths or {}, cards=cards, fresh=fresh,
                            runs=agent_runner.recent_runs() if agent_runner is not None else [],
                            count_ready=snapshot is None or view.count_ready, model_choice=tool_chooser is not None)}
                    self.send_json(HTTPStatus.OK, result)
                    return
                if (self.path.startswith("/admin/knowledge/") and knowledge_admin is not None
                        and verify_admin is not None):
                    from app.api.knowledge_admin import ERROR_STATUS, KnowledgeError

                    payload = self.read_json()
                    member_id = getattr(verify_admin(self.session_token()), "member_id", None)
                    if member_id is None:
                        raise ApiError(HTTPStatus.FORBIDDEN, "admin_required")
                    try:
                        result = knowledge_admin.run(self.path.removeprefix("/admin/knowledge/"), payload, member_id)
                    except KnowledgeError as error:
                        raise ApiError(ERROR_STATUS[error.code], error.code) from error
                    self.send_json(HTTPStatus.OK, result)
                    return
                if self.path == "/agent/ack" and agent_runner is not None and action_ledger is not None:
                    payload = self.read_json()
                    ack_cities = verify_session(self.session_token())
                    member_id = getattr(ack_cities, "member_id", None)
                    if (not isinstance(payload, dict) or not {"runId", "actionId", "status"} <= payload.keys()
                            or not payload.keys() <= {"runId", "actionId", "status", "reason"}
                            or any(not isinstance(payload[key], str) or not 0 < len(payload[key]) <= 64
                                   for key in payload) or member_id is None
                            or payload["status"] not in ("ok", "failed", "cancelled")):
                        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input")
                    outcome = action_ledger.ack(member_id, payload["runId"], payload["actionId"], payload["status"])
                    if outcome == "unknown":
                        raise ApiError(HTTPStatus.NOT_FOUND, "not_found")
                    if outcome == "duplicate":
                        raise ApiError(HTTPStatus.CONFLICT, "already_acked")
                    self.send_json(HTTPStatus.OK, {"ok": True})
                    return
                if self.path != "/plan" and not (self.path == "/agent/run" and agent_runner is not None
                                           and skills is not None):
                    raise ApiError(HTTPStatus.NOT_FOUND, "not_found")
                payload = self.read_json()
                token = self.session_token()
                cities = verify_session(token)
                if not inference_slot.acquire(blocking=False):
                    raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "busy")
                status = HTTPStatus.OK
                try:
                    run_plan = snapshot.plan if snapshot is not None else plan
                    # Without a verified park definition (table missing, or its columns differ from the definition) there
                    # is no SQL to check. The count comes from the app API either way, like the facility counts.
                    statistics_ready = snapshot is None or (snapshot.status == "ready" and view.count_ready)
                    if self.path == "/agent/run":
                        from app.agent.router import (
                            asked_subjects, asset_request, followup_request, license_request, license_screen_request, park_area_request,
                            query_request, run_asset, run_chosen, run_followup, run_legacy, run_license, run_license_screen, run_park_area,
                            run_query, run_unavailable)
                        from app.agent.runner import InvalidRequest, map_context, strip_agent_fields

                        try:
                            body = strip_agent_fields(payload)
                            context = map_context(payload)
                        except InvalidRequest:
                            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input") from None

                        read_statistics = None
                        if park_statistics is not None and statistics_ready:
                            read_statistics = lambda city, timeout: park_statistics.read(
                                city, cities or (), token, timeout=timeout)
                        handler = lambda ctx: run_legacy(
                            ctx, skills, lambda **options: run_plan(body, **options), read_statistics)
                        member_id = getattr(cities, "member_id", None)
                        # Facility counts only need the statistics URL. The park-count checks in ``statistics_ready``
                        # (verified mapper SQL, joins) are about the meaning of one park figure, not these totals.
                        asset_ready = (app_tools is not None and app_tools.enabled("asset") and result_store is not None
                                       and member_id is not None)
                        subject = asked_subjects(app_tools, payload)
                        follow = followup_request(payload) if action_ledger is not None and not subject else None
                        query = None if follow or subject else query_request(payload)
                        intent = None if follow or subject or query else asset_request(payload)
                        area = (None if follow or subject or query or intent or action_ledger is None
                                else park_area_request(payload))
                        if (follow or query or intent or area) and not asset_ready:
                            recognized = follow or query or intent or area
                            handler = lambda ctx: run_unavailable(ctx, skills, recognized)
                        elif follow:
                            handler = lambda ctx: run_followup(ctx, skills, app_tools, result_store, action_ledger, payload,
                                                               follow, context, cities, member_id, token)
                        elif query:
                            handler = lambda ctx: run_query(ctx, skills, app_tools, result_store, payload, query,
                                                            cities, member_id, token, context["revision"])
                        elif area:
                            handler = lambda ctx: run_park_area(ctx, skills, app_tools, action_ledger, payload, area,
                                                                cities, member_id, token)
                        elif intent:
                            handler = lambda ctx: run_asset(ctx, skills, app_tools, result_store, payload, intent,
                                                            cities, member_id, token, context["revision"])
                        run_cities = cities
                        bvd_ready = (app_tools is not None and app_tools.enabled("bvd") and result_store is not None
                                     and member_id is not None
                                     and not (follow or query or intent or area))
                        bvd_cities = cities.for_app("bvd") if isinstance(cities, Cities) else frozenset()
                        screen = (license_screen_request(payload, context, result_store, member_id, bvd_cities)
                                  if bvd_ready and action_ledger is not None else None)
                        license_intent = license_request(payload) if bvd_ready and not screen and not subject else None
                        if license_intent:
                            run_cities = bvd_cities
                            handler = lambda ctx: run_license(ctx, skills, app_tools, result_store, payload, license_intent,
                                                              cities, member_id, token)
                        elif screen:
                            run_cities = bvd_cities
                            handler = lambda ctx: run_license_screen(ctx, skills, action_ledger, payload, screen, member_id)
                        elif (tool_chooser is not None and app_tools is not None and result_store is not None and member_id is not None
                              and not (follow or query or intent or area)):
                            existing = handler
                            handler = lambda ctx: run_chosen(
                                ctx, skills, app_tools, result_store, action_ledger, payload, tool_chooser, existing,
                                cities=cities, license_cities=bvd_cities, member_id=member_id, session_cookie=token,
                                revision=context["revision"])
                        result = agent_runner.run("legacy-plan", handler, cities=run_cities)
                        status = AGENT_ERROR_STATUS[result["error"]] if "error" in result else HTTPStatus.OK
                    elif park_statistics is None or not statistics_ready:
                        result = run_plan(payload)
                    else:
                        result = run_plan(payload, read_park_count=lambda city: park_statistics.read(city, cities or (), token))
                except TimeoutError as error:
                    raise ApiError(HTTPStatus.GATEWAY_TIMEOUT, "timeout") from error
                except PlanError as error:
                    status = {"invalid_input": HTTPStatus.BAD_REQUEST, "invalid_reply": HTTPStatus.BAD_GATEWAY,
                              "unavailable": HTTPStatus.SERVICE_UNAVAILABLE}[error.code]
                    raise ApiError(status, error.code) from error
                except ApiError:
                    raise
                except Exception as error:
                    print(f"Map assistant inference failed ({type(error).__name__})", file=sys.stderr)
                    raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "unavailable") from error
                finally:
                    inference_slot.release()
                # Reply after the slot is free, so the next question of the same user is not refused as busy.
                self.send_json(status, result)
            except ApiError as error:
                self.send_json(error.status, {"error": error.code})
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                pass

        def read_json(self):
            # The browser uses a same-origin JSON request; this endpoint does not grant CORS access.
            if self.headers.get("Sec-Fetch-Site") not in (None, "none", "same-origin"):
                raise ApiError(HTTPStatus.FORBIDDEN, "invalid_origin")
            if self.headers.get_content_type() != "application/json":
                raise ApiError(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "invalid_input")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= MAX_PLAN_REQUEST_BYTES:
                    raise ApiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "invalid_input")
                return json.loads(self.rfile.read(size).decode("utf-8"))
            except (ValueError, RecursionError):
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input") from None

        def session_token(self):
            cookie = SimpleCookie()
            try:
                cookie.load(self.headers.get("Cookie", ""))
            except CookieError:
                raise ApiError(HTTPStatus.UNAUTHORIZED, "unauthorized") from None
            session = cookie.get("JWT-TOKEN")
            if not session or not session.value:
                raise ApiError(HTTPStatus.UNAUTHORIZED, "unauthorized")
            return session.coded_value

        def log_message(self, *_args):
            # Keep commands, cookies and upstream session data out of access logs.
            pass

    return ThreadingHTTPServer(address, AssistantHandler)
