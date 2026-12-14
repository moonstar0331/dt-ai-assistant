"""Serve the local map planner through a session-authenticated API."""

import argparse
from contextlib import nullcontext
from http import HTTPStatus
from http.client import HTTPException
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
from pathlib import Path
import sys
from threading import BoundedSemaphore
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

MAX_PLAN_REQUEST_BYTES = 64 * 1024
INFERENCE_TIMEOUT = 8
SERVER_ROOT = Path(__file__).resolve().parents[1]
SERVER_ENV_FILE = SERVER_ROOT / ".env.local"


def __getattr__(name):
    # Frozen offline evaluators use these imports. Serving does not load the legacy modules.
    if name == "parse_answer":
        from train_generative_map_assistant import parse_answer

        return parse_answer
    if name == "has_target_boundary":
        from analyze_map_assistant import has_target_boundary

        return has_target_boundary
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class ApiError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status = status
        self.code = code


class NoRedirect(HTTPRedirectHandler):
    # The session cookie belongs to the configured authentication service.
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def session_verifier(auth_url, *, asset_menu_path=None, admin_only=False):
    from build_knowledge_cards import unique_object
    from park_statistics import allowed_cities

    url = urlsplit(auth_url)
    if (url.scheme not in {"http", "https"} or not url.hostname or url.username is not None
            or not url.path.endswith("/api/get/user-context") or url.query or url.fragment):
        raise ValueError("--auth-url must be the trusted GET user-context endpoint")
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
                    cities = allowed_cities(member, data.get("role"), asset_menu_path)
                    if admin_only and (member.get("primaryType") != "ADMIN" or not cities):
                        raise ApiError(HTTPStatus.FORBIDDEN, "admin_required")
                    return cities
        raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "auth_unavailable")

    return verify


def create_server(address, verify_session, *, plan, park_statistics=None, inspector=None, verify_admin=None,
                  live_schema=None):
    from map_planner import PlanError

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
                    self.send_json(HTTPStatus.OK, result)
                    return
                if self.path != "/plan":
                    raise ApiError(HTTPStatus.NOT_FOUND, "not_found")
                payload = self.read_json()
                token = self.session_token()
                cities = verify_session(token)
                if not inference_slot.acquire(blocking=False):
                    raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "busy")
                try:
                    run_plan = snapshot.plan if snapshot is not None else plan
                    statistics_ready = (snapshot is None or
                                        (snapshot.status == "ready" and view.statistics_enabled and view.catalog["joins"]))
                    if park_statistics is None or not statistics_ready:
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
                self.send_json(HTTPStatus.OK, result)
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


def create_plan(llama, knowledge_index, *, observe=None, schema_ddl=None, schema_knowledge=None):
    from knowledge_answer import KnowledgeAnswer
    from map_planner import Planner
    from schema_knowledge import SchemaKnowledge

    return KnowledgeAnswer(Planner(llama).plan, llama, knowledge_index,
                           schema_knowledge=schema_knowledge or SchemaKnowledge.load(ddl_path=schema_ddl),
                           observe=observe).handle


def read_server_env(path):
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError):
        raise ValueError("Could not read .env.local as UTF-8") from None
    settings = {}
    for number, line in enumerate(lines, start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.removeprefix("export ").partition("=")
        key = key.strip()
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"Invalid .env.local setting on line {number}")
        value = value.strip()
        if value.startswith(("'", '"')):
            if len(value) == 1 or value[-1] != value[0]:
                raise ValueError(f"Unclosed quote in .env.local on line {number}")
            value = value[1:-1]
        settings[key] = value
    return settings


def parse_server_args(argv=None, *, env_file=None, environ=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", help="default: 127.0.0.1")
    parser.add_argument("--port", type=int, help="default: 8012")
    parser.add_argument("--auth-url", help="trusted user-context URL, or MAP_ASSISTANT_AUTH_URL")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--schema-ddl", type=Path, help="override the local PostgreSQL schema snapshot")
    source.add_argument("--schema-postgres", metavar="SOURCE_ID", help="use MAP_ASSISTANT_POSTGRES_DSN")
    parser.add_argument("--schema-scope", type=Path, help="approved live PostgreSQL tables and domain titles")
    parser.add_argument("--schema-refresh-seconds", type=int, help="live PostgreSQL refresh interval, default: 60")
    parser.add_argument("--asset-stats-url", help="read-only Asset Analysis statistics URL on the authentication origin")
    parser.add_argument("--asset-stats-source-id", help="bind the statistics API to this PostgreSQL source id")
    parser.add_argument("--asset-menu-path", help="exact authorized Asset Analysis remotePath for non-admin users")
    args = parser.parse_args(argv)
    environ = os.environ if environ is None else environ
    try:
        local = read_server_env(SERVER_ENV_FILE if env_file is None else env_file)
    except ValueError as error:
        parser.error(str(error))

    for name, default, convert in (
        ("host", "127.0.0.1", str), ("port", 8012, int), ("auth_url", None, str),
        ("schema_refresh_seconds", 60, int), ("asset_stats_url", None, str),
        ("asset_stats_source_id", None, str), ("asset_menu_path", None, str),
    ):
        if getattr(args, name) is not None:
            continue
        key = "MAP_ASSISTANT_" + name.upper()
        value = environ.get(key, local.get(key))
        try:
            setattr(args, name, convert(value) if value else default)
        except ValueError:
            parser.error(f"Invalid value for {key}")

    if args.schema_ddl is None and args.schema_postgres is None:
        ddl_key, postgres_key = "MAP_ASSISTANT_SCHEMA_DDL", "MAP_ASSISTANT_SCHEMA_POSTGRES"
        selected = environ if ddl_key in environ or postgres_key in environ else local
        ddl_path = selected.get(ddl_key)
        args.schema_ddl = SERVER_ROOT / ddl_path if ddl_path else None
        args.schema_postgres = selected.get(postgres_key) or None
        if args.schema_ddl and args.schema_postgres:
            parser.error(f"Set only one of {ddl_key} and {postgres_key}")
    if args.schema_postgres and args.schema_scope is None:
        scope_path = environ.get("MAP_ASSISTANT_SCHEMA_SCOPE", local.get("MAP_ASSISTANT_SCHEMA_SCOPE"))
        args.schema_scope = SERVER_ROOT / scope_path if scope_path else None
    args.postgres_dsn = environ.get("MAP_ASSISTANT_POSTGRES_DSN", local.get("MAP_ASSISTANT_POSTGRES_DSN"))
    if not args.auth_url:
        parser.error("Set --auth-url or MAP_ASSISTANT_AUTH_URL")
    if args.schema_refresh_seconds <= 0 or (args.schema_scope is not None and not args.schema_postgres):
        parser.error("A positive refresh interval and a PostgreSQL source are required for live scope")
    if args.schema_postgres and args.asset_stats_url and args.asset_stats_source_id != args.schema_postgres:
        parser.error("Bind --asset-stats-source-id to the active PostgreSQL source")
    return args


def main():
    args = parse_server_args()
    address = (args.host, args.port)

    import torch
    from assistant_inspector import AssistantInspector
    from knowledge_answer import create_knowledge_index
    from measure_llama_server import LlamaServer
    from park_statistics import ParkStatistics
    from schema_knowledge import SchemaKnowledge

    try:
        verify = session_verifier(args.auth_url, asset_menu_path=args.asset_menu_path)
        verify_admin = session_verifier(args.auth_url, admin_only=True)
        connector = None
        if args.schema_postgres:
            from postgres_schema import PostgresSchema
            from schema_scope import SCOPE_PATH, load_scope

            connector = PostgresSchema(args.schema_postgres, args.postgres_dsn)
            scope = load_scope(args.schema_scope or SCOPE_PATH)
        else:
            schema = SchemaKnowledge.load(ddl_path=args.schema_ddl)
        statistics = (ParkStatistics(args.asset_stats_url, args.auth_url, opener=build_opener(ProxyHandler({}), NoRedirect()))
                      if args.asset_stats_url else None)
        torch.set_num_threads(6)
        try:
            index = create_knowledge_index()
        except ValueError as error:
            detail = str(error).removeprefix("--knowledge를 시작하려면 ")
            raise ValueError(f"지식 색인 초기화 실패: {detail}") from error
        with LlamaServer("A", request_timeout=INFERENCE_TIMEOUT) as llama:
            def make_plan(knowledge):
                return create_plan(llama, index, schema_knowledge=knowledge)

            live = None
            if connector is not None:
                from live_schema import LiveSchema

                live = LiveSchema(connector, scope, make_plan, statistics_enabled=statistics is not None,
                                  refresh_seconds=args.schema_refresh_seconds)
            with (live or nullcontext()), create_server(
                    address, verify, plan=None if live else make_plan(schema), park_statistics=statistics,
                    inspector=None if live else AssistantInspector(schema, ddl_path=args.schema_ddl,
                                                                    statistics_enabled=statistics is not None),
                    verify_admin=verify_admin, live_schema=live) as server:
                print(f"Map assistant ready at http://{args.host}:{server.server_port} (planner + knowledge)", flush=True)
                server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
