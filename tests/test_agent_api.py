"""Contract of ``/agent/run`` and ``/agent/ack`` over HTTP, with a synthetic platform and no local model."""

import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Event, Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit
from urllib.request import ProxyHandler, build_opener

from app.agent.results import ActionLedger, MemoryResultStore
from app.agent.router import RouteRecorder
from app.agent.runner import AgentRunner
from app.agent.skills import SkillRegistry
from app.agent.workflow import create_plan
from app.api.routes import NoRedirect, create_server, session_verifier
from app.tools.asset import AssetTools
from app.tools.contracts import builtin_tools
from app.tools.park_statistics import ParkStatistics

AUTH = "/api/get/user-context"
ASSET = "/dtcloud-partner/asset/api/asset/"
MENU = "/asset-analysis/preview"
MADINAH, MAKKAH = "003001", "002001"
SQUARE = {"type": "Polygon", "coordinates": [[[39.6, 24.4], [39.7, 24.4], [39.7, 24.5], [39.6, 24.4]]]}
STATISTICS = [
    {"assetType": "School", "cnt": 7, "municipality1": "North", "municipality2": "A"},
    {"assetType": "School", "cnt": 5, "municipality1": "South", "municipality2": "B"},
    {"assetType": "Park", "cnt": 3, "municipality1": "North", "municipality2": "A"},
    {"assetType": "Hospital", "cnt": 2, "municipality1": "South", "municipality2": "B"},
]
PARKS = [
    {"unqId": "p-1", "parksandrecreationNameAr": "حديقة إدمان", "classification": 4},
    {"unqId": "p-2", "parksandrecreationNameAr": "حديقة النور الشرقية", "classification": 1},
    {"unqId": "p-3", "parksandrecreationNameAr": "حديقة النور الغربية", "classification": 1},
]
# token -> (member id, effective city). "moved" is the "madinah" member after a change of city.
MEMBERS = {"madinah": (1, MADINAH), "other": (2, MADINAH), "moved": (1, MAKKAH)}


class AgentApiTest(unittest.TestCase):
    def setUp(self):
        self.upstream_requests = []
        self.upstream = {"statistics": {"code": 200, "data": STATISTICS}, "list": {"code": 200, "data": {"park": PARKS}},
                         "buffer": {"code": 200, "data": {"assetBuffer": json.dumps(SQUARE)}}}
        case = self

        class Platform(BaseHTTPRequestHandler):
            def reply(self):
                url = urlsplit(self.path)
                token = self.headers.get("Cookie", "").removeprefix("JWT-TOKEN=")
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                if url.path == AUTH:
                    member_id, city = MEMBERS.get(token, (None, None))
                    value = {"code": 401} if member_id is None else {"code": 200, "data": {
                        "member": {"memberId": member_id, "primaryType": "USER", "approvalState": 1, "effectiveCity": city},
                        "account": {"email": "test@example.invalid"},
                        "role": {"menus": [{"remotePath": MENU, "canRead": True}]}}}
                else:
                    name = url.path.removeprefix(ASSET)
                    case.upstream_requests.append((name, token, parse_qs(url.query) or json.loads(body or b"{}")))
                    value = case.upstream.get(name, {"code": 404})
                raw = json.dumps(value).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            do_GET = do_POST = reply

            def log_message(self, *_args):
                pass

        self.base = f"http://127.0.0.1:{self.start(ThreadingHTTPServer(('127.0.0.1', 0), Platform))}"
        self.model, self.index = Mock(), Mock()
        self.ledger = ActionLedger()
        self.port = self.assistant()

    def start(self, server):
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 3)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server.server_port

    def assistant(self, *, plan=None, assets=True):
        recorder = RouteRecorder()
        statistics = ParkStatistics(self.base + ASSET + "statistics", self.base + AUTH,
                                    opener=build_opener(ProxyHandler({}), NoRedirect())) if assets else None
        return self.start(create_server(
            ("127.0.0.1", 0), session_verifier(self.base + AUTH, asset_menu_path=MENU),
            plan=plan or create_plan(self.model, self.index, observe=recorder.observe), park_statistics=statistics,
            agent_runner=AgentRunner(), skills=SkillRegistry.load(builtin_tools()), route_recorder=recorder,
            asset_tools=AssetTools(statistics) if statistics else None,
            result_store=MemoryResultStore(), action_ledger=self.ledger))

    def post(self, path, body, token="madinah", *, port=None):
        connection = http.client.HTTPConnection("127.0.0.1", port or self.port, timeout=5)
        try:
            headers = {"Content-Type": "application/json"}
            if token is not None:
                headers["Cookie"] = f"JWT-TOKEN={token}"
            connection.request("POST", path, json.dumps(body, ensure_ascii=False).encode("utf-8"), headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    @staticmethod
    def body(text, *, previous=None, revision=0, opened=False, city=None, **extra):
        return {"text": text, "surface": "map",
                "state": {"assetServiceOpen": opened, "selectedCity": city, "today": "2026-12-30"},
                "catalog": {"layers": [{"key": "45", "names": ["Madinah Buildings", "메디나 빌딩"]}], "basemaps": [],
                            "services": [{"key": "asset-key", "names": ["Asset Analysis", "자산 분석"]}]},
                "conversationId": "c-1", "mapContext": {"revision": revision, "previousResultId": previous}, **extra}

    def run_agent(self, text, token="madinah", *, port=None, **options):
        return self.post("/agent/run", self.body(text, **options), token, port=port)

    def aggregate(self, token="madinah"):
        status, envelope = self.run_agent("메디나 시설 유형별로 집계해 줘", token)
        self.assertEqual(status, 200)
        return envelope

    def ack(self, run_id, status="ok", token="madinah", action="act-1"):
        return self.post("/agent/ack", {"runId": run_id, "actionId": action, "status": status}, token)

    # Facility counts

    def test_aggregation_sums_the_live_response_with_the_callers_session(self):
        envelope = self.aggregate()
        self.assertEqual((envelope["status"], envelope["skill"], envelope["actions"]), ("SUCCEEDED", "asset-analysis", []))
        self.assertEqual({row["assetType"]: row["count"] for row in envelope["table"]["rows"]},
                         {"school": 12, "hospital": 2, "park": 3, "mosque": 0})
        self.assertIn("17건", envelope["answer"])
        self.assertTrue(envelope["resultId"].startswith("res-"))
        self.assertEqual(self.upstream_requests, [("statistics", "madinah", {"amanaCode": [MADINAH]})])
        self.model.complete.assert_not_called()

    def test_trace_holds_step_names_and_times_only(self):
        envelope = self.aggregate()
        self.assertEqual([entry["step"] for entry in envelope["trace"]], ["validate", "aggregate_assets", "store_result"])
        self.assertTrue(all(entry.keys() == {"step", "ms", "ok"} for entry in envelope["trace"]))

    def test_municipality_counts_use_the_approved_template(self):
        status, envelope = self.run_agent("메디나 학교를 지자체별로 집계해 줘")
        self.assertEqual(status, 200)
        self.assertEqual([(row["label"], row["count"]) for row in envelope["table"]["rows"]], [("A", 7), ("B", 5)])
        self.assertEqual([entry["step"] for entry in envelope["trace"]], ["validate", "query_assets", "store_result"])

    def test_city_outside_the_session_is_refused_before_any_data_request(self):
        for text in ("메카 시설 유형별로 집계해 줘", "메카 학교를 지자체별로 집계해 줘", "메카 حديقة إدمان 주변 영역 보여줘"):
            with self.subTest(text=text):
                status, envelope = self.run_agent(text)
                self.assertEqual((status, envelope["error"], envelope["status"]), (403, "forbidden", "FAILED"))
                self.assertNotIn("answer", envelope)
        self.assertEqual(self.upstream_requests, [])

    def test_missing_city_asks_instead_of_guessing(self):
        status, envelope = self.run_agent("시설 유형별로 집계해 줘")
        self.assertEqual((status, envelope["warnings"]), (200, ["city_required"]))
        self.assertEqual(self.upstream_requests, [])

    def test_failed_statistics_never_become_a_count(self):
        for reply, status, error in (({"code": 500, "data": STATISTICS}, 503, "unavailable"),
                                     ({"code": 403}, 403, "forbidden"),
                                     ({"code": 200, "data": [{"assetType": "School", "cnt": -1}]}, 503, "unavailable")):
            with self.subTest(reply=reply["code"], error=error):
                self.upstream["statistics"] = reply
                actual, envelope = self.run_agent("메디나 시설 유형별로 집계해 줘")
                self.assertEqual((actual, envelope["error"], envelope["failedStep"]), (status, error, "aggregate_assets"))
                self.assertFalse(envelope.keys() & {"answer", "table", "resultId"})

    def test_unconfigured_statistics_say_so(self):
        status, envelope = self.run_agent("메디나 시설 유형별로 집계해 줘", port=self.assistant(assets=False))
        self.assertEqual((status, envelope["warnings"]), (200, ["asset_not_configured"]))

    # Follow-up and ACK

    def test_followup_prepares_map_steps_and_records_one_ack(self):
        previous = self.aggregate()["resultId"]
        status, envelope = self.run_agent("그중 학교만 표시해 줘", previous=previous)
        self.assertEqual((status, envelope["resultId"], envelope["warnings"]), (200, previous, []))
        self.assertEqual(envelope["actions"], [{"id": "act-1", "kind": "plan", "steps": [
            {"tool": "service.open", "args": {"service": "asset-key"}},
            {"tool": "asset.selectCity", "args": {"amana": MADINAH}},
            {"tool": "asset.setFacilityType", "args": {"assetType": "school"}}]}])
        self.assertIn("준비했습니다", envelope["answer"])

        run_id = envelope["runId"]
        self.assertEqual(self.ack(run_id, token="other"), (404, {"error": "not_found"}))
        self.assertEqual(self.ack(run_id, action="act-2"), (404, {"error": "not_found"}))
        self.assertEqual(self.ack(run_id, status="done"), (400, {"error": "invalid_input"}))
        self.assertEqual(self.ack(run_id, token=None), (401, {"error": "unauthorized"}))
        self.assertEqual(self.ack(run_id), (200, {"ok": True}))
        self.assertEqual(self.ack(run_id, status="failed"), (409, {"error": "already_acked"}))

    def test_followup_skips_steps_the_open_service_already_has(self):
        previous = self.aggregate()["resultId"]
        _, envelope = self.run_agent("그중 학교만 표시해 줘", previous=previous, opened=True, city=MADINAH)
        self.assertEqual([step["tool"] for step in envelope["actions"][0]["steps"]], ["asset.setFacilityType"])

    def test_followup_reads_again_after_the_map_changed(self):
        previous = self.aggregate()["resultId"]
        self.upstream["statistics"] = {"code": 200, "data": [{"assetType": "School", "cnt": 40}]}
        _, envelope = self.run_agent("그중 학교만 표시해 줘", previous=previous, revision=1)
        self.assertEqual(envelope["warnings"], ["refreshed"])
        self.assertNotEqual(envelope["resultId"], previous)
        self.assertIn("40건", envelope["answer"])

    def test_followup_cannot_use_a_missing_or_foreign_result(self):
        previous = self.aggregate()["resultId"]
        for token, result_id, warning in (("madinah", None, "no_previous_result"), ("madinah", "res-unknown", "result_expired"),
                                          ("other", previous, "result_expired"), ("moved", previous, "result_expired")):
            with self.subTest(token=token, warning=warning):
                status, envelope = self.run_agent("그중 학교만 표시해 줘", token, previous=result_id)
                self.assertEqual((status, envelope["actions"], envelope["warnings"]), (200, [], [warning]))
        self.assertEqual(len(self.upstream_requests), 1)

    def test_followup_with_no_records_prepares_nothing(self):
        previous = self.aggregate()["resultId"]
        _, envelope = self.run_agent("그중 모스크만 표시해 줘", previous=previous)
        self.assertEqual((envelope["actions"], envelope["warnings"]), ([], ["empty_type"]))

    # Park surroundings

    def test_park_area_returns_the_service_polygon_for_one_park(self):
        status, envelope = self.run_agent("메디나 حديقة إدمان 주변 영역 보여줘")
        self.assertEqual(status, 200)
        step = envelope["actions"][0]["steps"][0]
        self.assertEqual((step["tool"], step["args"]["name"]), ("map.showGeoJson", "حديقة إدمان"))
        self.assertEqual(json.loads(step["args"]["geojson"]), SQUARE)
        self.assertIn("300m", envelope["answer"])
        self.assertEqual([name for name, _, _ in self.upstream_requests], ["list", "buffer"])
        self.assertEqual(self.ack(envelope["runId"], status="cancelled"), (200, {"ok": True}))

    def test_park_area_does_not_choose_between_similar_or_unknown_names(self):
        for text, warning in (("메디나 حديقة النور 주변 영역 보여줘", "park_ambiguous"),
                              ("메디나 حديقة السلام 주변 영역 보여줘", "park_not_found"),
                              ("메디나 공원 주변 영역 보여줘", "park_name_required")):
            with self.subTest(warning=warning):
                _, envelope = self.run_agent(text)
                self.assertEqual((envelope["actions"], envelope["warnings"]), ([], [warning]))
        self.assertNotIn("buffer", [name for name, _, _ in self.upstream_requests])

    # Compatibility with /plan

    def test_agent_run_wraps_the_same_reply_as_plan(self):
        reply = {"decision": "plan", "steps": [{"tool": "layer.show", "args": {"layer": "45"}}], "candidates": []}
        self.model.complete.return_value = SimpleNamespace(
            reply=json.dumps(reply), prompt_tokens=1, output_tokens=1, finish="stop", thinking=False)
        envelope_body = self.body("메디나 빌딩 보여줘")
        plan_body = {key: value for key, value in envelope_body.items() if key not in ("conversationId", "mapContext")}
        status, plain = self.post("/plan", plan_body)
        self.assertEqual((status, plain["decision"], plain["steps"]), (200, "plan", reply["steps"]))
        self.assertFalse(plain.keys() & {"runId", "trace", "actions", "skill"})
        for body in (envelope_body, plan_body):
            status, envelope = self.post("/agent/run", body)
            self.assertEqual((status, envelope["result"], envelope["skill"]), (200, plain, "map-control"))
            self.assertEqual([entry["step"] for entry in envelope["trace"]], ["plan"])

    def test_other_answer_routes_keep_their_skill_and_reply(self):
        self.index.search.return_value = []
        self.model.complete.return_value = SimpleNamespace(
            reply="not json", prompt_tokens=1, output_tokens=1, finish="stop", thinking=False)
        for text, skill in (("지도 API 문서 어디서 볼 수 있어?", "platform-guide"), ("일조 분석은 뭘 알려줘?", "platform-guide"),
                            ("공원 데이터에는 어떤 항목이 있어?", "data-info")):
            with self.subTest(text=text):
                body = self.body(text)
                _, plain = self.post("/plan", {key: body[key] for key in ("text", "surface", "state", "catalog")})
                status, envelope = self.post("/agent/run", body)
                self.assertEqual((status, envelope["skill"], envelope["result"]), (200, skill, plain))

    def test_timeout_is_reported_as_recoverable(self):
        port = self.assistant(plan=Mock(side_effect=TimeoutError))
        status, envelope = self.run_agent("메디나 빌딩 보여줘", port=port)
        self.assertEqual((status, envelope["error"], envelope["failedStep"], envelope["recoverable"]),
                         (504, "timeout", "plan", True))

    def test_plan_does_not_accept_agent_fields(self):
        self.assertEqual(self.post("/plan", self.body("메디나 빌딩 보여줘")), (400, {"error": "invalid_input"}))
        self.model.complete.assert_not_called()

    def test_invalid_model_reply_has_the_same_status_on_both_paths(self):
        self.model.complete.return_value = SimpleNamespace(
            reply="not json", prompt_tokens=1, output_tokens=1, finish="stop", thinking=False)
        body = self.body("메디나 빌딩 보여줘")
        status, envelope = self.post("/agent/run", body)
        self.assertEqual((status, envelope["error"], envelope["failedStep"], envelope["status"]),
                         (502, "invalid_reply", "plan", "FAILED"))
        plan_body = {key: value for key, value in body.items() if key not in ("conversationId", "mapContext")}
        self.assertEqual(self.post("/plan", plan_body), (502, {"error": "invalid_reply"}))

    def test_bad_context_or_session_is_rejected_before_any_work(self):
        text = "메디나 시설 유형별로 집계해 줘"
        for extra in ({"mapContext": {"revision": -1, "previousResultId": None}}, {"mapContext": {"revision": 0}},
                      {"mapContext": {"revision": True, "previousResultId": None}}, {"conversationId": ""}, {"unknown": 1}):
            with self.subTest(extra=extra):
                status, reply = self.post("/agent/run", {**self.body(text), **extra})
                self.assertEqual((status, reply["error"]), (400, "invalid_input"))
        for token in (None, "expired"):
            self.assertEqual(self.run_agent(text, token), (401, {"error": "unauthorized"}))
        self.assertEqual(self.upstream_requests, [])

    def test_only_one_request_runs_at_a_time(self):
        entered, release = Event(), Event()
        self.addCleanup(release.set)

        def slow_plan(_body, **_options):
            entered.set()
            release.wait(3)
            return {"decision": "no_action", "steps": [], "candidates": []}

        port = self.assistant(plan=slow_plan)
        first = Thread(target=self.run_agent, args=("메디나 빌딩 보여줘",), kwargs={"port": port}, daemon=True)
        first.start()
        self.assertTrue(entered.wait(3))
        self.assertEqual(self.run_agent("메디나 시설 유형별로 집계해 줘", port=port), (503, {"error": "busy"}))
        release.set()
        first.join(3)
        self.assertEqual(self.run_agent("메디나 시설 유형별로 집계해 줘", port=port)[0], 200)


class AgentRunnerTest(unittest.TestCase):
    skill = SimpleNamespace(name="demo", allowed_tools=frozenset({"read"}))

    def test_step_and_tool_limits_stop_the_run(self):
        def tools(ctx):
            ctx.set_skill(self.skill)
            return [ctx.call_tool("read", lambda: None) for _ in range(5)]

        for handler, steps in ((lambda ctx: [ctx.step("s", lambda: None) for _ in range(7)], 6), (tools, 4)):
            envelope = AgentRunner().run("demo", handler)
            self.assertEqual((envelope["error"], envelope["status"], len(envelope["trace"])), ("limit_exceeded", "FAILED", steps))

    def test_undeclared_tool_is_never_called(self):
        called = Mock()

        def handler(ctx):
            ctx.set_skill(self.skill)
            ctx.call_tool("write", called)

        envelope = AgentRunner().run("demo", handler)
        self.assertEqual((envelope["error"], envelope["failedStep"], envelope["executed"]), ("forbidden", "skill-check", False))
        called.assert_not_called()

    def test_deadline_and_cancel_stop_before_the_next_step(self):
        called = Mock()
        self.assertEqual(AgentRunner(timeout=0).run("demo", lambda ctx: ctx.step("s", called))["error"], "timeout")
        runner = AgentRunner()
        envelope = runner.run("demo", lambda ctx: (runner.cancel(ctx.run_id), ctx.step("s", called)))
        self.assertEqual(envelope["status"], "CANCELED")
        called.assert_not_called()


if __name__ == "__main__":
    unittest.main()
