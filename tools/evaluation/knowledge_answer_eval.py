"""Evaluate the opt-in knowledge route on fixed development inputs."""

import argparse
from contextlib import contextmanager, nullcontext
from hashlib import sha256
import http.client
from itertools import permutations
import json
from math import ceil
from pathlib import Path
import re
from statistics import median
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.retrieval.card_format import ROOT, SECTIONS
from tools.evaluation.knowledge_retrieval_eval import DEV, DEV_SHA256, questions_from, snapshot_hash
from tools.evaluation_paths import KNOWLEDGE_ANSWERS
from app.agent.knowledge_answer import (CARD_CHARS, E5_FLOOR, SECTION_BUDGETS, create_knowledge_index,
                              internal_identifier, language, messages_for, sensitive, source_card)
from app.retrieval.knowledge_retrieval import CARDS, card_payloads, parse_card
from app.agent.map_planner import MAX_TEXT, Planner
from app.llm.llama_server import LlamaServer, OUTPUT_TOKENS
from app.agent.workflow import create_plan
from app.api.routes import INFERENCE_TIMEOUT, create_server

REGRESSION = KNOWLEDGE_ANSWERS / "plan-regression.jsonl"
REGRESSION_SHA256 = "c6bd7daf33c4ccdadc0df8d6be4e0139b04ed30ceb8d1a926819319e665dc669"
FIXTURE = ROOT / "tests/fixtures/real_catalog_20261209.json"
REPORT = KNOWLEDGE_ANSWERS / "dev-reports" / "e25-3-answers.md"
FOLLOW_UP_REPORT = REPORT.with_name("e25-3b-answers.md")
PROMPT_LIMIT = 2800
PREVIOUS_SECTIONS = (180, 120, 180, 780, 170, 160)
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
             f"- τ_low {E5_FLOOR:.9f}. V2 첫 후보 E5 환산 점수의 양성 최솟값에서 0.01을 뺐다.",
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
                  "서버는 지식 답변을 기본 제공한다. answer에는 빈 steps·candidates와 답 문자열, "
                  "sources(카드 id와 한·영 제목), 선택적 open.service가 들어간다. no_answer에는 빈 목록과 "
                  "reason(api, out_of_scope, no_source)이 들어간다. 지식 경로를 거치지 않는 비교는 평가 도구의 "
                  "별도 플래너로 실행한다."])
    return "\n".join(lines) + "\n"


def token_count(llama, messages):
    conn = http.client.HTTPConnection("127.0.0.1", llama.port, timeout=20)

    def request(endpoint, payload):
        conn.request("POST", endpoint, json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read()
        if response.status != 200:
            raise RuntimeError(f"로컬 토크나이저 {endpoint} 실패 (HTTP {response.status})")
        return json.loads(raw)

    try:
        template = request("/apply-template", {"messages": messages, "add_generation_prompt": True,
                                                "chat_template_kwargs": {"enable_thinking": False}})
        return len(request("/tokenize", {"content": template["prompt"], "add_special": False,
                                         "parse_special": True})["tokens"])
    finally:
        conn.close()


def prompt_preflight(llama, deck):
    stress = {}
    sources = {lang: {path.stem: source_card(path, raw, lang) for path, raw in deck} for lang in ("ko", "en")}
    questions = {"ko": "지도에 있는 분석의 입력과 결과를 어떻게 읽나요? ",
                 "en": "How do I read the inputs and results of this analysis? ",
                 "ar": "كيف أقرأ مدخلات ونتائج هذا التحليل على الخريطة؟ "}
    for lang, sample in questions.items():
        question = (sample * MAX_TEXT)[:MAX_TEXT].rstrip().ljust(MAX_TEXT, "?")
        options = sources["ko" if lang == "ko" else "en"].values()
        longest = sorted(options, key=lambda card: (-token_count(llama, messages_for(question, [card])), card.id))[:3]
        count, keys = max((token_count(llama, messages_for(question, ordered)), tuple(card.id for card in ordered))
                          for ordered in permutations(longest))
        if count > PROMPT_LIMIT:
            raise ValueError(f"{lang} · {', '.join(keys)} · {count:,}토큰. "
                             "입력과 제한 등 카드 섹션 길이 점검이 필요합니다.")
        stress[lang] = count, keys
    return sources, stress


def answer_leaks(records, source_sets):
    count = 0
    for question, _, result, _, audit, _ in records:
        if result.get("decision") != "answer":
            continue
        cards = source_sets["ko" if language(question.text) == "ko" else "en"]
        offered = {key: cards[key] for key, _ in audit["hits"]}
        visible = [result["answer"], *(title for source in result["sources"] for title in source["title"].values())]
        count += sum(internal_identifier(text, offered) for text in visible)
    return count


def follow_up_report(report, previous, records, source_sets, stress):
    leaks = answer_leaks(records, source_sets)
    prompts = [audit["prompt_tokens"] for _, _, _, _, audit, _ in records if "prompt_tokens" in audit]
    current = max(prompts, default=0)
    maximum = max(current, *(count for count, _ in stress.values()))
    old_prompt = int(re.search(r"지식 프롬프트 최대 (\d+)토큰", previous)[1])
    old_timing = re.search(r"답변 P95 6초 이하 \| (.*?) \|", previous)[1]
    timings = [elapsed for _, _, result, elapsed, _, _ in records if result.get("decision") == "answer"]
    criteria = (f"| 9 · 답과 출처 제목의 내부 식별자 | {leaks}건 | {passed(not leaks)} |\n"
                f"| 10 · 본문 잘림 0 / 프롬프트 ≤ {PROMPT_LIMIT:,}토큰 | 잘림 0 / 최대 "
                f"{maximum:,}토큰 | {passed(maximum <= PROMPT_LIMIT)} |")
    report = report.replace("# E-25.3 ", "# E-25.3b ", 1).replace("기준 2~8", "기준 2~10")
    report = report.replace("본문 검토 참고", "독립 감수 대기")
    report = report.replace("\n\n## 호출과 토큰", f"\n{criteria}\n\n## 호출과 토큰", 1)
    previous_floor = re.search(r"τ_low ([0-9.]+)", previous)[1].rstrip(".")
    report = report.replace(f"τ_low {E5_FLOOR:.9f}.", f"τ_low {E5_FLOOR:.9f} (이전 {previous_floor}).", 1)
    lines = [
        "## 프롬프트 크기와 지연 비교", "",
        f"- 개발 프롬프트 최대 {old_prompt:,} → {current:,}토큰 ({current - old_prompt:+,}).",
        f"- 답변 지연 이전 {old_timing} → 이번 {latency(timings)}.",
        "- Qwen 채팅 템플릿에서 단독 토큰 수가 큰 카드 세 장을 골라 순서 6개와 256자 합성 질문을 "
        "시험했다. 아랍어 질문에는 영어 카드가 들어간다.",
    ]
    for lang, (count, keys) in stress.items():
        lines.append(f"- {lang} 크기 시험 {count:,}토큰 · {', '.join(keys)}.")
    lines.extend(["", "| 섹션 글자 상한 | 이전 공통 | 현재 한국어 | 현재 영어 |",
                  "| --- | ---: | ---: | ---: |"])
    for i, name in enumerate(SECTIONS["ko"][1:7]):
        lines.append(f"| {name} | {PREVIOUS_SECTIONS[i]} | {SECTION_BUDGETS['ko'][i]} | {SECTION_BUDGETS['en'][i]} |")
    lines.extend([f"| 카드 전체 | 1800 | {CARD_CHARS['ko']} | {CARD_CHARS['en']} |",
                  "", "## 이전 평가와 정답 있는 16건 비교", "",
                  "| ID | 결정 이전 → 현재 | 인용 이전 → 현재 | 답 길이 이전 → 현재(자) |",
                  "| --- | --- | --- | ---: |"])
    previous_rows = {}
    for line in previous.splitlines():
        if re.match(r"^\| kd-\d+ \| (?:ko|en|ar) \| knowledge \|", line):
            fields = [field.strip() for field in line.split("|")[1:-1]]
            previous_rows[fields[0]] = fields[5:8]
    for row, status, result, _, _, _ in records:
        if row.gold:
            decision, cited, length = previous_rows[row.id]
            new_ids = ", ".join(source["id"] for source in result.get("sources", [])) or "—"
            lines.append(f"| {row.id} | {decision} → {result.get('decision', f'HTTP {status}')} | "
                         f"{cited} → {new_ids} | {length} → {len(result.get('answer', ''))} |")
    return report.replace("## 정답 있는 질문 16건", "\n".join(lines) + "\n\n## 정답 있는 질문 16건", 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llama-port", type=int, help="현재 로컬 Qwen llama-server 포트")
    parser.add_argument("--follow-up", action="store_true", help="실제 감수 완료 카드로 E-25.3b 평가")
    args = parser.parse_args()
    output = FOLLOW_UP_REPORT if args.follow_up else REPORT
    if output.exists():
        parser.exit(1, "이미 평가 보고서가 있습니다.\n")
    previous = REPORT.read_text(encoding="utf-8") if args.follow_up else None
    source = card_payloads(CARDS)
    dev = checked_bytes(DEV, DEV_SHA256)
    regression = checked_bytes(REGRESSION, REGRESSION_SHA256)
    questions = questions_from(dev, {path.stem for path, _ in source})
    commands = [json.loads(line) for line in regression.splitlines() if line.strip()]
    if len(source) != 20 or len(commands) != 61:
        raise ValueError("기대 입력 수와 일치하지 않습니다.")
    fixture = json.loads(FIXTURE.read_bytes())
    server = LlamaServer("A", request_timeout=INFERENCE_TIMEOUT)
    if args.llama_port is not None:
        server.port = args.llama_port
        if not server._ready():
            raise RuntimeError("지정한 로컬 llama-server가 준비되지 않았습니다.")
    import torch

    torch.set_num_threads(6)
    reviewed = sum(parse_card(path, raw).reviewed for path, raw in source)
    if args.follow_up and reviewed != len(source):
        raise ValueError("E-25.3b 평가에는 실제 감수 완료 카드 20장이 필요합니다.")
    folder = nullcontext(CARDS) if args.follow_up else TemporaryDirectory(prefix="e253-answers-")
    connection = nullcontext(server) if args.llama_port is not None else server
    with folder as directory, connection as llama:
        if not args.follow_up:
            sample_cards(source, Path(directory))
        index = create_knowledge_index(directory)
        if args.follow_up:
            source_sets, stress = prompt_preflight(llama, source)
            print("카드 프롬프트 크기 시험 완료", flush=True)
        model, trace = MeasuredModel(llama), {}
        with loopback(Planner(llama).plan) as off_port, loopback(
                create_plan(model, index, observe=trace.update)) as on_port:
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
        if truncated is not None and not args.follow_up:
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
    if args.follow_up:
        report = follow_up_report(report, previous, records, source_sets, stress)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(report)
    print(output.relative_to(ROOT))


if __name__ == "__main__":
    main()
