import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Event, Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from serve_map_assistant import ApiError, create_server, make_hybrid_infer, parse_answer, session_verifier


VALID_REPLY = '{"intent":"SHOW_LAYER","target":{"kind":"named","text":"메디나 빌딩"}}'
TEXT = "메디나 빌딩을 보여줘"


class HybridInferTest(unittest.TestCase):
    def test_trusted_rule_skips_the_model(self):
        model = Mock()
        infer = make_hybrid_infer(model)

        self.assertEqual(parse_answer(infer(TEXT)), json.loads(VALID_REPLY))
        model.assert_not_called()

    def test_model_reply_is_repaired(self):
        text = "Show Cedar Valley."
        model = Mock(return_value='{"intent":"SHOW_LAYER","target":{"kind":"named","text":"cedar valley"}}')
        infer = make_hybrid_infer(model)

        self.assertEqual(parse_answer(infer(text)), {
            "intent": "SHOW_LAYER",
            "target": {"kind": "named", "text": "Cedar Valley"},
        })
        model.assert_called_once_with(text)

    def test_model_timeout_propagates(self):
        text = "Show Cedar Valley."
        error = TimeoutError()
        model = Mock(side_effect=error)
        infer = make_hybrid_infer(model)

        with self.assertRaises(TimeoutError) as failure:
            infer(text)
        self.assertIs(failure.exception, error)
        model.assert_called_once_with(text)


class ModelApiTest(unittest.TestCase):
    def start(self, server):
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 3)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server.server_port

    def post(self, port, data, token="valid", *, path="/interpret", **headers):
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

        def infer(text):
            prompts.append(text)
            return VALID_REPLY

        port = self.start(create_server(("127.0.0.1", 0), verify, infer))
        self.assertEqual(self.post(port, {"text": TEXT}, token=None)[0], 401)
        self.assertEqual(self.post(port, {"text": TEXT}, token="invalid")[0], 401)
        self.assertEqual(self.post(port, {"text": TEXT}), (200, json.loads(VALID_REPLY)))
        self.assertEqual(prompts, [TEXT])
        self.assertEqual(seen, [(path, "JWT-TOKEN=invalid"), (path, "JWT-TOKEN=valid")])

    def test_invalid_requests_and_model_replies(self):
        output = [VALID_REPLY]
        port = self.start(create_server(("127.0.0.1", 0), self.verify, lambda _text: output[0]))
        self.assertEqual(self.post(port, {"text": TEXT, "memberId": 10})[0], 400)
        self.assertEqual(self.post(port, {"text": "a" * 257})[0], 400)
        self.assertEqual(self.post(port, {"text": TEXT}, **{"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.post(port, {"text": "제다 빌딩을 보여줘"}), (502, {"error": "invalid_reply"}))
        output[0] = '{"intent":"HIDE_LAYER",' + VALID_REPLY[1:]
        self.assertEqual(self.post(port, {"text": TEXT}), (502, {"error": "invalid_reply"}))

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

    def test_timeout_and_concurrent_requests_leave_the_slot_reusable(self):
        started = Event()
        release = Event()

        def infer(text):
            if text == "timeout":
                raise TimeoutError()
            if text == "busy":
                started.set()
                release.wait(2)
                return '{"intent":"UNSUPPORTED","target":{"kind":"none"}}'
            return VALID_REPLY

        port = self.start(create_server(("127.0.0.1", 0), self.verify, infer))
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
        from map_planner import Planner
        from registry import Registry

        features = list(Registry.load().features)
        for tool, fields in (
            ("terrain.setRange", [
                {"name": "meters", "type": "number", "min": 1, "max": 1000, "description": "Height in meters"},
                {"name": "day", "type": "date", "description": "Analysis day"},
                {"name": "time", "type": "time", "description": "Start time"},
            ]),
            ("terrain.clear", []),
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

    def test_plan_returns_a_valid_plan_and_uses_catalog_search(self):
        port, llama, encoder, body = self.setup_planner()
        result = self.fake_plan(llama, [
            {"tool": "layer.show", "args": {"layer": "L1"}},
            {"tool": "basemap.select", "args": {"basemap": "B1"}},
        ])
        self.assertEqual(self.post(port, {"text": TEXT}), (503, {"error": "unavailable"}))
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
        self.assertEqual(tools["terrain.clear"]["properties"], {})
        self.assertIn("pattern", tools["terrain.setRange"]["properties"]["meters"])

        asset_key = '["analysis",100,1]'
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
        steps = [{"tool": "terrain.setRange", "args": args}, {"tool": "terrain.clear", "args": {}}]
        expected = self.fake_plan(llama, steps)
        self.assertEqual(self.post(port, body, path="/plan"), (200, expected))
        for invalid in ({"meters": "1000.1"}, {"meters": "NaN"}, {"meters": 10}, {"time": "24:00"},
                        {"day": "2028-02-30"}, {"extra": "bad"}):
            self.fake_plan(llama, [{"tool": "terrain.setRange", "args": {**args, **invalid}}])
            self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))

    def test_plan_allows_refusal_without_steps_and_preserves_timeout(self):
        port, llama, _, body = self.setup_planner()
        self.fake_plan(llama, [{"tool": "terrain.clear", "args": {}}], decision="refuse")
        self.assertEqual(self.post(port, body, path="/plan"), (502, {"error": "invalid_reply"}))
        refusal = self.fake_plan(llama, decision="refuse")
        self.assertEqual(self.post(port, body, path="/plan"), (200, refusal))
        llama.complete.side_effect = TimeoutError()
        self.assertEqual(self.post(port, body, path="/plan"), (504, {"error": "timeout"}))
        llama.complete.side_effect = None
        self.assertEqual(self.post(port, body, path="/plan"), (200, refusal))

    def test_plan_is_unavailable_in_the_default_server(self):
        port = self.start(create_server(("127.0.0.1", 0), self.verify, lambda _text: VALID_REPLY))
        self.assertEqual(self.post(port, {}, path="/plan"), (404, {"error": "not_found"}))
        self.assertEqual(self.post(port, {"text": TEXT}), (200, json.loads(VALID_REPLY)))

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
