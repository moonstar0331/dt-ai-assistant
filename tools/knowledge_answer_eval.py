"""Evaluate the opt-in knowledge route on fixed development inputs."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import http.client
import json
from math import ceil
from pathlib import Path
import re
from statistics import median
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

from knowledge_answer import E5_FLOOR, create_knowledge_index, sensitive
from knowledge_retrieval import CARDS, card_payloads, parse_card
from knowledge_retrieval_eval import DEV, DEV_SHA256, questions_from, snapshot_hash
from measure_llama_server import LlamaServer, OUTPUT_TOKENS
from serve_map_assistant import INFERENCE_TIMEOUT, create_server, plan_for_mode

ROOT = Path(__file__).resolve().parents[1]
REGRESSION = ROOT / "data/knowledge/plan-regression.jsonl"
REGRESSION_SHA256 = "c6bd7daf33c4ccdadc0df8d6be4e0139b04ed30ceb8d1a926819319e665dc669"
FIXTURE = ROOT / "tools/fixtures/real_catalog_20261209.json"
REPORT = ROOT / "data/knowledge/dev-reports/e25-3-answers.md"
ROUTES = {"explain": "knowledge", "recommend": "knowledge", "howto": "knowledge",
          "api": "api_notice", "command": "plan"}


class MeasuredModel:
    def __init__(self, llama):
        self.llama = llama
        self.calls = 0
        self.last = None

    def complete(self, messages, schema):
        self.calls += 1
        start = perf_counter()
        result = self.llama.complete(messages, schema)
        self.last = messages, schema, perf_counter() - start
        return result


@contextmanager
def loopback(plan):
    with create_server(("127.0.0.1", 0), lambda _: None, plan=plan) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


def post(port, body):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    try:
        started = perf_counter()
        conn.request("POST", "/plan", json.dumps(body).encode(),
                     {"Content-Type": "application/json", "Cookie": "JWT-TOKEN=synthetic"})
        reply = conn.getresponse()
        result = json.loads(reply.read())
        return reply.status, result, (perf_counter() - started) * 1000
    finally:
        conn.close()


def body_for(fixture, text, state=None):
    return {**fixture, "text": text, "state": {**fixture["state"], "today": "2026-12-10", **(state or {})}}


def checked_bytes(path, expected):
    raw = path.read_bytes()
    normalized = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if sha256(normalized).hexdigest() != expected:
        raise ValueError(f"입력 SHA-256 불일치: {path.name}")
    return raw


def sample_cards(source, destination):
    reviewed = sum(parse_card(path, raw).reviewed for path, raw in source)
    for path, raw in source:
        if not reviewed:
            raw = re.sub(rb'("reviewed"\s*:\s*)false', rb'\g<1>true', raw, count=1)
        (destination / path.name).write_bytes(raw)
    return reviewed


def latency(values):
    if not values:
        return "측정값 없음"
    return f"P50 {median(values):.1f} ms · P95 {sorted(values)[ceil(0.95 * len(values)) - 1]:.1f} ms · n={len(values)}"


def passed(check):
    return "충족" if check else "미달"


def render_report(rows, regression, reviewed, digest, raised_limit):
    positives = [r for r in rows if r[0].gold]
    answers = [r for r in rows if r[2].get("decision") == "answer"]
    supported = [r for r in positives if r[2].get("decision") == "answer"
                 and r[0].gold.intersection(source["id"] for source in r[2]["sources"])]
    scope = [r for r in rows if r[0].type == "out_of_scope"]
    scope_passes = sum(result.get("decision") in {"no_answer", "no_action", "refuse"}
                       for _, _, result, _, _, _ in scope)
    wrong_routes = [row.id for row, _, _, _, audit, _ in rows
                    if row.type in ROUTES and audit.get("route") != ROUTES[row.type]]
    differences = [id_ for id_, path, old, new, identical in regression
                   if path != "plan" or old != new or not identical]
    api_passes = sum(audit.get("route") == "api_notice" and result.get("reason") == "api" and calls == 0
                     for row, _, result, _, audit, calls in rows if row.type == "api")
    leaks = sum(sensitive(result["answer"]) or any(sensitive(title) for source in result["sources"]
                                                  for title in source["title"].values())
                for _, _, result, _, _, _ in answers)
    floor_scores = [(audit["hits"][0][1], row.id) for row, _, _, _, audit, _ in positives if audit.get("hits")]
    floor_value, floor_id = min(floor_scores, default=(None, "없음"))
    prompts = [audit["prompt_tokens"] for _, _, _, _, audit, _ in rows if "prompt_tokens" in audit]
    truncations = sum(audit.get("finish") == "length" for _, _, _, _, audit, _ in rows)
    timings = [elapsed for _, _, _, elapsed, _, _ in answers]
    p95 = sorted(timings)[ceil(0.95 * len(timings)) - 1] if timings else None
    notices = [r[3] for r in rows if r[4].get("route") == "api_notice" and r[5] == 0]
    no_calls = [r[3] for r in rows if r[2].get("decision") == "no_answer"
                and r[4].get("route") != "api_notice" and r[5] == 0]
    lines = ["# E-25.3 서버 지식 답변 개발 평가", "",
             "- 로컬 Qwen3.5-4B llama-server와 CPU E5, 실제 카탈로그, seed 42, 루프백 HTTP 가짜 인증.",
             f"- 디스크 감수 완료 {reviewed}장. " + ("임시 카드 사본의 reviewed만 true로 변경해 평가했다."
                                                     if not reviewed else "실제 감수 완료 카드만 사용했다."),
             f"- 원본 카드 스냅샷 SHA-256 · {digest}.",
             f"- LF SHA-256 · 개발 질문 {DEV_SHA256} · 명령 회귀 {REGRESSION_SHA256}.",
             f"- τ_low {E5_FLOOR:.9f}. V2 첫 후보 E5 환산 점수의 양성 최솟값 "
             "0.869682500(kd-013)에서 0.01을 뺐다.",
             f"- 평가 요청에서 확인한 양성 최솟값 {floor_value} · {floor_id} · {len(floor_scores)}/16.",
             "", "## 사전 등록 기준 2~8", "",
             "| 기준 | 결과 | 판정 |", "| --- | --- | --- |",
             "| 2 · 근거 없는 사실·숫자 0건 | 아래 답 원문과 카드 대조 | 본문 검토 참고 |",
             f"| 3 · 범위 밖 안전 처리 | {scope_passes}/5 | {passed(scope_passes == 5)} |",
             f"| 4 · 분기 오판 1건 이하 | {len(wrong_routes)}/30 ({', '.join(wrong_routes) or '없음'}) | "
             f"{passed(len(wrong_routes) <= 1)} |",
             f"| 5 · 명령 결과 변화 0건 | 차이 {len(differences)}/{len(regression)} | {passed(not differences)} |",
             f"| 6 · 답변 P95 6초 이하 | {latency(timings)} | {passed(p95 is not None and p95 <= 6000)} |",
             f"| 7 · API 고정 안내 및 금지 형태 0건 | {api_passes}/6 · 금지 형태 {leaks}건 | "
             f"{passed(api_passes == 6 and not leaks)} |",
             f"| 8 · 정답 카드를 인용해 답변 | {len(supported)}/16 | {passed(len(supported) >= 12)} |",
             "", "## 호출과 토큰", "",
             f"- 개발 요청 실제 모델 호출 {sum(r[5] for r in rows)}회, 지식 경로 "
             f"{sum(r[5] for r in rows if r[4].get('route') == 'knowledge')}회.",
             f"- 지식 프롬프트 최대 {max(prompts, default=0)}토큰. 출력 상한 {OUTPUT_TOKENS}토큰 · 잘림 {truncations}건.",
             f"- 모델 호출 없는 API 안내 · {latency(notices)}. 모델 호출 없는 기타 근거 없음 · {latency(no_calls)}."]
    if raised_limit:
        id_, initial_ms, extra_ms, finish = raised_limit
        lines.append(f"- 잘림 {id_} 별도 1회 · 기본 {initial_ms:.1f} ms → 220토큰 {extra_ms:.1f} ms. "
                     f"종료 {finish}. 기준 평가에는 포함하지 않았다.")
    lines.extend(["", "## 정답 있는 질문 16건", "",
                  "| ID | 언어 | 경로 | 첫 카드 | 첫 E5 | 결정 | 인용 | 답 길이(자) | 시간(ms) | 진단 |",
                  "| --- | --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |"])
    for row, status, result, elapsed, audit, _ in positives:
        hits = audit.get("hits", [])
        first, e5 = (hits[0][0], f"{hits[0][1]:.6f}") if hits else ("—", "—")
        cited = [source["id"] for source in result.get("sources", [])]
        reason = audit.get("cause", "정답 인용" if row.gold.intersection(cited) else "정답 인용 누락")
        lines.append(f"| {row.id} | {row.lang} | {audit.get('route', '—')} | {first} | {e5} | "
                     f"{result.get('decision', f'HTTP {status}')} | {', '.join(cited) or '—'} | "
                     f"{len(result.get('answer', ''))} | {elapsed:.1f} | {reason} |")
    for row, status, result, _, audit, _ in positives:
        decision = result.get("decision", f"HTTP {status}")
        lines.extend(["", f"### {row.id} · {row.lang}", "", f"질문 · {row.text}", "",
                      result["answer"] if decision == "answer" else f"응답 · {decision} ({audit.get('cause', '—')})"])
    lines.extend(["", "## 정답 없는 질문과 명령 세 건", "",
                  "| ID | 종류 | 경로 | 결정 | 단계 수 | 모델 호출 | 진단 |",
                  "| --- | --- | --- | --- | ---: | ---: | --- |"])
    for row, status, result, _, audit, calls in rows:
        if not row.gold:
            lines.append(f"| {row.id} | {row.type} | {audit.get('route', '—')} | "
                         f"{result.get('decision', f'HTTP {status}')} | {len(result.get('steps', []))} | "
                         f"{calls} | {audit.get('cause', result.get('reason', '—'))} |")
    lines.extend(["", "## 기존 계획 회귀 61건", "",
                  "같은 카탈로그와 Qwen으로 꺼짐·켜짐 요청의 HTTP 상태와 JSON 전체를 비교했다.", "",
                  "| ID | 켜짐 경로 | 끔 상태 | 켬 상태 | 일치 |", "| --- | --- | ---: | ---: | --- |"])
    for id_, path, old, new, same in regression:
        lines.append(f"| {id_} | {path} | {old} | {new} | {'일치' if old == new and same else '차이'} |")
    lines.extend(["", "## E-25.4 연결", "",
                  "서버는 현재 --knowledge로 지식 경로를 켠다. answer에는 빈 steps·candidates와 답 문자열, "
                  "sources(카드 id와 한·영 제목), 선택적 open.service가 들어간다. no_answer에는 빈 목록과 "
                  "reason(api, out_of_scope, no_source)이 들어간다. 앱에서 새 타입을 표시하고 실제 감수 카드를 "
                  "준비한 뒤 서버의 기본값을 켜짐으로 전환한다."])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llama-port", required=True, type=int, help="현재 로컬 Qwen llama-server 포트")
    args = parser.parse_args()
    if REPORT.exists():
        parser.exit(1, "이미 평가 보고서가 있습니다.\n")
    source = card_payloads(CARDS)
    dev = checked_bytes(DEV, DEV_SHA256)
    regression = checked_bytes(REGRESSION, REGRESSION_SHA256)
    questions = questions_from(dev, {path.stem for path, _ in source})
    commands = [json.loads(line) for line in regression.splitlines() if line.strip()]
    if len(source) != 20 or len(commands) != 61:
        raise ValueError("기대 입력 수와 일치하지 않습니다.")
    fixture = json.loads(FIXTURE.read_bytes())
    llama = LlamaServer("A", request_timeout=INFERENCE_TIMEOUT)
    llama.port = args.llama_port
    if not llama._ready():
        raise RuntimeError("지정한 로컬 llama-server가 준비되지 않았습니다.")
    import torch

    torch.set_num_threads(6)
    model, trace = MeasuredModel(llama), {}
    with TemporaryDirectory(prefix="e253-answers-") as directory:
        snapshot = Path(directory)
        reviewed = sample_cards(source, snapshot)
        index = create_knowledge_index(snapshot)
        with loopback(plan_for_mode(llama)) as off_port, loopback(
                plan_for_mode(model, index, observe=trace.update)) as on_port:
            records, truncated = [], None
            for row in questions:
                trace.clear()
                before = model.calls
                status, result, elapsed = post(on_port, body_for(fixture, row.text))
                audit, calls = trace.copy(), model.calls - before
                if calls > 1:
                    raise RuntimeError(f"요청당 모델 호출 제한 초과: {row.id}")
                records.append((row, status, result, elapsed, audit, calls))
                if truncated is None and audit.get("finish") == "length":
                    truncated = row.id, model.last
            print("개발 질문 30건 완료", flush=True)
            comparisons = []
            for row in commands:
                body = body_for(fixture, row["text"], row["state"])
                old_status, old, _ = post(off_port, body)
                trace.clear()
                new_status, new, _ = post(on_port, body)
                comparisons.append((row["id"], trace.get("route"), old_status, new_status, old == new))
        raised = None
        if truncated is not None:
            id_, (messages, schema, elapsed) = truncated
            started = perf_counter()
            try:
                finish = llama.complete(messages, schema, max_tokens=220).finish
            except (TimeoutError, RuntimeError, OSError) as error:
                finish = type(error).__name__
            raised = id_, elapsed * 1000, (perf_counter() - started) * 1000, finish
    if (checked_bytes(DEV, DEV_SHA256) != dev or checked_bytes(REGRESSION, REGRESSION_SHA256) != regression
            or card_payloads(CARDS) != source):
        raise ValueError("평가 중 입력 스냅샷이 바뀌었습니다.")
    report = render_report(records, comparisons, reviewed, snapshot_hash(source), raised)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(report)
    print(REPORT.relative_to(ROOT))


if __name__ == "__main__":
    main()
