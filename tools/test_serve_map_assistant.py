import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Event, Thread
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

    def post(self, port, data, token="valid", **headers):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            values = {"Content-Type": "application/json", **headers}
            if token is not None:
                values["Cookie"] = f"JWT-TOKEN={token}; XSRF-TOKEN=other"
            connection.request("POST", "/interpret", json.dumps(data, ensure_ascii=False).encode("utf-8"), values)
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


if __name__ == "__main__":
    unittest.main()
