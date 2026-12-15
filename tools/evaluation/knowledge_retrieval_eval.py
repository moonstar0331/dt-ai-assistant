"""Run the three preregistered knowledge retrieval variants on the fixed development set."""

import argparse
from collections import Counter
import ctypes
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from statistics import mean, median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.retrieval.card_format import CARDS, ROOT
from tools.catalog_retrieval import E5Encoder, folded
from tools.evaluation_paths import KNOWLEDGE_ANSWERS
from app.retrieval.knowledge_retrieval import KnowledgeIndex, card_payloads, parse_card

DEV = KNOWLEDGE_ANSWERS / "dev-questions.jsonl"
REPORT = KNOWLEDGE_ANSWERS / "dev-reports" / "e25-2-retrieval.md"
DEV_SHA256 = "39e16e55a7e5b8ef84a2c018cfbdd1141852df3b917ddc06239cf8e74324d9e4"
VARIANTS = (("V1", True, 0.25), ("V2", False, 0.25), ("V3", True, 0.50))
LANGUAGES = ("ko", "en", "ar")
POSITIVE = ("explain", "recommend", "howto")
NEGATIVE = ("api", "out_of_scope")
COMPOSITION = {"explain": 6, "recommend": 5, "howto": 5, "api": 6, "out_of_scope": 5, "command": 3}


@dataclass(frozen=True)
class Question:
    id: str
    lang: str
    type: str
    text: str
    gold: frozenset[str]


def questions_from(raw, card_ids):
    normalized = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    digest = sha256(normalized).hexdigest()
    if digest != DEV_SHA256:
        raise ValueError(f"개발 질문의 LF 정규화 SHA-256 불일치: {digest}")
    questions, ids = [], set()
    for line_number, line in enumerate(normalized.decode("utf-8").splitlines(), 1):
        row = json.loads(line)
        if (not isinstance(row, dict) or row.keys() != {"id", "lang", "type", "text", "gold"}
                or not isinstance(row["id"], str) or not row["id"].strip() or row["id"] in ids
                or row["lang"] not in LANGUAGES or row["type"] not in COMPOSITION
                or not isinstance(row["text"], str) or not row["text"].strip()
                or not isinstance(row["gold"], list) or not all(isinstance(key, str) for key in row["gold"])
                or not set(row["gold"]) <= card_ids or len(row["gold"]) != len(set(row["gold"]))
                or bool(row["gold"]) != (row["type"] in POSITIVE)):
            raise ValueError(f"개발 질문 {line_number}행의 형식 또는 정답 키가 올바르지 않습니다.")
        questions.append(Question(row["id"], row["lang"], row["type"], row["text"], frozenset(row["gold"])))
        ids.add(row["id"])
    if Counter(row.type for row in questions) != COMPOSITION or Counter(row.lang for row in questions) != {
            language: 10 for language in LANGUAGES}:
        raise ValueError("사전 등록한 개발 질문 구성이 아닙니다.")
    return questions


def first_gold(row, ranking):
    return next((rank for rank, (key, _, _) in enumerate(ranking, 1) if key in row.gold), None)


def measures(rows, rankings):
    ranks = [first_gold(row, rankings[row.id]) for row in rows]
    return (sum(rank == 1 for rank in ranks),
            sum(rank is not None and rank <= 3 for rank in ranks),
            mean(1 / rank if rank is not None else 0.0 for rank in ranks))


def top_scores(rows, rankings):
    return [rankings[row.id][0][1] for row in rows]


def markdown(text):
    return text.replace("|", r"\|").replace("\n", " ")


def score_range(rows, rankings):
    scores = top_scores(rows, rankings)
    return f"{min(scores):.6f} / {median(scores):.6f} / {max(scores):.6f}"


def threshold_lines(positive, negative, rankings):
    positive_floor = min(top_scores(positive, rankings))
    negative_ceiling = max(top_scores(negative, rankings))
    lines = [f"- 정답 있음 최솟값 {positive_floor:.6f} · 정답 없음 최댓값 {negative_ceiling:.6f}."]
    if negative_ceiling < positive_floor:
        midpoint = (negative_ceiling + positive_floor) / 2
        lines.append(f"- 개발용 30문장 기준 잠정값 τ = **{midpoint:.9f}**. 두 집단은 분리됐고 오분류는 0건이다.")
        return lines

    positives = [row.id for row in positive if rankings[row.id][0][1] <= negative_ceiling]
    negatives = [row.id for row in negative if rankings[row.id][0][1] >= positive_floor]
    lines.extend([
        "- 개발용 30문장 기준 정답 유무의 점수 구간이 겹친다. 이 절의 수치를 잠정 비교로만 사용하고 τ는 미확정이다.",
        f"- 겹치는 정답 있음 ID ({len(positives)}건) · {', '.join(positives)}.",
        f"- 겹치는 정답 없음 ID ({len(negatives)}건) · {', '.join(negatives)}.",
        f"- 정답 있음을 모두 통과시키면 정답 없음 {len(negatives)}건이 오통과한다. "
        f"정답 없음을 모두 차단하면 정답 있음 {len(positives)}건을 놓친다.",
    ])
    return lines


def grams(text):
    compact = folded(text).replace(" ", "")
    return {compact[index:index + 3] for index in range(len(compact) - 2)}


def overlapping_examples(rows, cards):
    samples = [(card.id, lang, example, grams(example)) for card in cards for lang, example in card.examples]
    pairs = []
    for row in rows:
        query = grams(row.text)
        for key, lang, example, candidate in samples:
            union = query | candidate
            if union and (jaccard := len(query & candidate) / len(union)) >= 0.60:
                pairs.append((row.id, key, lang, example, jaccard))
    return pairs


def component_rank(row, ranking, component):
    ordered = sorted(ranking, key=lambda hit: (-hit[2][component], hit[0]))
    return first_gold(row, ordered)


def failure_lines(positive, rankings):
    failures = [(row, first_gold(row, rankings[row.id])) for row in positive]
    failures = [(row, rank) for row, rank in failures if rank is None or rank > 3]
    if not failures:
        return ["Top-3 누락 없음."]
    lines = ["| ID | 질문 | 정답 카드 | 조합 순위 | 문자열 순위 | E5 순위 | 진단 후보 |",
             "| --- | --- | --- | ---: | ---: | ---: | --- |"]
    for row, rank in failures:
        ranking = rankings[row.id]
        lexical = component_rank(row, ranking, "lexical")
        e5 = component_rank(row, ranking, "e5")
        if min(lexical, e5) <= 3:
            note = "점수 구성"
        elif row.lang == "ar":
            note = "언어 차이 또는 점수 구성"
        else:
            note = "카드의 개념 표현 또는 점수 구성"
        lines.append(f"| {row.id} | {markdown(row.text)} | {', '.join(sorted(row.gold))} | "
                     f"{rank or '—'} | {lexical} | {e5} | {note} |")
    return lines


def working_set_mib():
    if sys.platform == "win32":
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("working_set", ctypes.c_size_t),
                        ("peak_paged", ctypes.c_size_t), ("paged", ctypes.c_size_t),
                        ("peak_nonpaged", ctypes.c_size_t), ("nonpaged", ctypes.c_size_t),
                        ("pagefile", ctypes.c_size_t), ("peak_pagefile", ctypes.c_size_t)]

        process = ctypes.windll.kernel32.GetCurrentProcess
        process.restype = wintypes.HANDLE
        get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
        get_memory.restype = wintypes.BOOL
        values = Counters()
        values.cb = ctypes.sizeof(values)
        if not get_memory(process(), ctypes.byref(values), values.cb):
            raise OSError("현재 프로세스 작업 집합을 읽을 수 없습니다.")
        return values.working_set / 2**20
    status = Path("/proc/self/status")
    if status.is_file():
        rss = re.search(r"^VmRSS:\s*(\d+)\s+kB", status.read_text(), re.M)
        if rss:
            return int(rss[1]) / 1024
    return None


def index_measurement(folder, encoder, text, *, include_examples, weight):
    before = working_set_mib()
    start = perf_counter()
    index = KnowledgeIndex(folder, encoder=encoder, include_examples=include_examples, lexical_weight=weight)
    elapsed = perf_counter() - start
    after = working_set_mib()
    start = perf_counter()
    index.search(text)
    return elapsed, (perf_counter() - start) * 1000, before, after


def make_scale(source, target):
    target.mkdir()
    for copy_number in range(1, 31):
        for path, payload in source:
            clone_id = f"scale-{copy_number:02d}-{path.stem}"
            original_id = re.escape(json.dumps(path.stem).encode("utf-8"))
            cloned, replaced = re.subn(rb'("id"\s*:\s*)' + original_id,
                                      lambda match: match[1] + json.dumps(clone_id).encode("utf-8"), payload, count=1)
            if replaced != 1:
                raise ValueError(f"합성 복제용 카드 ID를 찾을 수 없습니다. {path.name}")
            (target / f"{clone_id}.md").write_bytes(cloned)


def measurement_row(label, measurement):
    seconds, search_ms, before, after = measurement
    memory = "| 확인 불가 | 확인 불가 | 확인 불가 |" if before is None or after is None else (
        f"| {before:.1f} MiB | {after:.1f} MiB | {after - before:+.1f} MiB |")
    return f"| {label} | {seconds:.3f}초 | {search_ms:.2f} ms {memory}"


def snapshot_hash(source):
    manifest = "\n".join(f"{path.name}:{sha256(payload).hexdigest()}" for path, payload in source)
    return sha256(manifest.encode("utf-8")).hexdigest()


def render_report(questions, cards, variants, selected, load_seconds, threads, base_measure, scale_measure,
                  card_digest, changed_cards):
    positive = [row for row in questions if row.gold]
    negative = [row for row in questions if row.type in NEGATIVE]
    commands = [row for row in questions if row.type == "command"]
    lines = [
        "# E-25.2 지식 카드 개발용 검색 평가", "",
        f"- 카드 {len(cards)}장 중 감수 완료 {sum(card.reviewed for card in cards)}장. "
        "이번 검색 평가는 감수 전 카드도 포함했다.",
        f"- 평가에 사용한 카드 스냅샷 SHA-256 · \x60{card_digest}\x60. 파일명과 원본 SHA-256을 정렬해 합쳤다.",
        f"- 개발 질문 LF 정규화 SHA-256 · \x60{DEV_SHA256}\x60.",
        "- 변형은 V1(질문 예시 포함, 문자열 0.25), V2(질문 예시 제외, 문자열 0.25), "
        "V3(질문 예시 포함, 문자열 0.50)이며 각 변형을 한 번씩 평가했다.",
        "- 로컬 다국어 E5 CPU를 사용했다. 카드마다 제목·설명·사용 상황·변형별 질문 예시를 하나의 "
        "\x60passage:\x60 입력으로 만들고, 질문에는 \x60query:\x60를 붙였다. 자동 사실 블록은 제외했다.",
        "- 문자열은 기존 카탈로그의 구절 점수를 제목과 본문 줄, 변형별 질문 예시에 적용하고 가장 높은 값을 썼다. "
        "E5 코사인은 \x60(cosine + 1) / 2\x60로 환산했으며 최종 동점은 카드 ID로 정렬했다.",
        "- 선정 순서는 정답 있는 16문장의 Top-3 적중 수, MRR, V1 우선이다. "
        "V2·V3만 동률이면 등록 순서가 빠른 V2를 선택한다.",
        "", "## 정답 카드 순위", "",
        "| 변형 | 구분 | 문장 수 | Top-1 | Top-3 | MRR |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    if changed_cards:
        lines.insert(5, "- 평가 중 작업 트리에서 바뀐 카드 · " + ", ".join(changed_cards)
                     + ". 결과는 평가 시작 전에 복사한 스냅샷 기준이다.")
    subsets = [("전체", positive)]
    subsets.extend((lang, [row for row in positive if row.lang == lang]) for lang in LANGUAGES)
    subsets.extend((kind, [row for row in positive if row.type == kind]) for kind in POSITIVE)
    for key, rankings in variants.items():
        for label, rows in subsets:
            top1, top3, mrr = measures(rows, rankings)
            lines.append(f"| {key} | {label} | {len(rows)} | {top1}/{len(rows)} | {top3}/{len(rows)} | {mrr:.6f} |")
    top1, top3, mrr = measures(positive, variants[selected])
    passed = "충족" if top3 >= 15 else "미달"
    lines.extend(["", f"**선택 {selected} · Top-1 {top1}/16 · Top-3 {top3}/16 "
                  f"({100 * top3 / 16:.2f}%) · MRR {mrr:.6f} · 기준 1 {passed}**",
                  "", "## 1위 점수 분포와 임계값", "",
                  "| 변형 | 정답 있음 16건 | 정답 없음 11건 | 명령 3건 |",
                  "| --- | ---: | ---: | ---: |"])
    for key, rankings in variants.items():
        lines.append(f"| {key} | {score_range(positive, rankings)} | {score_range(negative, rankings)} | "
                     f"{score_range(commands, rankings)} |")
    lines.extend(["", "각 칸은 최소 / 중앙 / 최대다. 명령은 순위 정확도와 임계값 계산에서 제외했다.", ""])
    for key, rankings in variants.items():
        lines.extend([f"### {key}", "", *threshold_lines(positive, negative, rankings), ""])
    lines.extend(["### 명령 점수", "", "| ID | 언어 | V1 | V2 | V3 |", "| --- | --- | ---: | ---: | ---: |"])
    for row in commands:
        scores = " | ".join(f"{ranks[row.id][0][1]:.6f}" for ranks in variants.values())
        lines.append(f"| {row.id} | {row.lang} | {scores} |")
    lines.extend(["", "## Top-3 누락", "",
                  "정답 카드 중 가장 높은 순위를 기록했다. 점수별 순위가 낮으면 카드에 개념을 어떻게 "
                  "표현했는지와 언어 차이를 함께 확인한다.", ""])
    for key, rankings in variants.items():
        lines.extend([f"### {key}", "", *failure_lines(positive, rankings), ""])
    pairs = overlapping_examples(questions, cards)
    lines.extend(["## 질문 예시 유사도", "",
                  f"문자 3-gram 자카드 0.60 이상 쌍 · {len(pairs)}개. 전체 질문과 모든 한·영 카드 예시를 "
                  "정규화한 뒤 비교했다.", ""])
    if pairs:
        lines.extend(["| 질문 ID | 카드 ID | 예시 언어 | 유사도 | 카드 예시 |", "| --- | --- | --- | ---: | --- |"])
        for id_, key, lang, example, similarity in pairs:
            lines.append(f"| {id_} | {key} | {lang} | {similarity:.4f} | {markdown(example)} |")
        lines.append("")
    lines.extend(["## CPU 규모 측정", "",
                  "기존 카드 20장의 ID만 바꿔 장당 30개, 총 600장을 임시 폴더에 복제했다. "
                  "카드별 E5 벡터도 600개를 만들었다. 다양한 주제가 늘어날 때의 검색 정확도 시험은 아니다.",
                  f"E5 CPU 로드 {load_seconds:.3f}초 · 추론 스레드 {threads}개. 아래 색인 시간은 이 로드를 제외한다. "
                  "한 건 검색은 별도 규모 측정용 문장으로 실행했으며 카드 해시 확인을 포함한다.", "",
                  "| 규모 | 색인 생성 | 1건 검색 | 생성 전 RSS | 생성 직후 RSS | 증감 |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |",
                  measurement_row("20장", base_measure), measurement_row("600장", scale_measure), "",
                  "RSS는 모델을 이미 적재한 동일 CPU 프로세스의 작업 집합 스냅샷이다. "
                  "생성 중 최고치는 포함하지 않으며 프로세스의 메모리 재사용 영향을 받는다.",
                  "", "## E-25.3 연결 인터페이스", "",
                  f"서버 시작 시 \x60KnowledgeIndex(cards_dir, only_reviewed=True, "
                  f"include_examples={dict((key, flagged) for key, flagged, _ in VARIANTS)[selected]}, "
                  f"lexical_weight={dict((key, weight) for key, _, weight in VARIANTS)[selected]:.2f})\x60를 한 번 "
                  "만들고 \x60search(query: str, k: int = 3) -> list[tuple[str, float, dict[str, float]]]\x60를 "
                  "호출한다. 요소는 카드 ID, 결합 점수, 문자열·정규화 E5·코사인 점수다. "
                  "검색 시 파일 이름과 내용의 SHA-256을 비교해 변경을 반영하고, 감수 완료 카드가 없으면 빈 목록을 반환한다. "
                  f"이 PC의 20장 색인은 CPU 모델 로드 후 {base_measure[0]:.3f}초, "
                  f"1건 검색은 {base_measure[1]:.2f} ms였다."])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if REPORT.exists():
        parser.exit(1, f"기존 개발 보고서가 있습니다. {REPORT.name}\n")
    source = card_payloads(CARDS)
    cards = [parse_card(path, raw) for path, raw in source]
    if len(cards) != 20:
        raise ValueError(f"사전 등록한 실제 카드 수는 20장입니다. 현재 {len(cards)}장")
    dev_bytes = DEV.read_bytes()
    questions = questions_from(dev_bytes, {card.id for card in cards})
    positive = [row for row in questions if row.gold]
    start = perf_counter()
    encoder = E5Encoder("cpu")
    load_seconds = perf_counter() - start
    threads = min(8, os.cpu_count() or 1)
    encoder.torch.set_num_threads(threads)
    variants = {}
    with TemporaryDirectory(prefix="e252-knowledge-") as directory:
        snapshot = Path(directory) / "cards"
        snapshot.mkdir()
        for path, payload in source:
            (snapshot / path.name).write_bytes(payload)
        for key, examples, weight in VARIANTS:
            index = KnowledgeIndex(snapshot, encoder=encoder, include_examples=examples, lexical_weight=weight)
            variants[key] = {row.id: index.search(row.text, k=len(cards)) for row in questions}
            del index

        selected = max(variants, key=lambda key: measures(positive, variants[key])[1:])
        _, examples, weight = next(item for item in VARIANTS if item[0] == selected)
        probe = "일조 분석 참고 자료"
        base = index_measurement(snapshot, encoder, probe, include_examples=examples, weight=weight)
        scale_folder = Path(directory) / "scale"
        make_scale(source, scale_folder)
        scale = index_measurement(scale_folder, encoder, probe, include_examples=examples, weight=weight)

    if DEV.read_bytes() != dev_bytes:
        raise ValueError("평가 중 개발 질문 파일이 바뀌었습니다.")
    starting = {path.name: data for path, data in source}
    ending = {path.name: data for path, data in card_payloads(CARDS)}
    changed = sorted(name for name in starting.keys() | ending.keys() if starting.get(name) != ending.get(name))
    report = render_report(questions, cards, variants, selected, load_seconds, threads, base, scale,
                           snapshot_hash(source), changed)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(report)
    _, top3, _ = measures(positive, variants[selected])
    print(f"{selected} · Top-3 {top3}/16 · {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
