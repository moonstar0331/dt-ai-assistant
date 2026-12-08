"""Rank catalog keys and measure retrieval on the v2 development set."""

import argparse
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
from statistics import median, quantiles
from time import perf_counter
import unicodedata

from score_map_assistant import rate, read_jsonl, string


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "v2"
MODEL = ROOT / ".ai-poc" / "pretrained" / "multilingual-e5-small"
GOLD = DATA / "dev-retrieval-gold.jsonl"
REPORT = DATA / "dev-reports" / "e09-catalog-retrieval-v2.md"
EXCLUDED = {f"L{i}" for i in range(111, 117)}
GROUPS = {"layers": "layer", "basemaps": "basemap", "services": "service", "assets": "asset"}
LANGUAGES = ("ko", "en", "ar")
CUTOFFS = (1, 3, 5)
METHODS = ("lexical", "embedding", "hybrid")
WEIGHTS = (0.50, 0.75, 0.25)
SPELLINGS = ("표준", "변형")
WORD = re.compile(r"[^\W_]+")
SYNTHETIC_NAMES = (
    ("Building footprints", "건물 윤곽", "مساقط المباني"),
    ("Transport links", "교통 연결로", "وصلات النقل"),
    ("Survey contours", "측량 등고선", "خطوط المسح الكنتورية"),
    ("Street basemap", "도로 배경 지도", "خريطة الشوارع الأساسية"),
    ("Environmental study", "환경 분석", "دراسة البيئة"),
    ("Public facilities", "공공 시설", "المرافق العامة"),
)


def folded(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def lexical_name(name):
    name = folded(name)
    left = r"(?<![a-z0-9])" if re.fullmatch(r"[a-z0-9]", name[0]) else ""
    right = r"(?![a-z0-9])" if re.fullmatch(r"[a-z0-9]", name[-1]) else ""
    words = WORD.findall(name)
    return re.compile(left + re.escape(name) + right), "".join(words), len(words)


def candidate_windows(words, size):
    for width in range(max(1, size - 1), min(len(words), size + 1) + 1):
        for start in range(len(words) - width + 1):
            yield "".join(words[start:start + width])


class E5Encoder:
    def __init__(self, device):
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        import torch
        from transformers import AutoModel, AutoTokenizer

        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.torch = torch
        self.device = device
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
        self.model = AutoModel.from_pretrained(MODEL, local_files_only=True).eval().to(device)

    def encode(self, values, prefix):
        torch = self.torch
        chunks = []
        with torch.inference_mode():
            for start in range(0, len(values), 32):
                batch = self.tokenizer(
                    [prefix + value for value in values[start:start + 32]],
                    padding=True, truncation=True, max_length=512, return_tensors="pt",
                ).to(self.device)
                vectors = self.model(**batch).last_hidden_state
                mask = batch["attention_mask"].unsqueeze(-1)
                means = (vectors * mask).sum(dim=1) / mask.sum(dim=1)
                chunks.append(torch.nn.functional.normalize(means, dim=1))
            return torch.cat(chunks)

    def scores(self, text, passages):
        with self.torch.inference_mode():
            query = self.encode([text], "query: ")[0]
            return (passages @ query).clamp(-1, 1).tolist()

    def memory(self):
        if self.device == "cuda":
            return (self.torch.cuda.max_memory_allocated() / 2**20, self.torch.cuda.max_memory_reserved() / 2**20)
        return (0.0, 0.0)


def ranked(scores):
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def combine(lexical, embedding, weight):
    # E5 cosine is mapped from [-1, 1] to the lexical score's [0, 1] scale.
    return {key: weight * value + (1 - weight) * (embedding[key] + 1) / 2 for key, value in lexical.items()}


class CatalogRetriever:
    def __init__(self, entries, *, method="hybrid", encoder=None, lexical_weight=0.50):
        if method not in METHODS:
            raise ValueError(f"Unknown search method: {method}")
        if not 0 <= lexical_weight <= 1:
            raise ValueError("lexical_weight must be between 0 and 1")
        if method != "lexical" and encoder is None:
            raise ValueError("Embedding and hybrid search require an E5Encoder")
        self.method = method
        self.encoder = encoder
        self.lexical_weight = lexical_weight
        self.names = tuple(sorted({name for names in entries.values() for name in names}))
        by_name = {name: index for index, name in enumerate(self.names)}
        self.indices = {key: tuple(by_name[name] for name in names) for key, names in entries.items()}
        self.patterns = [lexical_name(name) for name in self.names]
        self.passages = encoder.encode(self.names, "passage: ") if encoder else None

    def by_key(self, values):
        return {key: max(values[index] for index in indices) for key, indices in self.indices.items()}

    def lexical_scores(self, text):
        query = folded(text)
        words = WORD.findall(query)
        windows = {}
        values = []
        for pattern, compact, size in self.patterns:
            if pattern.search(query):
                values.append(1.0)
                continue
            if size not in windows:
                windows[size] = tuple(candidate_windows(words, size))
            similarity = max((SequenceMatcher(None, compact, part, autojunk=False).ratio()
                              for part in windows[size]), default=0.0)
            values.append(similarity * 0.99)
        return self.by_key(values)

    def embedding_scores(self, text):
        values = self.encoder.scores(text, self.passages)
        return self.by_key([round(value, 6) for value in values])

    def rank(self, text) -> list[tuple[str, float]]:
        """Rank every catalog key using the full query and a key-sorted tie break."""
        if self.method == "lexical":
            return ranked(self.lexical_scores(text))
        if self.method == "embedding":
            return ranked(self.embedding_scores(text))
        return ranked(combine(self.lexical_scores(text), self.embedding_scores(text), self.lexical_weight))


def load_catalog(path):
    fixture = json.loads(path.read_text(encoding="utf-8"))
    state = fixture["states"]["default"]
    removed = set(state.get("remove", [])) | EXCLUDED
    entries = {}
    for group, kind in GROUPS.items():
        for entry in fixture["base"][group] + state.get("add", {}).get(kind, []):
            if entry["key"] not in removed:
                entries[entry["key"]] = tuple(entry["names"])
    return entries


@dataclass(frozen=True)
class Query:
    id: str
    group: str
    text: str
    language: str
    status: str
    gold: frozenset[str]
    spelling: str
    tags: tuple[str, ...]
    same_name: bool
    gold_note: str


def load_queries(path, gold_path, entries):
    rows = {}
    for row in read_jsonl(path, require_lf=True):
        row_id = row.data.get("id")
        if not string(row_id) or not re.fullmatch(r"v2v-\d+", row_id) or row_id in rows:
            raise row.error("개발용 행 ID가 아니거나 중복됩니다.")
        rows[row_id] = row.data
    scored, groups, seen = [], set(), set()
    for gold_row in read_jsonl(gold_path):
        definition = gold_row.data
        group = definition.get("groupId")
        keys = definition.get("keys")
        row_ids = definition.get("rowIds")
        if not string(group) or group in groups:
            raise gold_row.error("groupId가 없거나 중복됩니다.")
        if not isinstance(keys, list) or not keys or not all(string(key) for key in keys):
            raise gold_row.error("keys는 하나 이상의 정답 키를 포함해야 합니다.")
        gold = frozenset(keys)
        if len(gold) != len(keys) or gold & EXCLUDED or not gold <= entries.keys():
            raise gold_row.error("중복 또는 개발 카탈로그에 없는 정답 키가 있습니다.")
        if not isinstance(row_ids, list) or not row_ids or not all(string(row_id) for row_id in row_ids):
            raise gold_row.error("rowIds는 하나 이상의 개발용 행 ID를 포함해야 합니다.")
        note = definition.get("note")
        if definition.get("source") not in ("manual", "name-match") or not isinstance(note, str):
            raise gold_row.error("정답의 source 또는 note가 올바르지 않습니다.")
        groups.add(group)
        status = "choose" if len(gold) > 1 else "ready"
        names = [set(entries[key]) for key in gold]
        union = set.union(*names)
        same_name = len(union) < sum(map(len, names))
        for row_id in row_ids:
            data = rows.get(row_id)
            if data is None or data["groupId"] != group or row_id in seen:
                raise gold_row.error(f"정답 그룹과 일치하는 고유한 개발 행이 아닙니다 ({row_id}).")
            if data["language"] not in LANGUAGES:
                raise gold_row.error(f"지원하지 않는 언어입니다 ({row_id}).")
            seen.add(row_id)
            spelling = "표준" if data["target"].get("text") in union else "변형"
            scored.append(Query(row_id, group, data["text"], data["language"], status, gold,
                                spelling, tuple(data.get("tags", ())), same_name, note))
    return scored, len(rows)


def expanded_catalog(entries):
    result = dict(entries)
    used = {folded(name) for names in entries.values() for name in names}
    for i in range(1, len(entries) * 9 + 1):
        key = f"SYN-{i:04}"
        en, ko, ar = SYNTHETIC_NAMES[(i - 1) % len(SYNTHETIC_NAMES)]
        names = (f"{en} in Sector E09-{i:04}", f"가상구역 E09-{i:04} {ko}",
                 f"{ar} في القطاع E09-{i:04}")
        new = set(map(folded, names))
        if key in result or used & new or len(new) != len(names):
            raise ValueError(f"합성 카탈로그에 중복이 있습니다 ({key}).")
        used.update(new)
        result[key] = names
    return result


def collect(index, queries, weights):
    rankings = {key: {} for key in ("lexical", "embedding", *weights)}
    times = {key: [] for key in rankings}
    for row in queries:
        start = perf_counter()
        lexical = index.lexical_scores(row.text)
        lex_time = perf_counter() - start
        start = perf_counter()
        embedding = index.embedding_scores(row.text)
        emb_time = perf_counter() - start
        for key in rankings:
            start = perf_counter()
            if key == "lexical":
                values, elapsed = lexical, lex_time
            elif key == "embedding":
                values, elapsed = embedding, emb_time
            else:
                values, elapsed = combine(lexical, embedding, key), lex_time + emb_time
            rankings[key][row.id] = ranked(values)
            times[key].append((elapsed + perf_counter() - start) * 1000)
    return rankings, times


def is_hit(row, ranking, k, any_key):
    top = {key for key, _ in ranking[row.id][:k]}
    return bool(row.gold & top) if any_key else row.gold <= top


def hits(queries, ranking, k, *, any_key=False):
    return sum(is_hit(row, ranking, k, any_key) for row in queries)


def spelling_rows(queries, spelling):
    return [row for row in queries if row.spelling == spelling]


def weight_scores(queries, ranking):
    return tuple(hits(spelling_rows(queries, spelling), ranking, k)
                 for spelling in reversed(SPELLINGS) for k in reversed(CUTOFFS))


def pick_weight(queries, rankings):
    return max(WEIGHTS, key=lambda weight: weight_scores(queries, rankings[weight]))


def metric(queries, ranking, k, *, any_key):
    if not queries:
        return "— (0행)"
    groups = {}
    count = 0
    for row in queries:
        matched = is_hit(row, ranking, k, any_key)
        count += matched
        groups[row.group] = groups.get(row.group, True) and matched
    group_hits = sum(groups.values())
    stats = rate(group_hits, len(groups))
    low, high = stats["wilson95"]
    return (f"{count}/{len(queries)}행 ({count / len(queries):.1%}) · "
            f"{group_hits}/{len(groups)}그룹 (95% CI {low:.1%}~{high:.1%})")


def result_table(subsets, rankings, weight):
    yield "| 검색 | 구분 | 정답 키 행 | @1 전체 / 하나 이상 | @3 전체 / 하나 이상 | @5 전체 / 하나 이상 |"
    yield "| --- | --- | ---: | --- | --- | --- |"
    for method in METHODS:
        ranking = rankings[weight if method == "hybrid" else method]
        for label, rows in subsets:
            cells = []
            for k in CUTOFFS:
                all_keys = metric(rows, ranking, k, any_key=False)
                any_key = metric(rows, ranking, k, any_key=True)
                cells.append(f"{all_keys} / {any_key}")
            yield f"| {method} | {label} | {len(rows)} | {' | '.join(cells)} |"


def failure_table(queries, rankings, weight):
    yield "| 검색 | 행 ID | 유형 | 정답 키 실제 순위·점수 | 놓친 구간(전체 포함) |"
    yield "| --- | --- | --- | --- | --- |"
    for method in METHODS:
        ranking = rankings[weight if method == "hybrid" else method]
        for row in queries:
            rank_by_key = {key: f"{key} {rank}위 ({score:.6f})"
                           for rank, (key, score) in enumerate(ranking[row.id], 1)}
            missed = [f"@{k}" for k in CUTOFFS if not is_hit(row, ranking, k, False)]
            if not missed:
                continue
            labels = []
            if row.same_name:
                labels.append("동명 후보")
            if row.spelling == "변형":
                labels.append("변형 철자·표현")
                if "abbreviation" in row.tags or "줄임말" in row.gold_note:
                    labels.append("줄임말")
                if "typo" in row.tags or "오타" in row.gold_note:
                    labels.append("오타")
            if "short" in row.tags:
                labels.append("짧은 문장")
            if row.language == "ar":
                labels.append("아랍어")
            positions = ", ".join(rank_by_key[key] for key in sorted(row.gold))
            yield f"| {method} | {row.id} | {', '.join(labels) or '기타 순위 밀림'} | {positions} | {', '.join(missed)} |"


def catalog_size(entries):
    unique = len({name for names in entries.values() for name in names})
    names = sum(map(len, entries.values()))
    return f"{len(entries)}항목, 이름·별칭 {names}개(중복 제거 {unique}개)"


def outcome_table(queries):
    yield "| 언어 | 채점 행 | ready | choose | 표준 | 변형 |"
    yield "| --- | ---: | ---: | ---: | ---: | ---: |"
    for language in (*LANGUAGES, "전체"):
        rows = [row for row in queries if language in (row.language, "전체")]
        statuses = Counter(row.status for row in rows)
        spellings = Counter(row.spelling for row in rows)
        yield (f"| {language} | {len(rows)} | {statuses['ready']} | {statuses['choose']} | "
               f"{spellings['표준']} | {spellings['변형']} |")


def weight_table(queries, rankings, selected):
    yield "| 회차 | 문자열 / E5 가중치 | 의도와 선택 근거 | 변형 전체 포함 @1 / @3 / @5 | 표준 전체 포함 @1 / @3 / @5 |"
    yield "| --- | --- | --- | --- | --- |"
    reasons = ("균등 결합 초안", "표준 구절 일치에 더 큰 비중", "유사한 표현을 찾는 E5에 더 큰 비중")
    metrics = ("변형 @5", "변형 @3", "변형 @1", "표준 @5", "표준 @3", "표준 @1")
    best = weight_scores(queries, rankings[selected])
    for index, (weight, reason) in enumerate(zip(WEIGHTS, reasons)):
        scores = weight_scores(queries, rankings[weight])
        difference = next((name for name, left, right in zip(metrics, best, scores) if left != right), None)
        if weight == selected:
            decision = "선택 (사전 기록 기준)"
        elif difference is None:
            decision = "선택과 동률, 사전 기록 우선순위 적용"
        else:
            decision = f"선택보다 {difference} 열세"
        cells = []
        for spelling in reversed(SPELLINGS):
            rows = spelling_rows(queries, spelling)
            cells.append(" / ".join(f"{hits(rows, rankings[weight], k)}/{len(rows)}" for k in CUTOFFS) if rows else "—")
        yield f"| {index} | {weight:.2f} / {1-weight:.2f} | {reason} · {decision} | {' | '.join(cells)} |"


def scale_report(label, queries, results, weight):
    ranks, times = results
    by_language = [(lang, [row for row in queries if row.language == lang]) for lang in LANGUAGES]
    by_spelling = [(kind, spelling_rows(queries, kind)) for kind in SPELLINGS]
    choose = [("choose", [row for row in queries if row.status == "choose"])]
    yield from [f"## {label} 카탈로그", "", "### 언어별", "", *result_table(by_language, ranks, weight),
                "", "### 표기별", "", *result_table(by_spelling, ranks, weight),
                "", "### 후보 선택 행", "", *result_table(choose, ranks, weight),
                "", "### 정답 전체를 놓친 행", "", *failure_table(queries, ranks, weight), ""]
    for method in METHODS:
        key = weight if method == "hybrid" else method
        sample = times[key]
        p95 = quantiles(sample, n=20, method="inclusive")[-1] if len(sample) > 1 else sample[0]
        missed = [row.id for lang, rows in by_language[:2]
                  if rows and hits(rows, ranks[key], 5) / len(rows) < 0.95
                  for row in rows if not is_hit(row, ranks[key], 5, False)]
        goal = (f"미달. 해당 언어의 @5 실패는 {', '.join(missed)} (위 표에서 원인·순위 확인)"
                if missed else "ko·en 관측치에서 충족")
        yield f"- {method} @5 목표 {goal}. 검색 지연 P50/P95 {median(sample):.2f}/{p95:.2f} ms."
    variants = spelling_rows(queries, "변형")
    if variants:
        comparisons = [f"{method} " + "/".join(str(hits(variants, ranks[key], k)) for k in CUTOFFS)
                       for method, key in zip(METHODS, ("lexical", "embedding", weight))]
        yield f"- 변형 {len(variants)}행의 전체 포함 @1/@3/@5 건수는 {', '.join(comparisons)}이다."
    yield ""


def render_report(queries, total, base, scale, base_results, scale_results, repeat_count, weight, device, vram):
    groups = len({row.group for row in queries})
    variants = spelling_rows(queries, "변형")
    variant_groups = len({row.group for row in variants})
    lines = [
        "# E-09 카탈로그 후보 검색 재평가", "",
        f"- 기본 카탈로그 — {catalog_size(base)}. `default` 상태에서 `L111`~`L116`을 제외했다.",
        f"- 크기 시험 — {catalog_size(scale)}. 6종의 지도 용어 템플릿을 순환하며 고유 `E09-####` 구역 번호를 붙였다. "
        "합성 키당 영·한·아 이름을 하나씩 만들고 정규화한 전체 이름의 충돌 0건을 확인했다. "
        "일반 지도 용어는 공유하며 합성 키에는 정답을 매기지 않았다.",
        f"- 평가 대상 — validation-v2 {total}행 중 `dev-retrieval-gold.jsonl`의 `rowIds`와 `groupId`가 일치하는 "
        f"{len(queries)}행({groups}개 문장의 번역 묶음)이다. 기존 `expectedOutcome` 기반 6행은 보강 파일에 포함되어 "
        f"한 번만 집계했다. 보강 파일에 없는 {total - len(queries)}행과 v1 validation은 분모에 넣지 않았다.",
        "- 모든 검색은 문장 전체와 전체 종류의 항목을 사용했다. 정답 의도·구절·키·세션은 순위 계산에 입력하지 않았다. "
        "`ready`는 정답 키 하나, `choose`는 전체 정답 키를 요구한다. 각 셀의 앞은 전체 포함, 뒤는 하나 이상 포함이다.",
        "- 표준/변형은 `target.text`가 정답 키 중 하나의 `names`에 원문 그대로 있는지로 나눴다. "
        "권한·세션·실행 판단은 측정 범위 밖이다. 행의 `catalogRef`가 달라도 검색 카탈로그는 동일하다.",
        f"- 작은 표본이다. 변형은 {len(variants)}행, 독립 문장은 {variant_groups}개다. "
        "Wilson 95% 구간은 그룹 성공률에 적용했다. 각 구간에서 해당 표기·언어 집계에 포함된 같은 `groupId`의 "
        "번역 행이 모두 각 포함 조건을 만족할 때 그 그룹을 1회 성공으로 센다. "
        "따라서 행 적중률과 그룹 성공률의 분모와 점추정이 달라질 수 있다.",
        "", "## 평가 대상 집계", "", *outcome_table(queries), "", "## 검색과 결합 조정", "",
        "- 문자열은 NFKC·casefold·공백 정규화 후 완전 구절에 1점을 준다. "
        "그 밖에는 이름 앞뒤 한 단어 차이까지의 문장 조각을 공백 없이 비교한 `SequenceMatcher` 최대값에 0.99를 곱한다.",
        "- E5는 로컬 `multilingual-e5-small`에서 문장에 `query: `, 이름에 `passage: `를 붙인다. "
        "패딩을 제외한 평균 풀링 후 L2 정규화하고 코사인은 소수 6자리에서 반올림한다. 두 방식 모두 항목의 이름들 중 최고점을 쓴다.",
        "- 결합은 문자열 점수와 `(코사인 + 1) / 2`의 가중합이다. 모든 순위는 점수 내림차순, 동점은 키 사전순이다. "
        "사전 기록대로 기본 카탈로그의 변형 전체 포함 @5→@3→@1, 다음으로 표준의 같은 지표를 비교했다. "
        "동률에서는 문자열 가중치 0.50→0.75→0.25 순으로 선택했다.",
        "", *weight_table(queries, base_results[0], weight), "",
        f"이번 재평가에서 조정 {len(WEIGHTS)-1}회. 최종 문자열 가중치 {weight:.2f}. "
        f"기본 카탈로그의 {repeat_count}개 (문장, 검색 방식) 전체 키 순위가 두 실행에서 일치했다. "
        "크기 시험은 선택한 가중치로 1회 실행했다.", "",
        *scale_report("기본", queries, base_results, weight),
        *scale_report("10배", queries, scale_results, weight),
        f"측정 장치 `{device}`. 모델 로드와 이름 임베딩 사전 계산은 요청 지연에서 제외했다. "
        f"문자열 검색 VRAM 0 MiB. E5·결합 공용 프로세스 최대 할당/예약 {vram[0]:.1f}/{vram[1]:.1f} MiB "
        "(모델과 10배 인덱스 포함).", "",
        "동명 후보의 `choose`는 k=1에서 전체 포함이 불가능하다. 실패 표의 줄임말·오타는 평가 행 태그 또는 "
        "보강 파일의 그룹 주석에 근거한 분류이며, 검색 실패의 인과를 입증하지 않는다. 아랍어는 원어민 검수 전으로 참고용이다.", "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="개발셋에서 세 가지 카탈로그 검색을 평가합니다.")
    parser.add_argument("--output", type=Path, default=REPORT, help="새 Markdown 보고서 경로")
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise FileExistsError(f"{args.output}: 기존 파일은 덮어쓰지 않습니다.")
        entries = load_catalog(DATA / "catalog-fixture.json")
        queries, total = load_queries(DATA / "validation-v2.jsonl", GOLD, entries)
        if not queries:
            raise ValueError("정답 키가 있는 개발셋 행이 없습니다.")
        encoder = E5Encoder(args.device)
        index = CatalogRetriever(entries, encoder=encoder)
        base = collect(index, queries, WEIGHTS)
        weight = pick_weight(queries, base[0])
        index.lexical_weight = weight
        repeat_count = 0
        for method in METHODS:
            index.method = method
            expected = base[0][weight if method == "hybrid" else method]
            for row in queries:
                if index.rank(row.text) != expected[row.id]:
                    raise ValueError(f"{method} 반복 순위 불일치 ({row.id}).")
                repeat_count += 1
        expanded = expanded_catalog(entries)
        del index
        wide = CatalogRetriever(expanded, encoder=encoder)
        scale = collect(wide, queries, (weight,))
        content = render_report(
            queries, total, entries, expanded, base, scale, repeat_count, weight, encoder.device, encoder.memory(),
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            output.write(content)
        print(f"{len(queries)}행 검색 평가 완료 ({encoder.device}).")
    except (OSError, ValueError, RuntimeError, ImportError, KeyError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
