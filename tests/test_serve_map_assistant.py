from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit
from urllib.request import ProxyHandler, build_opener

from app import main as serve_map_assistant

from app.api.knowledge_admin import KnowledgeError
from app.api.routes import ApiError, create_server, session_verifier
from app.tools.app_registry import load_apps
from app.tools.executor import ToolExecutor
from app.tools.park_statistics import ParkStatistics, allowed_cities


VALID_REPLY = '{"intent":"SHOW_LAYER","target":{"kind":"named","text":"메디나 빌딩"}}'
TEXT = "메디나 빌딩을 보여줘"
VALID_PLAN = {"decision": "plan", "steps": [{"tool": "layer.show", "args": {"layer": "45"}}], "candidates": []}


class ServerEngineTest(unittest.TestCase):
    def test_cli_enables_knowledge_without_a_flag(self):
        argv = ["serve_map_assistant.py", "--auth-url", "http://127.0.0.1:8000/dt-back-auth/api/get/user-context"]
        server_vars = {key: "" for key in serve_map_assistant.os.environ if key.startswith("MAP_ASSISTANT_")}
        with patch.object(sys, "argv", argv), redirect_stdout(StringIO()) as stdout, \
                patch.dict(serve_map_assistant.os.environ, server_vars), \
                patch.object(serve_map_assistant, "read_server_env", return_value={}), \
                patch.object(serve_map_assistant, "create_server") as server, \
                patch("app.infrastructure.schema_repository.SchemaRepository"), \
                patch("app.retrieval.schema_knowledge.SchemaKnowledge.build_index"), \
                patch("app.agent.knowledge_answer.create_knowledge_index") as index, \
                patch("app.llm.llama_server.LlamaServer") as llama:
            index.return_value.search.return_value = []
            serve_map_assistant.main()
            server.assert_called_once()
            index.assert_called_once_with()
            llama.assert_called_once_with("A", request_timeout=serve_map_assistant.INFERENCE_TIMEOUT)
            handler = server.call_args.kwargs["plan"]
            body = {"text": "What does sunlight analysis show?", "surface": "map",
                    "state": {"assetServiceOpen": False, "selectedCity": None, "today": "2026-12-11"},
                    "catalog": {"layers": [], "basemaps": [], "services": []}}
            self.assertEqual(handler(body), {"decision": "no_answer", "steps": [], "candidates": [], "reason": "no_source"})
            index.return_value.search.assert_called_once_with(body["text"], k=3)
            self.assertIn("(planner + knowledge)", stdout.getvalue())

    def test_local_settings_load_without_changing_process_environment(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "server-settings.txt"
            path.write_text(
                "# Local configuration\n"
                "MAP_ASSISTANT_AUTH_URL=http://127.0.0.1:8000/api/get/user-context\n"
                "export MAP_ASSISTANT_SCHEMA_POSTGRES = local-dev\n"
                "MAP_ASSISTANT_POSTGRES_DSN=\"host=localhost dbname=sample password='a # b=c'\"\n"
                "MAP_ASSISTANT_SCHEMA_SCOPE=knowledge/schema/scope.json\n"
                "MAP_ASSISTANT_PORT=8123\n",
                encoding="utf-8-sig",
            )
            args = serve_map_assistant.parse_server_args([], env_file=path, environ={})
            self.assertEqual(args.schema_postgres, "local-dev")
            self.assertEqual(args.postgres_dsn, "host=localhost dbname=sample password='a # b=c'")
            self.assertEqual(args.schema_scope, serve_map_assistant.SERVER_ROOT / "knowledge/schema/scope.json")
            self.assertEqual(args.auth_url, "http://127.0.0.1:8000/api/get/user-context")
            self.assertEqual(args.port, 8123)

    def test_cli_and_process_settings_override_local_file(self):
        local = {"MAP_ASSISTANT_AUTH_URL": "http://localhost/api/get/user-context",
                 "MAP_ASSISTANT_SCHEMA_POSTGRES": "local-dev", "MAP_ASSISTANT_POSTGRES_DSN": "dbname=sample",
                 "MAP_ASSISTANT_SCHEMA_SCOPE": "knowledge/schema/scope.json", "MAP_ASSISTANT_PORT": "ignored"}
        with patch.object(serve_map_assistant, "read_server_env", return_value=local):
            args = serve_map_assistant.parse_server_args(["--schema-ddl", "other.sql", "--port", "0"],
                                                         environ={"MAP_ASSISTANT_POSTGRES_DSN": ""})
            self.assertEqual(args.schema_ddl, Path("other.sql"))
            self.assertIsNone(args.schema_postgres)
            self.assertIsNone(args.schema_scope)
            self.assertEqual(args.postgres_dsn, "")
            self.assertEqual(args.port, 0)
            args = serve_map_assistant.parse_server_args([], environ={"MAP_ASSISTANT_SCHEMA_DDL": "process.sql",
                                                                     "MAP_ASSISTANT_PORT": "8200"})
            self.assertIsNone(args.schema_postgres)
            self.assertEqual(args.schema_ddl, serve_map_assistant.SERVER_ROOT / "process.sql")
            self.assertEqual(args.port, 8200)

    def test_malformed_local_setting_does_not_print_its_contents(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "server-settings.txt"
            path.write_text("MAP_ASSISTANT_POSTGRES_DSN='sample-only-secret\n", encoding="utf-8")
            with redirect_stderr(StringIO()) as stderr, self.assertRaises(SystemExit) as failure:
                serve_map_assistant.parse_server_args([], env_file=path, environ={})
            self.assertEqual(failure.exception.code, 2)
            self.assertIn("line 1", stderr.getvalue())
            self.assertNotIn("sample-only-secret", stderr.getvalue())

    def test_cli_rejects_removed_engine_flags(self):
        argv = ["serve_map_assistant.py", "--auth-url", "http://127.0.0.1:8000/dt-back-auth/api/get/user-context"]
        for flag in (("--engine", "v3"), ("--mode", "hybrid"), ("--device", "cpu"),
                            ("--base", "local"), ("--checkpoint", "local"), ("--knowledge",)):
            with self.subTest(flag=flag), patch.object(sys, "argv", argv + list(flag)), \
                    redirect_stderr(StringIO()) as stderr, self.assertRaises(SystemExit) as failure:
                serve_map_assistant.main()
            self.assertEqual(failure.exception.code, 2)
            self.assertIn(flag[0], stderr.getvalue())


class OfflineEvaluatorCompatibilityTest(unittest.TestCase):
    def test_legacy_parser_and_boundary_imports(self):
        from tools.serve_map_assistant import has_target_boundary, parse_answer

        self.assertEqual(parse_answer(VALID_REPLY), json.loads(VALID_REPLY))
        self.assertTrue(has_target_boundary(TEXT, "메디나 빌딩"))
        self.assertFalse(has_target_boundary(TEXT, "제다 빌딩"))
        self.assertIsNone(parse_answer('{"intent":"HIDE_LAYER",' + VALID_REPLY[1:]))

    def test_trusted_rule_skips_the_model(self):
        from tools.hybrid_map_assistant import predict

        model = Mock()
        self.assertEqual(json.loads(predict(TEXT, "hybrid", model)), json.loads(VALID_REPLY))
        model.assert_not_called()

    def test_model_reply_is_repaired(self):
        from tools.hybrid_map_assistant import predict

        text = "Show Cedar Valley."
        model = Mock(return_value='{"intent":"SHOW_LAYER","target":{"kind":"named","text":"cedar valley"}}')
        self.assertEqual(json.loads(predict(text, "hybrid", model)), {
            "intent": "SHOW_LAYER",
            "target": {"kind": "named", "text": "Cedar Valley"},
        })
        model.assert_called_once_with(text)


class ModelApiTest(unittest.TestCase):
    def start(self, server):
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 3)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server.server_port

    def post(self, port, data, token="valid", *, path="/plan", **headers):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            values = {"Content-Type": "application/json", **headers}
            if token is not None:
                values["Cookie"] = f"JWT-TOKEN={token}; XSRF-TOKEN=other"
            connection.request("POST", path, json.dumps(data, ensure_ascii=False).encode("utf-8"), values)
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    @staticmethod
    def verify(token):
        if token != "valid":
            raise ApiError(401, "unauthorized")

    def test_authentication_uses_the_trusted_context_before_inference(self):
        seen = []
        prompts = []

        class AuthHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                cookie = self.headers.get("Cookie")
                seen.append((self.path, cookie))
                valid = cookie == "JWT-TOKEN=valid"
                context = {"code": 200, "data": {"member": {"memberId": 1}, "account": {"email": "test@example.invalid"}}}
                body = json.dumps(context if valid else {"code": 401}).encode()
                self.send_response(200 if valid else 401)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                pass

        auth_port = self.start(ThreadingHTTPServer(("127.0.0.1", 0), AuthHandler))
        path = "/dt-back-auth/api/get/user-context"
        verify = session_verifier(f"http://127.0.0.1:{auth_port}{path}")

        def plan(body):
            prompts.append(body["text"])
            return VALID_PLAN

        port = self.start(create_server(("127.0.0.1", 0), verify, plan=plan))
        self.assertEqual(self.post(port, {"text": TEXT}, token=None)[0], 401)
        self.assertEqual(self.post(port, {"text": TEXT}, token="invalid")[0], 401)
        self.assertEqual(self.post(port, {"text": TEXT}), (200, VALID_PLAN))
        self.assertEqual(prompts, [TEXT])
        self.assertEqual(seen, [(path, "JWT-TOKEN=invalid"), (path, "JWT-TOKEN=valid")])

    def test_invalid_requests_are_rejected_before_inference(self):
        port, llama, _, body = self.setup_planner()
        self.assertEqual(self.post(port, {**body, "memberId": 10})[0], 400)
        self.assertEqual(self.post(port, {**body, "text": "a" * 257})[0], 400)
        self.assertEqual(self.post(port, body, **{"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.post(port, body, **{"Content-Type": "text/plain"})[0], 415)
        llama.complete.assert_not_called()

    def test_inspection_requires_an_approved_admin_and_leaves_chat_available(self):
        members = {
            "admin": {"primaryType": "ADMIN", "approvalState": 1, "effectiveCity": None},
            "restricted-admin": {"primaryType": "ADMIN", "approvalState": 1, "effectiveCity": "002001"},
            "pending-admin": {"primaryType": "ADMIN", "approvalState": 0, "effectiveCity": None},
            "user": {"primaryType": "USER", "approvalState": 1, "effectiveCity": "002001"},
        }

        class AuthHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                member = members.get(self.headers.get("Cookie", "").removeprefix("JWT-TOKEN="))
                response = ({"code": 200, "data": {"member": {"memberId": 1, **member},
                                                   "account": {"email": "test@example.invalid"}}}
                            if member else {"code": 401})
                body = json.dumps(response).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                pass

        auth_port = self.start(ThreadingHTTPServer(("127.0.0.1", 0), AuthHandler))
        auth_url = f"http://127.0.0.1:{auth_port}/api/get/user-context"
        inspector = Mock()
        inspector.inspect.return_value = {"preview": None}
        plan = Mock(return_value=VALID_PLAN)
        knowledge = Mock()
        knowledge.run.return_value = {"definitions": []}
        port = self.start(create_server(("127.0.0.1", 0), session_verifier(auth_url), plan=plan, knowledge_admin=knowledge,
                                       inspector=inspector, verify_admin=session_verifier(auth_url, admin_only=True)))
        path = "/inspect"
        self.assertEqual(self.post(port, {"question": ""}, token=None, path=path)[0], 401)
        for token in ("pending-admin", "user"):
            self.assertEqual(self.post(port, {"question": ""}, token=token, path=path), (403, {"error": "admin_required"}))
        self.assertEqual(self.post(port, {"question": "a" * 257}, token="admin", path=path)[0], 400)
        self.assertEqual(self.post(port, {"question": ""}, token="admin", path=path, **{"Sec-Fetch-Site": "cross-site"})[0], 403)
        inspector.inspect.assert_not_called()
        self.assertEqual(self.post(port, {"question": " Makkah "}, token="admin", path=path), (200, {"preview": None}))
        inspector.inspect.assert_called_once_with("Makkah", frozenset({"002001", "003001"}))
        self.assertEqual(self.post(port, {"question": ""}, token="restricted-admin", path=path)[0], 200)
        inspector.inspect.assert_called_with("", frozenset({"002001"}))
        plan.assert_not_called()
        path = "/admin/knowledge/list"
        self.assertEqual(self.post(port, {}, token=None, path=path)[0], 401)
        for token in ("pending-admin", "user"):
            self.assertEqual(self.post(port, {}, token=token, path=path), (403, {"error": "admin_required"}))
        self.assertEqual(self.post(port, {}, token="admin", path=path, **{"Sec-Fetch-Site": "cross-site"})[0], 403)
        knowledge.run.assert_not_called()
        self.assertEqual(self.post(port, {}, token="admin", path=path), (200, {"definitions": []}))
        knowledge.run.assert_called_once_with("list", {}, 1)
        for code, status in (("invalid_input", 400), ("not_found", 404), ("revision_conflict", 409), ("unavailable", 503)):
            knowledge.run.side_effect = KnowledgeError(code)
            self.assertEqual(self.post(port, {}, token="admin", path=path), (status, {"error": code}))
        self.assertEqual(self.post(port, {"text": TEXT}, token="user"), (200, VALID_PLAN))

    def test_live_snapshot_is_shared_by_recommendations_and_inspection(self):
        from app.infrastructure.live_schema import LiveSchema
        from app.infrastructure.postgres_schema import PostgresUnavailable

        scope = {"domains": [{"id": "permits", "title": {"ko": "인허가", "en": "Permits", "ar": "تراخيص"},
                              "tables": ["planning.permits"]}]}
        erd = {"tables": [{"name": "planning.permits", "comment": "Permits",
                           "columns": [{"name": "permit_id", "type": "integer", "pk": True}],
                           "primaryKey": ["permit_id"], "uniqueKeys": []}],
               "relations": [], "source": {"kind": "postgres", "id": "permit-dev", "status": "ready"}}
        connector = Mock(source_id="permit-dev")
        connector.read.side_effect = [erd, PostgresUnavailable(), erd]

        def make_plan(schema):
            return lambda _body: {"domains": list(schema.layer.domains)}

        live = LiveSchema(connector, scope, make_plan, statistics_enabled=False, refresh_seconds=60)
        live.refresh()
        admin = Mock(return_value=frozenset({"002001"}))
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=None,
                                       verify_admin=admin, live_schema=live))
        self.assertEqual(self.post(port, {}, path="/suggestions", token=None)[0], 401)
        _, suggestions = self.post(port, {}, path="/suggestions")
        self.assertEqual([item["en"] for item in suggestions["questions"]], ["What fields does the Permits data have?"])
        _, inspection = self.post(port, {"question": ""}, path="/inspect")
        self.assertEqual(inspection["source"]["id"], "permit-dev")
        self.assertEqual(inspection["erd"]["tables"][0]["name"], "planning.permits")
        self.assertEqual(inspection["semanticDomains"][0]["id"], "permits")
        self.assertIsNone(inspection["mapper"])
        self.assertEqual(self.post(port, {}, path="/plan"), (200, {"domains": ["permits"]}))
        live.refresh()
        self.assertEqual(self.post(port, {}, path="/suggestions"), (200, {"questions": []}))
        _, inspection = self.post(port, {"question": "How many parks are in Makkah?"}, path="/inspect")
        self.assertEqual(inspection["source"]["status"], "stale")
        self.assertEqual(inspection["erd"]["tables"][0]["name"], "planning.permits")
        self.assertEqual(inspection["preview"], {"status": "source_unavailable"})
        self.assertEqual(self.post(port, {}, path="/plan"), (200, {"domains": []}))
        self.assertEqual(self.post(port, {"question": "", "refresh": True}, path="/inspect", token=None)[0], 401)
        self.assertEqual(self.post(port, {"question": "", "refresh": "true"}, path="/inspect")[0], 400)
        self.assertEqual(connector.read.call_count, 2)
        _, inspection = self.post(port, {"question": "", "refresh": True}, path="/inspect")
        self.assertEqual(inspection["source"]["status"], "ready")
        self.assertEqual(len(inspection["erd"]["tables"]), 1)
        self.assertTrue(inspection["suggestedQuestions"])
        self.assertEqual(connector.read.call_count, 3)

    def test_diagnostics_follow_the_conditions_that_answers_use(self):
        from app.agent.runner import AgentRunner
        from app.api.routes import Cities
        from app.infrastructure.live_schema import LiveSchema
        from app.infrastructure.postgres_schema import PostgresUnavailable

        def erd(column):
            return {"tables": [{"name": "ncdt.asset_park", "comment": None, "primaryKey": [], "uniqueKeys": [],
                                "columns": [{"name": column, "type": "integer", "pk": False}]}],
                    "relations": [], "source": {"kind": "postgres", "id": "ast", "version": column, "status": "ready"}}

        scope = {"domains": [{"id": "asset-park", "title": {"ko": "공원", "en": "Parks", "ar": "حدائق"},
                              "tables": ["ncdt.asset_park"]}]}
        connector = Mock(source_id="ast")
        connector.read.side_effect = [erd("classification"), PostgresUnavailable()]
        live = LiveSchema(connector, scope, lambda _schema: Mock(), statistics_enabled=True, refresh_seconds=60)
        live.refresh()
        runner = AgentRunner()

        def fail(ctx):
            ctx.step("park_statistics", Mock(side_effect=TimeoutError))

        runner.run("asset-insight", fail)
        tools = Mock()
        off = {"bvd-statistics"}
        tools.enabled.side_effect = lambda app: app not in off
        tools.subjects.return_value = frozenset()
        cards = Mock(return_value={"reviewed": 3, "pending": []})
        admin = Mock(return_value=Cities({"003001"}, 1, {"bvd": {"003001"}}))
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=None, verify_admin=admin, live_schema=live,
                                       agent_runner=runner, app_tools=tools, park_statistics=Mock(), card_status=cards,
                                       menu_paths={"asset": "asset"}))

        def inspect(question=""):
            status, body = self.post(port, {"question": question}, path="/inspect")
            self.assertEqual(status, 200)
            return body["diagnostics"]

        data = inspect()
        checks = {name: item["checks"] for name, item in data["capabilities"].items()}
        # The lower-case column fails the park definition, but the app API still counts the parks.
        self.assertEqual(checks["parkCount"], {"assetApi": True, "schemaReady": True, "parkTables": True,
                                               "parkDefinition": True, "cityAccess": True})
        self.assertEqual(checks["licenses"], {"bvdApi": True, "cityAccess": True})
        self.assertEqual(checks["redZone"], {"bvdApi": False, "modelChoice": False, "cityAccess": False})
        self.assertEqual([data["capabilities"][name]["menu"] for name in ("parkCount", "licenses")], [True, False])
        self.assertEqual((data["runs"][0]["error"], data["runs"][0]["failedStep"]), ("timeout", "park_statistics"))
        self.assertNotIn("skill", data["runs"][0])
        self.assertIsNone(data["retrieval"])
        self.assertEqual(inspect("메디나에 공원이 몇 개 있어?")["retrieval"]["method"], "api")
        self.assertEqual(inspect("메카에 공원이 몇 개 있어?")["retrieval"]["reason"], "city_forbidden")
        self.assertEqual(inspect("공원이 몇 개 있어?")["retrieval"]["reason"], "cityRequired")
        # The word rules of /agent/run come before the schema route.
        for question, tool in (("메디나 지자체별 공원 개수 보여줘", "query_assets"),
                               ("메디나 인허가 건물은 몇 개야?", "building_license_status")):
            self.assertEqual(inspect(question)["retrieval"], {"route": "tool", "tool": tool})
        off.add("asset")
        without_app = inspect("공원이 몇 개 있어?")
        self.assertEqual(without_app["retrieval"]["reason"], "countUnavailable")
        self.assertEqual([name for name, ok in without_app["capabilities"]["parkCount"]["checks"].items() if not ok], ["assetApi"])
        off.remove("asset")
        cards.side_effect = ValueError
        self.assertIsNone(inspect()["cards"])
        live.refresh()
        stale = inspect("메디나에 공원이 몇 개 있어?")
        self.assertFalse(stale["capabilities"]["parkCount"]["checks"]["schemaReady"])
        self.assertTrue(all(stale["capabilities"]["facilityCounts"]["checks"].values()))
        self.assertIsNone(stale["retrieval"])
        live.current = live.empty  # nothing was collected, so a park question does not reach the count
        self.assertFalse(inspect()["capabilities"]["parkCount"]["checks"]["parkTables"])

    def test_authentication_redirect_does_not_forward_the_session(self):
        requested = []

        class AuthHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                requested.append(self.path)
                self.send_response(302)
                self.send_header("Location", "/redirected")
                self.end_headers()

            def log_message(self, *_args):
                pass

        auth_port = self.start(ThreadingHTTPServer(("127.0.0.1", 0), AuthHandler))
        path = "/api/get/user-context"
        verify = session_verifier(f"http://127.0.0.1:{auth_port}{path}")
        with self.assertRaises(ApiError) as failure:
            verify("valid")
        self.assertEqual(failure.exception.code, "auth_unavailable")
        self.assertEqual(requested, [path])

    def test_park_statistics_in_default_plan_checks_scope_and_uses_the_live_response(self):
        auth_path = "/api/get/user-context"
        stats_path = "/dtcloud-partner/asset/api/asset/statistics"
        menu_path = "/asset-analysis/preview"
        upstream_result = {"code": 200, "data": [{"cnt": 11}, {"cnt": 3}]}
        stats_requests, unexpected = [], []
        behavior = {"redirect": False}

        class UpstreamHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                url = urlsplit(self.path)
                cookie = self.headers.get("Cookie")
                if url.path == auth_path:
                    can_read = cookie != "JWT-TOKEN=denied"
                    member = {"memberId": 1, "primaryType": "USER", "approvalState": 1, "effectiveCity": "003001"}
                    response = {"code": 200, "data": {"member": member, "account": {"email": "test@example.invalid"},
                                                       "role": {"menus": [{"remotePath": menu_path, "canRead": can_read}]}}}
                elif url.path == stats_path:
                    stats_requests.append((parse_qs(url.query), cookie))
                    if behavior["redirect"]:
                        self.send_response(302)
                        self.send_header("Location", "/forwarded")
                        self.end_headers()
                        return
                    response = upstream_result
                else:
                    unexpected.append(url.path)
                    response = {"code": 404}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())

            def log_message(self, *_args):
                pass

        upstream_port = self.start(ThreadingHTTPServer(("127.0.0.1", 0), UpstreamHandler))
        base = f"http://127.0.0.1:{upstream_port}"
        verify = session_verifier(base + auth_path, menu_paths={"asset": menu_path})
        statistics = ParkStatistics(ToolExecutor(
            load_apps(), {"asset": base + stats_path.removesuffix("/api/asset/statistics")}, base + auth_path,
            opener=build_opener(ProxyHandler({}), serve_map_assistant.NoRedirect())))
        model, index = Mock(), Mock()
        handler = serve_map_assistant.create_plan(model, index)
        port = self.start(create_server(("127.0.0.1", 0), verify, plan=handler, park_statistics=statistics))
        body = {"text": "메디나에 공원이 몇 개야?", "surface": "map",
                "state": {"assetServiceOpen": False, "selectedCity": None, "today": "2026-12-14"},
                "catalog": {"layers": [], "basemaps": [], "services": []}}

        status, result = self.post(port, body)
        self.assertEqual(status, 200)
        self.assertIn("14건", result["answer"])
        self.assertIn("UTC", result["answer"])
        self.assertEqual(result["sources"][0]["id"], "park-statistics")
        self.assertEqual(result["steps"], [])
        self.assertEqual(stats_requests, [({"amanaCode": ["003001"], "assetType": ["park"]}, "JWT-TOKEN=valid")])

        for data, credential in (({**body, "text": "How many parks are there in Makkah?"}, "valid"), (body, "denied")):
            _, denied = self.post(port, data, token=credential)
            self.assertEqual(denied["decision"], "answer")
        self.post(port, {**body, "text": "How many private parks are in Madinah?"})
        self.assertEqual(len(stats_requests), 1)

        upstream_result["data"] = [{"cnt": 0}]
        _, zero = self.post(port, body)
        self.assertIn("0건", zero["answer"])
        upstream_result["data"] = []
        _, empty = self.post(port, body)
        self.assertIn("자료가 없습니다", empty["answer"])
        upstream_result["data"] = [{"cnt": True}]
        _, invalid = self.post(port, body)
        self.assertIn("불러오지 못했습니다", invalid["answer"])
        behavior["redirect"] = True
        self.post(port, body)
        self.assertEqual(unexpected, [])
        model.complete.assert_not_called()
        index.search.assert_not_called()

    def test_park_statistics_cannot_use_a_different_origin(self):
        with self.assertRaisesRegex(ValueError, "asset"):
            ToolExecutor(load_apps(), {"asset": "http://assets.example:8001"},
                         "http://auth.example:8000/api/get/user-context", opener=Mock())
        # Local development: both on loopback may use different ports.
        ToolExecutor(load_apps(), {"asset": "http://127.0.0.1:8001"},
                     "http://localhost:8000/api/get/user-context", opener=Mock())

    def test_park_access_does_not_treat_missing_city_or_menu_as_global_read(self):
        member = {"primaryType": "USER", "approvalState": 1, "effectiveCity": "003001"}
        role = {"menus": [{"remotePath": "/asset", "canRead": True}]}
        self.assertEqual(allowed_cities(member, role, "/asset"), {"003001"})
        for incomplete_member, supplied_role, path in (
            ({**member, "effectiveCity": None}, role, "/asset"),
            ({**member, "approvalState": 0}, role, "/asset"),
            (member, role, "/different-menu"),
            (member, {}, "/asset"),
            (member, role, None),
        ):
            with self.subTest(member=incomplete_member, path=path):
                self.assertEqual(allowed_cities(incomplete_member, supplied_role, path), frozenset())
        admin = {"primaryType": "ADMIN", "approvalState": 1, "effectiveCity": None}
        self.assertEqual(allowed_cities(admin, {}, None), {"002001", "003001"})

    def test_timeout_and_concurrent_requests_leave_the_slot_reusable(self):
        started = Event()
        release = Event()

        def plan(body):
            if body["text"] == "timeout":
                raise TimeoutError()
            if body["text"] == "busy":
                started.set()
                release.wait(2)
            return VALID_PLAN

        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=plan))
        self.assertEqual(self.post(port, {"text": "timeout"}), (504, {"error": "timeout"}))
        replies = []
        worker = Thread(target=lambda: replies.append(self.post(port, {"text": "busy"})), daemon=True)
        worker.start()
        try:
            self.assertTrue(started.wait(2))
            self.assertEqual(self.post(port, {"text": TEXT}), (503, {"error": "busy"}))
        finally:
            release.set()
            worker.join(3)
        self.assertEqual(replies[0][0], 200)
        self.assertEqual(self.post(port, {"text": TEXT})[0], 200)

    def setup_planner(self):
        from app.agent.map_planner import Planner
        from app.tools.registry import Registry

        features = list(Registry.load().features)
        for tool, fields in (
            ("terrain.setRange", [
                {"name": "meters", "type": "number", "min": 1, "max": 1000, "description": "Height in meters"},
                {"name": "day", "type": "date", "description": "Analysis day"},
                {"name": "time", "type": "time", "description": "Start time"},
            ]),
            ("terrain.testClear", []),
        ):
            features.append({"id": tool, "surface": "terrain", "safety": "readOnly", "status": "wired",
                             "input": fields, "title": {"en": "Terrain tool"}})
        llama = Mock()
        encoder = Mock()
        encoder.encode.side_effect = lambda names, _prefix: names
        encoder.scores.side_effect = lambda _text, names: [1.0 if name == "Library" else -1.0 for name in names]
        planner = Planner(llama, examples=[], encoder=encoder, registry=Registry(features))
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=planner.plan))
        body = {"text": "Show the Library and switch to Satellite", "surface": "map",
                "state": {"assetServiceOpen": False, "selectedCity": None, "today": "2028-02-29"},
                "catalog": {"layers": [{"key": "L1", "names": ["Library"]}]
                            + [{"key": f"X{i}", "names": [f"Tower {i}"]} for i in range(9)],
                            "basemaps": [{"key": "B1", "names": ["Satellite"]}], "services": []}}
        return port, llama, encoder, body

    @staticmethod
    def fake_plan(llama, steps=(), decision="plan", candidates=()):
        reply = {"decision": decision, "steps": list(steps), "candidates": list(candidates)}
        llama.complete.return_value = SimpleNamespace(reply=json.dumps(reply))
        return reply

    def setup_real_catalog_planner(self, ranked_keys):
        from app.agent.map_planner import Planner

        fixture = Path(__file__).with_name("fixtures") / "real_catalog_20261209.json"
        body = json.loads(fixture.read_text(encoding="utf-8"))
        layers = {item["key"]: item for item in body["catalog"]["layers"]}
        llama = Mock()
        planner = Planner(llama, examples=[])
        planner.candidates = Mock(return_value=[layers[key] for key in ranked_keys])
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=planner.plan))
        return port, llama, body

    def test_plan_corrects_wrong_layer_city_using_candidate_order(self):
        port, llama, body = self.setup_real_catalog_planner(["45", "30", "44"])
        for text, tool in (("메디나 빌딩 보여줘", "layer.show"), ("Hide Madinah Buildings", "layer.hide"),
                           ("انتقل إلى مباني المدينة المنورة", "layer.flyTo"),
                           ("ةرونملا ةنيدملا ينابم ضرعا", "layer.show")):
            with self.subTest(tool=tool):
                self.fake_plan(llama, [{"tool": tool, "args": {"layer": "44"}}])
                self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, {
                    "decision": "plan", "steps": [{"tool": tool, "args": {"layer": "45"}}], "candidates": [],
                }))

    def test_plan_rejects_wrong_city_without_a_matching_candidate(self):
        port, llama, body = self.setup_real_catalog_planner(["44", "38", "51"])
        self.fake_plan(llama, [{"tool": "layer.show", "args": {"layer": "44"}}])
        self.assertEqual(self.post(port, {**body, "text": "메디나 빌딩 보여줘"}, path="/plan"),
                         (502, {"error": "invalid_reply"}))

    def test_plan_does_not_substitute_a_different_layer_type_in_the_same_city(self):
        port, llama, body = self.setup_real_catalog_planner(["30", "44"])
        body["catalog"]["layers"] = [item for item in body["catalog"]["layers"] if item["key"] != "45"]
        self.fake_plan(llama, [{"tool": "layer.show", "args": {"layer": "30"}}])
        for text in ("메디나 빌딩을 보여줘", "Show Madinah Buildings", "اعرض مباني المدينة المنورة"):
            with self.subTest(text=text):
                self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, {
                    "decision": "ask_user", "steps": [], "candidates": [],
                }))
        llama.complete.assert_not_called()

    def test_plan_checks_duplicate_layer_names_before_candidate_ranking(self):
        port, llama, body = self.setup_real_catalog_planner(["51"])
        for key in ("atlas-a", "atlas-b"):
            body["catalog"]["layers"].append({"key": key, "names": ["Atlas Survey"]})
        self.fake_plan(llama, [{"tool": "layer.show", "args": {"layer": "atlas-a"}}])
        self.assertEqual(self.post(port, {**body, "text": "Show Atlas Survey"}, path="/plan"), (200, {
            "decision": "ask_user", "steps": [], "candidates": [],
        }))
        llama.complete.assert_not_called()

    def test_plan_asks_for_an_unspecified_basemap_and_keeps_explicit_selection(self):
        port, llama, body = self.setup_real_catalog_planner([])
        expected = self.fake_plan(llama, [{"tool": "basemap.select", "args": {"basemap": "77"}}])
        for text in ("배경 지도를 바꿔줘", "Switch the basemap", "غيّر خريطة الأساس"):
            with self.subTest(text=text):
                self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, {
                    "decision": "ask_user", "steps": [], "candidates": [],
                }))
        llama.complete.assert_not_called()
        self.assertEqual(self.post(port, {**body, "text": "Switch the basemap to satellite"}, path="/plan"),
                         (200, expected))
        llama.complete.assert_called_once()

    def test_plan_leaves_hypothetical_questions_without_map_actions(self):
        port, llama, body = self.setup_real_catalog_planner(["45"])
        self.fake_plan(llama, [{"tool": "layer.hide", "args": {"layer": "45"}}])
        for text in ("메디나 빌딩을 숨기면 어떻게 돼?", "What would happen if I hide Madinah Buildings?",
                     "ماذا يحدث إذا أخفيت مباني المدينة المنورة؟"):
            with self.subTest(text=text):
                self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, {
                    "decision": "no_action", "steps": [], "candidates": [],
                }))
        llama.complete.assert_not_called()

    def test_plan_opens_only_the_named_service_for_an_open_only_request(self):
        port, llama, body = self.setup_real_catalog_planner([])
        sunlight = next(item for item in body["catalog"]["services"] if "Shadow Analysis" in item["names"])
        sunlight["sunlight"] = True
        opened = {"tool": "service.open", "args": {"service": sunlight["key"]}}
        settings = {"tool": "sunlight.setGrid", "args": {"size": "5"}}
        compound = self.fake_plan(llama, [opened, settings])
        for text in ("일조 분석을 열어줘", "Open Shadow Analysis", "افتح تحليل ضوء الشمس"):
            with self.subTest(text=text):
                self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, {
                    "decision": "plan", "steps": [opened], "candidates": [],
                }))
        llama.complete.assert_not_called()
        self.assertEqual(self.post(port, {**body, "text": "일조 분석 열고 격자를 5로 설정해줘"}, path="/plan"),
                         (200, compound))
        llama.complete.assert_called_once()

    def test_single_service_close_resolves_exact_and_current_panel_without_model(self):
        port, llama, body = self.setup_real_catalog_planner([])
        sunlight = next(item["key"] for item in body["catalog"]["services"] if item.get("sunlight"))
        slope = next(item["key"] for item in body["catalog"]["services"] if item.get("terrainMenu") == "slope")
        state = {**body["state"], "openServiceKey": sunlight}
        expected = {"decision": "plan", "steps": [{"tool": "service.close", "args": {"service": sunlight}}],
                    "candidates": []}
        for text in ("Close Shadow Analysis", "أغلق تحليل ضوء الشمس", "분석 창 닫아줘", "닫아줘", "close it"):
            with self.subTest(text=text):
                self.assertEqual(self.post(port, {**body, "state": state, "text": text}), (200, expected))
        for key in (None, slope, "missing"):
            with self.subTest(key=key):
                self.assertEqual(self.post(port, {**body, "state": {**state, "openServiceKey": key},
                                                  "text": "Close the sunlight analysis"}),
                                 (200, {"decision": "no_action", "steps": [], "candidates": []}))
        llama.complete.assert_not_called()

    def test_close_only_discards_service_open_and_keeps_map_shadow_action(self):
        port, llama, body = self.setup_real_catalog_planner([])
        slope = next(item["key"] for item in body["catalog"]["services"] if item.get("terrainMenu") == "slope")
        opened = {"tool": "service.open", "args": {"service": slope}}
        shadow = {"tool": "map.setShadows", "args": {"enabled": "false"}}
        self.fake_plan(llama, [opened])
        self.assertEqual(self.post(port, {**body, "text": "경사도 분석 꺼줘"}),
                         (200, {"decision": "no_action", "steps": [], "candidates": []}))
        self.fake_plan(llama, [opened, shadow])
        self.assertEqual(self.post(port, {**body, "text": "그림자 꺼줘"}),
                         (200, {"decision": "plan", "steps": [shadow], "candidates": []}))

    def test_close_schema_and_reply_allow_only_the_current_service(self):
        port, llama, body = self.setup_real_catalog_planner([])
        sunlight = next(item["key"] for item in body["catalog"]["services"] if item.get("sunlight"))
        slope = next(item["key"] for item in body["catalog"]["services"] if item.get("terrainMenu") == "slope")
        body = {**body, "text": "일조 분석 닫고 경사도 분석 열어줘"}
        opened = {"tool": "service.open", "args": {"service": slope}}
        close = {"tool": "service.close", "args": {"service": sunlight}}
        expected = self.fake_plan(llama, [close, opened])
        current = {**body, "state": {**body["state"], "openServiceKey": sunlight}}
        self.assertEqual(self.post(port, current), (200, expected))
        messages, schema = llama.complete.call_args.args
        formats = {item["properties"]["tool"]["enum"][0]: item["properties"]["args"]["properties"]
                   for item in schema["properties"]["steps"]["items"]["anyOf"]}
        self.assertEqual(formats["service.close"]["service"]["enum"], [sunlight])
        self.assertIn("use service.close with openServiceKey", messages[0]["content"])
        self.assertIn("openServiceKey", messages[-1]["content"])
        invalid_close = {"tool": "service.close", "args": {"service": slope}}
        self.fake_plan(llama, [invalid_close])
        self.assertEqual(self.post(port, current), (200, {"decision": "no_action", "steps": [], "candidates": []}))
        self.fake_plan(llama, [close])
        self.assertEqual(self.post(port, body), (200, {"decision": "no_action", "steps": [], "candidates": []}))
        omitted_messages, omitted_schema = llama.complete.call_args.args
        self.assertNotIn("service.close", json.dumps(omitted_schema))
        self.assertNotIn("openServiceKey", omitted_messages[-1]["content"])
        self.post(port, {**body, "state": {**body["state"], "openServiceKey": None}})
        self.assertEqual(llama.complete.call_args.args, (omitted_messages, omitted_schema))

    def test_single_close_alias_constrains_the_model_to_the_active_panel(self):
        port, llama, body = self.setup_real_catalog_planner([])
        sunlight = next(item["key"] for item in body["catalog"]["services"] if item.get("sunlight"))
        state = {**body["state"], "openServiceKey": sunlight, "activeSunlight": True}
        expected = self.fake_plan(llama, [{"tool": "service.close", "args": {"service": sunlight}}])
        self.assertEqual(self.post(port, {**body, "text": "일조 분석 종료해줘", "state": state}), (200, expected))
        props = llama.complete.call_args.args[1]["properties"]
        self.assertEqual(props["decision"]["enum"], ["plan"])
        self.assertEqual(props["steps"]["maxItems"], 1)
        [tool] = props["steps"]["items"]["anyOf"]
        self.assertEqual(tool["properties"]["tool"]["enum"], ["service.close"])
        self.assertEqual(tool["properties"]["args"]["properties"]["service"]["enum"], [sunlight])

    def test_open_service_key_type_and_length_are_validated(self):
        from app.agent.map_planner import PlanError, parse_body

        _, _, _, body = self.setup_planner()
        for key in ("service", None):
            with self.subTest(key=key):
                _, state, _ = parse_body({**body, "state": {**body["state"], "openServiceKey": key}})
                self.assertEqual(state.get("openServiceKey"), key)
        for key in (False, 12, [], {}, "", "a" * 65, " a", "a\n", "<service>"):
            with self.subTest(key=key), self.assertRaisesRegex(PlanError, "invalid_input"):
                parse_body({**body, "state": {**body["state"], "openServiceKey": key}})

    def test_service_close_commands_and_usage_questions_keep_their_knowledge_routes(self):
        from app.agent.knowledge_answer import route

        for text in ("일조 분석 꺼줘", "일조 분석 닫아줘", "일조 분석 종료해줘",
                     "Close the sunlight analysis", "أغلق تحليل ضوء الشمس"):
            with self.subTest(text=text):
                self.assertEqual(route(text, {}, {}), "plan")
        self.assertEqual(route("일조 분석은 어떻게 닫아?", {}, {}), "knowledge")

    def test_previous_layer_uses_the_session_key_instead_of_search_or_model(self):
        port, llama, body = self.setup_real_catalog_planner(["44"])
        self.fake_plan(llama, [{"tool": "layer.hide", "args": {"layer": "44"}}])
        state = {**body["state"], "lastShownLayerKey": "45"}
        for text, tool in (("방금 켠 레이어를 꺼줘", "layer.hide"),
                           ("아까 켠 거 다시 보여 주세요", "layer.show"),
                           ("방금 켠 레이어로 이동해줘", "layer.flyTo"),
                           ("Hide the layer you just showed", "layer.hide"),
                           ("أخفِ الطبقة التي عرضتها قبل قليل", "layer.hide")):
            with self.subTest(tool=tool):
                self.assertEqual(self.post(port, {**body, "state": state, "text": text}, path="/plan"), (200, {
                    "decision": "plan", "steps": [{"tool": tool, "args": {"layer": "45"}}], "candidates": [],
                }))
        llama.complete.assert_not_called()

    def test_previous_layer_asks_without_a_current_target_or_single_action(self):
        port, llama, body = self.setup_real_catalog_planner(["44"])
        active = {**body["state"], "lastShownLayerKey": "45"}
        for text, state in (
            ("방금 켠 레이어를 꺼줘", body["state"]),
            ("방금 켠 레이어를 꺼줘", {**active, "lastShownLayerKey": "no-longer-in-catalog"}),
            ("방금 켠 레이어는 끄지 마", active),
            ("방금 켠 레이어를 끄고 메카 빌딩을 켜줘", active),
            ("What happens if I hide the layer you just showed?", active),
        ):
            with self.subTest(text=text):
                self.assertEqual(self.post(port, {**body, "text": text, "state": state}, path="/plan"), (200, {
                    "decision": "ask_user", "steps": [], "candidates": [],
                }))
        llama.complete.assert_not_called()

    def test_previous_layer_rejects_malformed_keys(self):
        port, llama, body = self.setup_real_catalog_planner(["44"])
        for key in (45, None, [], "", " 45", "4\n5", "<45>", "x" * 65):
            with self.subTest(key=key):
                payload = {**body, "text": "방금 켠 레이어 꺼줘",
                           "state": {**body["state"], "lastShownLayerKey": key}}
                self.assertEqual(self.post(port, payload, path="/plan"), (400, {"error": "invalid_input"}))
        llama.complete.assert_not_called()

    def test_named_layer_request_uses_its_own_target_when_a_previous_layer_is_present(self):
        port, llama, body = self.setup_real_catalog_planner(["45", "44"])
        expected = self.fake_plan(llama, [{"tool": "layer.show", "args": {"layer": "45"}}])
        state = {**body["state"], "lastShownLayerKey": "44"}
        self.assertEqual(self.post(port, {**body, "state": state, "text": "메디나 빌딩 보여줘"}, path="/plan"),
                         (200, expected))
        llama.complete.assert_called_once()

    def test_plan_preserves_layers_without_an_unambiguous_city_mismatch(self):
        port, llama, body = self.setup_real_catalog_planner(["45", "44", "51"])
        for text, layer in (("메디나에서 Building Height 보여줘", "51"), ("Show the buildings", "44"),
                            ("메디나와 메카 빌딩 보여줘", "44"), ("메디나와 제다 빌딩 보여줘", "44"),
                            ("메디나 빌딩 보여줘", "45")):
            expected = self.fake_plan(llama, [{"tool": "layer.show", "args": {"layer": layer}}])
            self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, expected))

    def test_plan_rejects_unrequested_asset_stages(self):
        port, llama, body = self.setup_real_catalog_planner(["30"])
        asset = next(item["key"] for item in body["catalog"]["services"] if "Asset Analysis" in item["names"])
        show = {"tool": "layer.show", "args": {"layer": "30"}}
        open_asset = {"tool": "service.open", "args": {"service": asset}}
        select = {"tool": "asset.selectCity", "args": {"amana": "003001"}}
        body["state"]["assetServiceOpen"] = True
        for unexpected in (open_asset, select):
            self.fake_plan(llama, [show, unexpected])
            self.assertEqual(self.post(port, {**body, "text": "메디나 정사영상 켜줘"}, path="/plan"),
                             (502, {"error": "invalid_reply"}))
        for text in ("메디나 정사영상 켜고 확대해줘", "메디나 전체 보여줘", "모두 보여줘", "Show all in Madinah"):
            self.fake_plan(llama, [show, open_asset, select])
            self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"),
                             (502, {"error": "invalid_reply"}))
        _, schema = llama.complete.call_args.args
        tools = {item["properties"]["tool"]["enum"][0]: item["properties"]["args"]["properties"]
                 for item in schema["properties"]["steps"]["items"]["anyOf"]}
        self.assertIn("asset.selectCity", tools)
        self.assertIn("asset.setFacilityType", tools)
        self.assertIn("service", tools["service.open"])

    def test_plan_constrains_only_unambiguous_single_layer_commands(self):
        port, llama, body = self.setup_real_catalog_planner(["30", "45", "51"])
        show = {"tool": "layer.show", "args": {"layer": "30"}}
        zoom = {"tool": "map.zoomIn", "args": {}}
        combined = self.fake_plan(llama, [show, zoom])
        self.assertEqual(self.post(port, {**body, "text": "메디나 정사영상 켜줘"}, path="/plan"),
                         (502, {"error": "invalid_reply"}))
        _, schema = llama.complete.call_args.args
        steps = schema["properties"]["steps"]
        self.assertEqual((steps["minItems"], steps["maxItems"]), (1, 1))
        self.assertEqual(self.post(port, {**body, "text": "메디나 정사영상 켜고 확대해줘"}, path="/plan"),
                         (200, combined))
        neutral = self.fake_plan(llama, [{"tool": "layer.show", "args": {"layer": "51"}}, zoom])
        self.assertEqual(self.post(port, {**body, "text": "Show Building Height"}, path="/plan"), (200, neutral))

    def test_plan_allows_requested_asset_analysis_in_supported_languages(self):
        port, llama, body = self.setup_real_catalog_planner([])
        asset = next(item["key"] for item in body["catalog"]["services"] if "Asset Analysis" in item["names"])
        for text, city, facility in (("메카 학교 보여줘", "002001", "school"), ("메디나 병원 보여줘", "003001", "hospital"),
                                     ("Show parks in Madinah", "003001", "park"),
                                     ("اعرض المساجد في مكة", "002001", "mosque")):
            expected = self.fake_plan(llama, [
                {"tool": "service.open", "args": {"service": asset}},
                {"tool": "asset.selectCity", "args": {"amana": city}},
                {"tool": "asset.setFacilityType", "args": {"assetType": facility}},
            ])
            self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, expected))
        expected = self.fake_plan(llama, [{"tool": "service.open", "args": {"service": asset}}])
        for text in ("자산 분석 열어줘", "Open Asset Analysis", "افتح تحليل الأصول", "لوصألا ليلحت"):
            self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, expected))

    def test_plan_accepts_general_facility_terms_in_supported_languages(self):
        port, llama, body = self.setup_real_catalog_planner([])
        asset = next(item["key"] for item in body["catalog"]["services"] if "Asset Analysis" in item["names"])
        for text, city in (
            ("메디나 시설 전체 보여줘", "003001"), ("메디나 시설물 보여줘", "003001"),
            ("Show all facilities in Makkah", "002001"), ("Show the facility in Makkah", "002001"),
            ("اعرض جميع المرافق في مكة", "002001"), ("اعرض منشأة في مكة", "002001"),
            ("قفارملا", "002001"), ("ةأشنم", "002001"),
        ):
            expected = self.fake_plan(llama, [
                {"tool": "service.open", "args": {"service": asset}},
                {"tool": "asset.selectCity", "args": {"amana": city}},
                {"tool": "asset.setFacilityType", "args": {"assetType": "all"}},
            ])
            self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, expected))

    def test_plan_takes_no_action_when_all_facilities_plan_omits_opening_the_panel(self):
        port, llama, body = self.setup_real_catalog_planner([])
        text = "Show all facilities in Makkah"
        steps = [
            {"tool": "asset.selectCity", "args": {"amana": "002001"}},
            {"tool": "asset.setFacilityType", "args": {"assetType": "all"}},
        ]
        expected = self.fake_plan(llama, steps)
        body["state"]["assetServiceOpen"] = False
        self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"),
                         (200, {"decision": "no_action", "steps": [], "candidates": []}))
        self.assertEqual(self.post(port, {**body, "text": "Show all in Makkah"}, path="/plan"),
                         (502, {"error": "invalid_reply"}))
        self.fake_plan(llama, [*steps, {"tool": "map.zoomIn", "args": {}}])
        self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"),
                         (502, {"error": "invalid_reply"}))
        self.fake_plan(llama, steps)
        body["state"]["assetServiceOpen"] = True
        self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, expected))

    def test_plan_returns_a_valid_plan_and_uses_catalog_search(self):
        port, llama, encoder, body = self.setup_planner()
        result = self.fake_plan(llama, [
            {"tool": "layer.show", "args": {"layer": "L1"}},
            {"tool": "basemap.select", "args": {"basemap": "B1"}},
        ])
        self.assertEqual(self.post(port, body, token=None, path="/plan"), (401, {"error": "unauthorized"}))
        llama.complete.assert_not_called()
        self.assertEqual(self.post(port, body, path="/plan"), (200, result))
        encoder.encode.assert_called_once()
        encoder.scores.assert_called_once()
        messages, schema = llama.complete.call_args.args
        self.assertIn("today=2028-02-29", messages[-1]["content"])
        self.assertIn("meters (number 1..1000:", messages[0]["content"])
        tools = {entry["properties"]["tool"]["enum"][0]: entry["properties"]["args"]
                 for entry in schema["properties"]["steps"]["items"]["anyOf"]}
        self.assertEqual(tools["terrain.testClear"]["properties"], {})
        self.assertIn("pattern", tools["terrain.setRange"]["properties"]["meters"])

        asset_key = '["analysis",100,1]'
        body["text"] = "Open Asset Analysis and show Madinah parks"
        body["catalog"]["services"] = [{"key": asset_key, "names": ["Asset Analysis"]}]
        steps = [
            {"tool": "service.open", "args": {"service": asset_key}},
            {"tool": "asset.selectCity", "args": {"amana": "003001"}},
            {"tool": "asset.setFacilityType", "args": {"assetType": "park"}},
        ]
        expected = self.fake_plan(llama, steps)
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        self.fake_plan(llama, steps[1:])
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))

    def test_plan_rejects_bad_input_and_unknown_candidate(self):
        port, llama, _, body = self.setup_planner()
        for state in ({}, {**body["state"], "today": "2026-02-29"}):
            self.assertEqual(self.post(port, {**body, "state": state}, path="/plan"), (400, {"error": "invalid_input"}))
        self.assertEqual(self.post(port, {**body, "surface": []}, path="/plan"), (400, {"error": "invalid_input"}))
        self.assertEqual(self.post(port, {**body, "catalog": {}}, path="/plan"), (400, {"error": "invalid_input"}))
        self.assertEqual(self.post(port, {**body, "text": "x" * 65_536}, path="/plan"), (413, {"error": "invalid_input"}))
        llama.complete.assert_not_called()
        self.fake_plan(llama, [{"tool": "layer.show", "args": {"layer": "X8"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))

    def test_plan_validates_three_and_zero_arguments_against_registry(self):
        port, llama, _, body = self.setup_planner()
        args = {"meters": "1000", "day": "2028-02-29", "time": "23:59"}
        steps = [{"tool": "terrain.setRange", "args": args}, {"tool": "terrain.testClear", "args": {}}]
        expected = self.fake_plan(llama, steps)
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        for invalid in ({"meters": "1000.1"}, {"meters": "NaN"}, {"meters": 10}, {"time": "24:00"},
                        {"day": "2028-02-30"}, {"extra": "bad"}):
            self.fake_plan(llama, [{"tool": "terrain.setRange", "args": {**args, **invalid}}])
            self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))

    def test_plan_allows_refusal_without_steps_and_preserves_timeout(self):
        port, llama, _, body = self.setup_planner()
        self.fake_plan(llama, [{"tool": "terrain.testClear", "args": {}}], decision="refuse")
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))
        refusal = self.fake_plan(llama, decision="refuse")
        self.assertEqual(self.post(port, body, path="/plan"), (200, refusal))
        llama.complete.side_effect = TimeoutError()
        self.assertEqual(self.post(port, body, path="/plan"), (504, {"error": "timeout"}))
        llama.complete.side_effect = None
        self.assertEqual(self.post(port, body, path="/plan"), (200, refusal))

    def test_legacy_interpret_route_is_unavailable(self):
        plan = Mock(return_value=VALID_PLAN)
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=plan))
        self.assertEqual(self.post(port, {"text": TEXT}, path="/interpret"), (404, {"error": "not_found"}))
        plan.assert_not_called()
        self.assertEqual(self.post(port, {"text": TEXT}), (200, VALID_PLAN))

    def test_korean_move_spacing_produces_the_same_search_and_prompt(self):
        port, llama, encoder, body = self.setup_planner()
        body["catalog"]["layers"][0]["names"] = ["메카 빌딩", "Library"]
        expected = self.fake_plan(llama, [{"tool": "layer.flyTo", "args": {"layer": "L1"}}])
        canonical = "메카 빌딩으로 이동해 줘"
        for text in ("메카 빌딩으로 이동해줘", canonical):
            self.assertEqual(self.post(port, {**body, "text": text}, path="/plan"), (200, expected))
            self.assertTrue(llama.complete.call_args.args[0][-1]["content"].endswith(f"Message: {canonical}"))
        self.assertEqual(llama.complete.call_args_list[0], llama.complete.call_args_list[1])
        self.assertEqual([call.args[0] for call in encoder.scores.call_args_list], [canonical, canonical])

    def test_terrain_preview_uses_the_live_menu_key_and_active_panel(self):
        from app.agent.map_planner import Planner

        llama = Mock()
        planner = Planner(llama, examples=[])
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=planner.plan))
        key = '["analysis",10,22]'
        body = {"text": "토공량 분석을 열고 기준고를 120으로 설정해 줘", "surface": "map",
                "state": {"assetServiceOpen": False, "selectedCity": None, "today": "2026-12-09"},
                "catalog": {"layers": [], "basemaps": [],
                            "services": [{"key": key, "names": ["Cut and Fill", "토공량 분석"], "terrainMenu": "earthwork"}]}}
        steps = [{"tool": "service.open", "args": {"service": key}},
                 {"tool": "terrain.setBaseHeight", "args": {"meters": "120"}}]
        expected = self.fake_plan(llama, steps)
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        messages, _ = llama.complete.call_args.args
        self.assertFalse(any("EXAMPLE_EARTHWORK" in entry["content"] for entry in messages))
        self.assertTrue(any(entry["role"] == "assistant"
                            and json.loads(entry["content"])["steps"][0]["args"].get("service") == key
                            for entry in messages if entry["role"] == "assistant"))
        run = self.fake_plan(llama, [{"tool": "terrain.run", "args": {}}])
        body["text"] = "분석 실행해 줘"
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))
        body["state"]["activeTerrainMenu"] = "profile"
        self.assertEqual(self.post(port, body, path="/plan"), (200, run))
        body["text"] = "분석을 초기화해 줘"
        llama.complete.reset_mock()
        self.assertEqual(self.post(port, body, path="/plan"), (200, {
            "decision": "plan", "steps": [{"tool": "terrain.clear", "args": {}}], "candidates": [],
        }))
        llama.complete.assert_not_called()
        body["text"] = "서버 데이터를 지워 줘"
        refused = self.fake_plan(llama, decision="refuse")
        self.assertEqual(self.post(port, body, path="/plan"), (200, refused))
        llama.complete.assert_called_once()
        body["text"] = "기준고를 120으로 바꿔 줘"
        self.fake_plan(llama, steps[1:])
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))
        body["state"]["activeTerrainMenu"] = "earthwork"
        self.fake_plan(llama, [{"tool": "terrain.setBaseHeight", "args": {"meters": "9000.1"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))

    def test_sunlight_plan_uses_live_menu_and_valid_settings(self):
        from app.agent.map_planner import Planner

        llama = Mock()
        planner = Planner(llama, examples=[])
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=planner.plan))
        key = '["analysis",10,25]'
        body = {"text": "일조 분석 열고 내일 10시부터 15시, 격자 5로 설정해줘", "surface": "map",
                "state": {"assetServiceOpen": False, "selectedCity": None, "today": "2026-12-31"},
                "catalog": {"layers": [], "basemaps": [],
                            "services": [{"key": key, "names": ["일조 분석", "Sunlight Analysis"], "sunlight": True}]}}
        settings = [
            {"tool": "sunlight.setDate", "args": {"date": "2027-01-01"}},
            {"tool": "sunlight.setTimeRange", "args": {"start": "10:00", "end": "15:00"}},
            {"tool": "sunlight.setGrid", "args": {"size": "5"}},
        ]
        steps = [{"tool": "service.open", "args": {"service": key}}, *settings]
        expected = self.fake_plan(llama, steps)
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        messages, _ = llama.complete.call_args.args
        self.assertFalse(any("EXAMPLE_SUNLIGHT" in message["content"] for message in messages))
        preview = json.loads(messages[2]["content"])
        self.assertEqual(preview["steps"][0]["args"], {"service": key})
        self.assertIn("today=2026-12-31", messages[-1]["content"])
        self.assertIn("tomorrow=2027-01-01", messages[-1]["content"])
        self.fake_plan(llama, settings)
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))

        body["state"]["activeSunlight"] = True
        body["text"] = "분석 실행해줘"
        expected = self.fake_plan(llama, [{"tool": "sunlight.run", "args": {}}])
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        for text, tool, args in (
            ("2026-02-29로 설정해줘", "sunlight.setDate", {"date": "2026-02-29"}),
            ("24:00에서 10:00으로 설정해줘", "sunlight.setTimeRange", {"start": "24:00", "end": "10:00"}),
            ("15:00에서 10:00으로 설정해줘", "sunlight.setTimeRange", {"start": "15:00", "end": "10:00"}),
            ("격자 21로 설정해줘", "sunlight.setGrid", {"size": "21"}),
            ("격자 3.5로 설정해줘", "sunlight.setGrid", {"size": "3.5"}),
        ):
            with self.subTest(tool=tool, args=args):
                body["text"] = text
                self.fake_plan(llama, [{"tool": tool, "args": args}])
                self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))
        body["state"]["activeSunlight"] = "true"
        self.assertEqual(self.post(port, body, path="/plan"), (400, {"error": "invalid_input"}))

    def test_visibility_plan_checks_each_menu_and_argument(self):
        from app.agent.map_planner import Planner

        llama = Mock()
        planner = Planner(llama, examples=[])
        port = self.start(create_server(("127.0.0.1", 0), self.verify, plan=planner.plan))
        body = {"text": "가시권 분석 열고 가시거리 300미터, 수평각 90도로 맞춰줘", "surface": "map",
                "state": {"assetServiceOpen": False, "selectedCity": None, "today": "2026-12-09"},
                "catalog": {"layers": [], "basemaps": [], "services": [
                    {"key": "live-v", "names": ["Viewshed Analysis"], "visibilityMenu": "viewshed"},
                    {"key": "live-s", "names": ["Skyline Analysis"], "visibilityMenu": "skyline"},
                    {"key": "live-p", "names": ["Viewpoint Analysis"], "visibilityMenu": "viewpoint"},
                ]}}
        viewshed = {"tool": "service.open", "args": {"service": "live-v"}}
        distance = {"tool": "visibility.setDistance", "args": {"meters": "300"}}
        heading = {"tool": "visibility.setHeading", "args": {"degrees": "90"}}
        reply = self.fake_plan(llama, [viewshed, distance, heading])
        self.assertEqual(self.post(port, body, path="/plan"), (200, reply))
        messages, _ = llama.complete.call_args.args
        self.assertNotIn("EXAMPLE_VIEWSHED", str(messages))
        self.assertEqual(json.loads(messages[2]["content"])["steps"][0], viewshed)

        clear = {"tool": "visibility.clear", "args": {}}
        run = {"tool": "visibility.run", "args": {}}
        height = {"tool": "visibility.setHeight", "args": {"meters": "1000.0"}}
        for menu, text, steps in (
            ("viewshed", "가시거리 300으로 설정하고 초기화해줘", [distance, clear]),
            ("skyline", "높이 1000으로 설정하고 실행한 다음 초기화해줘", [height, run, clear]),
        ):
            body["state"]["activeVisibilityMenu"] = menu
            body["text"] = text
            expected = self.fake_plan(llama, steps)
            self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        rejected = (
            ("viewshed", "분석 실행해줘", run),
            ("skyline", "방향 90으로 바꿔줘", heading),
            ("viewpoint", "초기화해줘", clear),
            ("viewshed", "방향 360.1로 설정해줘", {"tool": "visibility.setHeading", "args": {"degrees": "360.1"}}),
            ("viewshed", "거리 0으로 설정해줘", {"tool": "visibility.setDistance", "args": {"meters": "0"}}),
            ("viewshed", "시야각 90, 90.1로 맞춰줘",
             {"tool": "visibility.setFov", "args": {"horizontal": "90", "vertical": "90.1"}}),
            ("skyline", "높이 -1로 설정해줘", {"tool": "visibility.setHeight", "args": {"meters": "-1"}}),
        )
        for menu, text, step in rejected:
            with self.subTest(menu=menu, step=step):
                body["state"]["activeVisibilityMenu"] = menu
                body["text"] = text
                self.fake_plan(llama, [step])
                self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))
        body["state"]["activeVisibilityMenu"] = "unknown"
        self.assertEqual(self.post(port, body, path="/plan"), (400, {"error": "invalid_input"}))

    def test_analysis_open_discards_unrequested_settings_runs_and_clears(self):
        port, llama, body = self.setup_real_catalog_planner(["45"])
        cases = (
            ("일조 분석 켜줘", {"sunlight": True}, [
                {"tool": "sunlight.setDate", "args": {"date": "2026-12-10"}},
                {"tool": "sunlight.setTimeRange", "args": {"start": "00:00", "end": "23:59"}},
                {"tool": "sunlight.setGrid", "args": {"size": "10"}},
            ]),
            ("Turn on the sunlight analysis", {"sunlight": True}, [
                {"tool": "sunlight.run", "args": {}},
            ]),
            ("경사도 분석 켜줘", {"terrainMenu": "slope"}, [
                {"tool": "terrain.run", "args": {}},
                {"tool": "terrain.clear", "args": {}},
            ]),
            ("토공량 분석 켜줘", {"terrainMenu": "earthwork"}, [
                {"tool": "terrain.setBaseHeight", "args": {"meters": "120"}},
                {"tool": "terrain.run", "args": {}},
            ]),
            ("가시권 분석 켜줘", {"visibilityMenu": "viewshed"}, [
                {"tool": "visibility.setDistance", "args": {"meters": "1000"}},
                {"tool": "visibility.setFov", "args": {"horizontal": "90", "vertical": "90"}},
                {"tool": "visibility.setHeading", "args": {"degrees": "0"}},
            ]),
            ("شغّل تحليل خط الأفق", {"visibilityMenu": "skyline"}, [
                {"tool": "visibility.setHeight", "args": {"meters": "50"}},
                {"tool": "visibility.run", "args": {}},
            ]),
        )
        for index, (text, metadata, extras) in enumerate(cases):
            with self.subTest(case=index):
                body["text"] = text
                key = next(item["key"] for item in body["catalog"]["services"] if metadata.items() <= item.items())
                opened = {"tool": "service.open", "args": {"service": key}}
                self.fake_plan(llama, [opened, *extras])
                self.assertEqual(self.post(port, body, path="/plan"), (200, {
                    "decision": "plan", "steps": [opened], "candidates": [],
                }))

    def test_analysis_value_labels_accept_korean_particles_without_unit_overlap(self):
        from app.agent.map_planner import requested_analysis_values

        grid = "sunlight.setGrid"
        terrain = "terrain.setBaseHeight"
        height = "visibility.setHeight"
        distance = "visibility.setDistance"
        heading = "visibility.setHeading"
        fov = "visibility.setFov"
        cases = (
            ("격자 5로", {grid: {5}}),
            ("격자를 5로", {grid: {5}}),
            ("격자는 5로", {grid: {5}}),
            ("격자 크기를 5로", {grid: {5}}),
            ("격자만 5로", {grid: {5}}),
            ("격자도 5로", {grid: {5}}),
            ("격자만은 5로", {grid: {5}}),
            ("기준고만 120으로", {terrain: {120}}),
            ("기준고만 120미터로", {terrain: {120}}),
            ("높이를 50미터로", {height: {50}}),
            ("높이만 50미터로", {height: {50}}),
            ("거리만 300미터로", {distance: {300}}),
            ("가시거리 300m로", {distance: {300}}),
            ("가시거리도 300미터로", {distance: {300}}),
            ("방향도 90도로", {heading: {90}}),
            ("시야각만 60도 40도로", {fov: {60, 40}}),
            ("격자만 설정해줘", {}),
            ("기준고도 설정해줘", {}),
        )
        for index, (text, expected) in enumerate(cases):
            with self.subTest(case=index):
                _, values = requested_analysis_values(text)
                present = {tool: numbers for tool, numbers in values.items() if numbers}
                self.assertEqual(present, {tool: {Decimal(value) for value in numbers}
                                           for tool, numbers in expected.items()})

    def test_analysis_preserves_requested_grid_and_height_with_korean_particles(self):
        port, llama, body = self.setup_real_catalog_planner(["45"])
        cases = (
            ("일조 분석 열고 격자만 5로 설정해줘", {"sunlight": True},
             {"tool": "sunlight.setGrid", "args": {"size": "5"}}, True),
            ("스카이라인 분석 열고 높이만 50미터로 설정해줘", {"visibilityMenu": "skyline"},
             {"tool": "visibility.setHeight", "args": {"meters": "50"}}, True),
            ("스카이라인 분석 열고 높이만 50미터로 설정해줘", {"visibilityMenu": "skyline"},
             {"tool": "visibility.setDistance", "args": {"meters": "50"}}, False),
        )
        for index, (text, metadata, setting, keep_setting) in enumerate(cases):
            with self.subTest(case=index):
                body["text"] = text
                key = next(item["key"] for item in body["catalog"]["services"] if metadata.items() <= item.items())
                opened = {"tool": "service.open", "args": {"service": key}}
                self.fake_plan(llama, [opened, setting])
                expected = [opened, setting] if keep_setting else [opened]
                self.assertEqual(self.post(port, body, path="/plan"), (200, {
                    "decision": "plan", "steps": expected, "candidates": [],
                }))
        self.assertEqual(llama.complete.call_count, 3)

    def test_analysis_keeps_only_settings_grounded_in_the_request(self):
        port, llama, body = self.setup_real_catalog_planner(["45"])
        key = next(item["key"] for item in body["catalog"]["services"] if item.get("sunlight"))
        opened = {"tool": "service.open", "args": {"service": key}}
        date = {"tool": "sunlight.setDate", "args": {"date": "2026-12-10"}}
        time = {"tool": "sunlight.setTimeRange", "args": {"start": "00:00", "end": "23:59"}}
        grid = {"tool": "sunlight.setGrid", "args": {"size": "5"}}
        body["text"] = "일조 분석 열고 격자 5로 설정해줘"
        self.fake_plan(llama, [opened, date, time, grid])
        self.assertEqual(self.post(port, body, path="/plan"), (200, {
            "decision": "plan", "steps": [opened, grid], "candidates": [],
        }))
        body["text"] = "일조 분석 열고 10시부터 15시, 격자 5로 설정해줘"
        self.fake_plan(llama, [opened, {"tool": "sunlight.setGrid", "args": {"size": "10"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))

        body["state"]["activeSunlight"] = True
        body["text"] = "اضبط الشبكة على ٥"
        expected = self.fake_plan(llama, [grid])
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        body["text"] = "일조 분석 결과 보여줘"
        self.fake_plan(llama, [{"tool": "sunlight.clear", "args": {}}, date])
        self.assertEqual(self.post(port, body, path="/plan"), (200, {
            "decision": "no_action", "steps": [], "candidates": [],
        }))

    def test_analysis_supports_explicit_runs_in_three_languages(self):
        port, llama, body = self.setup_real_catalog_planner(["45"])
        key = next(item["key"] for item in body["catalog"]["services"] if item.get("sunlight"))
        expected = self.fake_plan(llama, [
            {"tool": "service.open", "args": {"service": key}},
            {"tool": "sunlight.run", "args": {}},
        ])
        for index, text in enumerate(("일조 분석 실행해줘", "Run the sunlight analysis", "نفّذ تحليل ضوء الشمس")):
            with self.subTest(case=index):
                body["text"] = text
                self.assertEqual(self.post(port, body, path="/plan"), (200, expected))

    def test_analysis_distinguishes_numeric_settings_and_normalizes_decimals(self):
        port, llama, body = self.setup_real_catalog_planner(["45"])
        body["state"]["activeVisibilityMenu"] = "viewshed"
        body["text"] = "가시거리 300미터, 수평각 90도로 맞춰줘"
        distance = {"tool": "visibility.setDistance", "args": {"meters": "300"}}
        heading = {"tool": "visibility.setHeading", "args": {"degrees": "90"}}
        fov = {"tool": "visibility.setFov", "args": {"horizontal": "90", "vertical": "90"}}
        self.fake_plan(llama, [distance, heading, fov])
        self.assertEqual(self.post(port, body, path="/plan"), (200, {
            "decision": "plan", "steps": [distance, heading], "candidates": [],
        }))
        self.fake_plan(llama, [{"tool": "visibility.setDistance", "args": {"meters": "90"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))
        body["text"] = "Set the field of view to 60 and 30 degrees"
        expected = self.fake_plan(llama, [{"tool": "visibility.setFov", "args": {"horizontal": "60", "vertical": "30"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        body["state"].update(activeVisibilityMenu=None, activeTerrainMenu="earthwork")
        body["text"] = "اضبط منسوب الحفر على −١٢٫٥"
        expected = self.fake_plan(llama, [{"tool": "terrain.setBaseHeight", "args": {"meters": "-12.50"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))

    def test_map_tools_only_use_registered_arguments_and_mentioned_locations(self):
        port, llama, _, body = self.setup_planner()
        body["text"] = "Go to Madinah and zoom in"
        plan = [{"tool": "map.findPlace", "args": {"query": "Madinah"}}, {"tool": "map.zoomIn", "args": {}}]
        reply = self.fake_plan(llama, plan)
        self.assertEqual(self.post(port, body, path="/plan"), (200, reply))
        body["text"] = "메디나를 찾아서 이동해 줘"
        self.fake_plan(llama, [{"tool": "map.findPlace", "args": {"query": "Madinah"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (200, {
            "decision": "plan", "steps": [{"tool": "map.findPlace", "args": {"query": "메디나"}}], "candidates": [],
        }))
        body["text"] = "타이프 정사영상의 불투명도를 40%로 바꿔 줘"
        self.fake_plan(llama, [{"tool": "layer.setOpacity", "args": {"layer": "L1", "percent": "40%"}}])
        self.assertEqual(self.post(port, body, path="/plan"), (200, {
            "decision": "plan", "steps": [{"tool": "layer.setOpacity", "args": {"layer": "L1", "percent": "40"}}],
            "candidates": [],
        }))
        for phrase, predicted, expected in (("불투명도를 40%", "60", "40"), ("투명도를 40%", "40", "60"),
                                            ("opacity to 40%", "60", "40")):
            body["text"] = f"Change the imagery layer {phrase}"
            self.fake_plan(llama, [{"tool": "layer.setOpacity", "args": {"layer": "L1", "percent": predicted}}])
            status, output = self.post(port, body, path="/plan")
            self.assertEqual(status, 200)
            self.assertEqual(output["steps"][0]["args"]["percent"], expected)
        for step in (
            {"tool": "map.findPlace", "args": {"query": "Riyadh"}},
            {"tool": "map.setView", "args": {"mode": "4D"}},
            {"tool": "map.setTime", "args": {"time": "24:00"}},
            {"tool": "layer.setOpacity", "args": {"layer": "L1", "percent": "101"}},
        ):
            self.fake_plan(llama, [step])
            self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))


if __name__ == "__main__":
    unittest.main()
