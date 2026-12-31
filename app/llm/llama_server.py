"""Measure a single local llama.cpp server without writing request logs."""

from collections import deque
from dataclasses import dataclass
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import threading
from time import perf_counter, sleep


ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / ".ai-poc/llama-cpp/b13056-cuda-12.4-x64/llama-server.exe"
MODELS = {
    "A": ROOT / ".ai-poc/llm-gguf/Qwen3.5-4B-Q4_K_M.gguf",
    "B": ROOT / ".ai-poc/llm-gguf/gemma-4-E4B-it-Q4_K_M.gguf",
}
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
GPU_QUERY = ["nvidia-smi", "--id=0", "--query-gpu=memory.used,memory.free,memory.total",
             "--format=csv,noheader,nounits"]
THOUGHT_MARKER = re.compile(r"<think>|<\|channel\|?>\s*thought", re.IGNORECASE)
CONTEXT = 4096
OUTPUT_TOKENS = 160


def gpu_memory():
    used, free, total = map(int, subprocess.check_output(GPU_QUERY, creationflags=HIDDEN, timeout=12).split(b","))
    return {"used": used, "free": free, "total": total}


def stop_process(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=8)


class GPUSampler:
    def __init__(self):
        self.samples = []

    def __enter__(self):
        self.before = gpu_memory()
        self.process = subprocess.Popen(GPU_QUERY + ["--loop-ms=100"], stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, creationflags=HIDDEN)
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()
        return self

    def _read(self):
        for line in self.process.stdout:
            try:
                used = int(line.split(b",", 1)[0])
            except ValueError:
                continue
            self.samples.append((perf_counter(), used))

    def peak(self, start, end):
        return max((value for when, value in self.samples if start <= when <= end), default=None)

    def __exit__(self, *exc):
        stop_process(self.process)
        self.reader.join(timeout=3)
        self.process.stdout.close()


@dataclass(frozen=True)
class Completion:
    reply: str
    prompt_tokens: int
    output_tokens: int
    finish: str
    thinking: bool


class LlamaServer:
    def __init__(self, model, *, request_timeout=90):
        self.model = model
        self.request_timeout = request_timeout
        self.process = self.worker = None
        self.diagnostics = deque(maxlen=15)

    def _read_log(self):
        for line in self.process.stdout:
            decoded = line.decode("utf-8", "replace").strip()
            if re.search(r"out of memory|failed to load model|failed to allocate|offloaded \d+/\d+", decoded, re.I):
                self.diagnostics.append(decoded)

    def __enter__(self):
        model_path = MODELS[self.model]
        if not SERVER.is_file() or not model_path.is_file():
            raise FileNotFoundError(f"검증된 E-10 실행 파일 또는 모델이 없습니다 ({self.model}).")
        with socket.socket() as peer:
            peer.bind(("127.0.0.1", 0))
            self.port = peer.getsockname()[1]
        self.command = [str(SERVER), "-m", str(model_path), "--host", "127.0.0.1", "--port", str(self.port),
                        "-ngl", "99", "-c", str(CONTEXT), "-np", "1", "--fit", "off", "--reasoning", "off",
                        "--offline", "--no-webui", "--no-mmproj", "--no-warmup", "--no-cache-prompt"]
        if self.model == "B":
            self.command += ["--reasoning-budget", "0"]
        env = {key: val for key, val in os.environ.items() if not key.upper().startswith(("LLAMA_ARG_", "GGML_"))}
        start = perf_counter()
        try:
            self.process = subprocess.Popen(self.command, cwd=SERVER.parent, env=env, stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT, creationflags=HIDDEN)
            self.worker = threading.Thread(target=self._read_log, daemon=True)
            self.worker.start()
            while not self._ready():
                if self.process.poll() is not None or perf_counter() - start >= 180:
                    raise RuntimeError(f"모델 {self.model}의 로컬 서버 준비 실패: {' / '.join(self.diagnostics)}")
                sleep(.2)
        except BaseException:
            self.__exit__()
            raise
        self.load_seconds = perf_counter() - start
        return self

    def _ready(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=1)
        try:
            conn.request("GET", "/health")
            response = conn.getresponse()
            return response.status == 200 and json.loads(response.read()).get("status") == "ok"
        except (OSError, ValueError, http.client.HTTPException):
            return False
        finally:
            conn.close()

    def count_tokens(self, messages):
        """Count the prompt with the running model's tokenizer and chat template."""
        def post(path, body):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.request_timeout)
            try:
                conn.request("POST", path, json.dumps(body, ensure_ascii=False).encode("utf-8"),
                             {"Content-Type": "application/json"})
                response = conn.getresponse()
                if response.status != 200:
                    raise RuntimeError("로컬 모델의 토큰 수를 확인할 수 없습니다.")
                return json.loads(response.read())
            finally:
                conn.close()

        prompt = post("/apply-template", {"messages": messages, "enable_thinking": False})["prompt"]
        return len(post("/tokenize", {"content": prompt, "add_special": True, "parse_special": True})["tokens"])

    def complete(self, messages, schema, *, max_tokens=OUTPUT_TOKENS, timeout=None):
        limit = self.request_timeout if timeout is None else min(timeout, self.request_timeout)
        body = {"messages": messages, "stream": True, "stream_options": {"include_usage": True},
                "temperature": 0, "seed": 42, "max_tokens": max_tokens, "cache_prompt": False,
                "chat_template_kwargs": {"enable_thinking": False}, "reasoning_effort": "none",
                "response_format": {"type": "json_schema",
                                    "json_schema": {"name": "map_command", "strict": True, "schema": schema}}}
        started = perf_counter()
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=limit)
        chunks, usage, timings = [], {}, {}
        finish, thinking = None, False
        try:
            conn.request("POST", "/v1/chat/completions", body=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(f"로컬 완료 요청 실패 (HTTP {response.status})")
            for line in response:
                if perf_counter() - started >= limit:
                    raise TimeoutError("Local completion exceeded its time limit")
                if not line.startswith(b"data:"):
                    continue
                payload = line[5:].strip()
                if payload == b"[DONE]":
                    break
                packet = json.loads(payload)
                usage = packet.get("usage") or usage
                timings = packet.get("timings") or timings
                for choice in packet.get("choices", ()):
                    delta = choice.get("delta") or {}
                    chunks.append(delta.get("content") or "")
                    thinking |= bool((delta.get("reasoning_content") or "").strip())
                    finish = choice.get("finish_reason") or finish
        finally:
            conn.close()
        if finish is None:
            raise RuntimeError("로컬 완료 스트림에 종료 사유가 없습니다.")
        reply = "".join(chunks)
        thinking |= bool((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
                         or THOUGHT_MARKER.search(reply))
        prompt = usage.get("prompt_tokens") or timings.get("prompt_n")
        output = usage.get("completion_tokens") or timings.get("predicted_n")
        if prompt is None or output is None:
            raise RuntimeError("로컬 완료 스트림에 토큰 사용량이 없습니다.")
        return Completion(reply, prompt, output, finish, thinking)

    def __exit__(self, *exc):
        stop_process(self.process)
        if self.worker:
            self.worker.join(timeout=3)
        if self.process and self.process.stdout:
            self.process.stdout.close()
