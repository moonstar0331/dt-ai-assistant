"""Serve the T05 LoRA through a session-authenticated map assistant API."""

import argparse
from http import HTTPStatus
from http.client import HTTPException
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import BoundedSemaphore
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from analyze_map_assistant import has_target_boundary
from train_generative_map_assistant import (
    BASE, WORK, generate_reply, load_inference_model, parse_answer, torch,
)


MAX_INPUT_LENGTH = 256
MAX_REQUEST_BYTES = 2048
MAX_PLAN_REQUEST_BYTES = 64 * 1024
INFERENCE_TIMEOUT = 8


class ApiError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status = status
        self.code = code


class NoRedirect(HTTPRedirectHandler):
    # The session cookie belongs to the configured authentication service.
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def session_verifier(auth_url):
    url = urlsplit(auth_url)
    if (url.scheme not in {"http", "https"} or not url.hostname or url.username is not None
            or not url.path.endswith("/api/get/user-context") or url.query or url.fragment):
        raise ValueError("--auth-url must be the trusted GET user-context endpoint")
    opener = build_opener(ProxyHandler({}), NoRedirect())

    def verify(token):
        request = Request(auth_url, headers={"Cookie": f"JWT-TOKEN={token}", "Accept": "application/json"})
        try:
            with opener.open(request, timeout=3) as response:
                context = json.loads(response.read(256 * 1024))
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
                    return
        raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "auth_unavailable")

    return verify


def make_hybrid_infer(model_infer):
    from hybrid_map_assistant import encode_result, repair_reply, trusted_rule

    def infer(text):
        result = trusted_rule(text)
        if result is None:
            result = repair_reply(text, model_infer(text))
        return encode_result(result)

    return infer


def create_server(address, verify_session, infer=None, *, plan=None):
    inference_slot = BoundedSemaphore(1)
    if plan is not None:
        from map_planner import PlanError

    def build_plan(body):
        try:
            return plan(body)
        except PlanError as error:
            status = {"invalid_input": HTTPStatus.BAD_REQUEST, "invalid_reply": HTTPStatus.BAD_GATEWAY,
                      "unavailable": HTTPStatus.SERVICE_UNAVAILABLE}[error.code]
            raise ApiError(status, error.code) from error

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
                self.send_json(HTTPStatus.OK, {"status": "ready"})
            else:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

        def do_POST(self):
            try:
                if self.path == "/interpret":
                    if infer is None:
                        raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "unavailable")
                    payload = self.read_text()
                    run = infer
                elif self.path == "/plan" and plan is not None:
                    payload = self.read_json(MAX_PLAN_REQUEST_BYTES)
                    run = build_plan
                else:
                    raise ApiError(HTTPStatus.NOT_FOUND, "not_found")
                verify_session(self.session_token())
                if not inference_slot.acquire(blocking=False):
                    raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "busy")
                try:
                    raw = run(payload)
                except TimeoutError as error:
                    raise ApiError(HTTPStatus.GATEWAY_TIMEOUT, "timeout") from error
                except ApiError:
                    if self.path == "/plan":
                        raise
                    raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "unavailable") from None
                except Exception as error:
                    print(f"Map assistant inference failed ({type(error).__name__})", file=sys.stderr)
                    raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "unavailable") from error
                finally:
                    inference_slot.release()
                if self.path == "/plan":
                    self.send_json(HTTPStatus.OK, raw)
                    return
                result = parse_answer(raw)
                phrase = result["target"].get("text") if result else None
                if result is None or (phrase is not None and not has_target_boundary(payload, phrase)):
                    raise ApiError(HTTPStatus.BAD_GATEWAY, "invalid_reply")
                self.send_json(HTTPStatus.OK, result)
            except ApiError as error:
                self.send_json(error.status, {"error": error.code})
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                pass

        def read_json(self, limit):
            # The browser uses a same-origin JSON request; this endpoint does not grant CORS access.
            if self.headers.get("Sec-Fetch-Site") not in (None, "none", "same-origin"):
                raise ApiError(HTTPStatus.FORBIDDEN, "invalid_origin")
            if self.headers.get_content_type() != "application/json":
                raise ApiError(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "invalid_input")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= limit:
                    raise ApiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "invalid_input")
                return json.loads(self.rfile.read(size).decode("utf-8"))
            except (ValueError, RecursionError):
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input") from None

        def read_text(self):
            data = self.read_json(MAX_REQUEST_BYTES)
            if not isinstance(data, dict) or data.keys() != {"text"} or not isinstance(data["text"], str):
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input")
            text = data["text"].strip()
            if not 0 < len(text) <= MAX_INPUT_LENGTH or any(0xD800 <= ord(char) <= 0xDFFF for char in text):
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_input")
            return text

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8012)
    parser.add_argument("--auth-url", required=True)
    parser.add_argument("--engine", choices=("v3", "planner"), default="planner",
                        help="Planner by default; select v3 for the legacy interpret endpoint.")
    parser.add_argument("--mode", choices=("v3", "hybrid"), default="v3")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--checkpoint", type=Path, default=WORK / "checkpoints" / "t05-llm-v3")
    args = parser.parse_args()
    address = (args.host, args.port)

    if args.engine == "planner":
        from map_planner import Planner
        from measure_llama_server import LlamaServer

        try:
            verify = session_verifier(args.auth_url)
            torch.set_num_threads(6)
            with LlamaServer("A", request_timeout=INFERENCE_TIMEOUT) as llama:
                with create_server(address, verify, plan=Planner(llama).plan) as server:
                    print(f"Map assistant ready at http://{args.host}:{server.server_port} (planner)", flush=True)
                    server.serve_forever()
        except KeyboardInterrupt:
            pass
        except (OSError, ValueError, KeyError, RuntimeError) as error:
            parser.exit(1, f"{error}\n")
        return

    device = args.device if args.device != "auto" else ("cuda" if torch.cuda.is_available() else "cpu")
    if device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA is unavailable in this environment")

    try:
        verify = session_verifier(args.auth_url)
        torch.set_num_threads(6)
        model, tokenizer, prompt = load_inference_model(device, args.checkpoint, args.base)

        def model_infer(text):
            return generate_reply(model, tokenizer, text, prompt, device, max_time=INFERENCE_TIMEOUT)[0]

        infer = make_hybrid_infer(model_infer) if args.mode == "hybrid" else model_infer
        with create_server(address, verify, infer) as server:
            print(
                f"Map assistant ready at http://{args.host}:{server.server_port} "
                f"({device}, {args.checkpoint.name}, {args.mode})",
                flush=True,
            )
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    # The frozen repair helper imports the parser by this module name.
    sys.modules.setdefault("serve_map_assistant", sys.modules[__name__])
    main()
