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

from score_map_assistant import rate, read_jsonl


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "v2"
MODEL = ROOT / ".ai-poc" / "pretrained" / "multilingual-e5-small"
REPORT = DATA / "dev-reports" / "e09-catalog-retrieval.md"
EXCLUDED = {f"L{i}" for i in range(111, 117)}
GROUPS = {"layers": "layer", "basemaps": "basemap", "services": "service", "assets": "asset"}
LANGUAGES = ("ko", "en", "ar")
CUTOFFS = (1, 3, 5)
METHODS = ("lexical", "embedding", "hybrid")
WEIGHTS = (0.50, 0.75, 0.25)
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


def load_queries(path, entries):
    rows = read_jsonl(path, require_lf=True)
    scored, outcomes, seen = [], Counter(), set()
    for row in rows:
        data = row.data
        if "expectedOutcome" not in data:
            continue
        if data["id"] in seen or not re.fullmatch(r"v2v-\d+", data["id"]):
            raise row.error("개발용 행 ID가 아니거나 중복됩니다.")
        seen.add(data["id"])
        outcome = data["expectedOutcome"]
        status, language = outcome["status"], data["language"]
        outcomes[language, status] += 1
        if status not in {"ready", "choose"}:
            continue
        gold = frozenset([outcome["targetKey"]] if status == "ready" else outcome["candidates"])
        if len(gold) < (2 if status == "choose" else 1) or gold & EXCLUDED:
            raise row.error("정답 키 정의 또는 개발 카탈로그 범위를 확인하세요.")
        names = [set(entries.get(key, ())) for key in gold]
        union = set.union(*names)
        spelling = "표준" if data["target"].get("text") in union else "변형"
        scored.append(Query(data["id"], data["groupId"], data["text"], language, status, gold,
                            spelling, tuple(data.get("tags", ())), len(union) < sum(map(len, names))))
    return scored, outcomes, len(rows)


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
            rankings[key][row.id] = [candidate for candidate, _ in ranked(values)]
            times[key].append((elapsed + perf_counter() - start) * 1000)
    return rankings, times


def hits(queries, ranking, k, *, any_key=False):
    count = 0
    for row in queries:
        top = set(ranking[row.id][:k])
        count += bool(row.gold & top) if any_key else row.gold <= top
    return count


def pick_weight(queries, rankings):
    return max(WEIGHTS, key=lambda w: (
        *(hits(queries, rankings[w], k) for k in reversed(CUTOFFS)),
        *(hits(queries, rankings[w], k, any_key=True) for k in reversed(CUTOFFS)),
    ))


def metric(count, total):
    stats = rate(count, total)
    if not total:
        return "— (0행)"
    low, high = stats["wilson95"]
    return f"{count}/{total} ({stats['rate']:.1%}, 95% CI {low:.1%}~{high:.1%})"


def result_table(subsets, rankings, weight):
    yield "| 검색 | 구분 | 정답 키 행 | @1 전체 / 하나 이상 | @3 전체 / 하나 이상 | @5 전체 / 하나 이상 |"
    yield "| --- | --- | ---: | --- | --- | --- |"
    for method in METHODS:
        ranking = rankings[weight if method == "hybrid" else method]
        for label, rows in subsets:
            cells = []
            for k in CUTOFFS:
                all_keys = metric(hits(rows, ranking, k), len(rows))
                any_key = metric(hits(rows, ranking, k, any_key=True), len(rows))
                cells.append(f"{all_keys} / {any_key}")
            yield f"| {method} | {label} | {len(rows)} | {' | '.join(cells)} |"


def failure_table(queries, rankings, weight):
    yield "| 검색 | 행 ID | 유형 | 정답 키 실제 순위 | 놓친 구간(전체 포함) |"
    yield "| --- | --- | --- | --- | --- |"
    for method in METHODS:
        ranking = rankings[weight if method == "hybrid" else method]
        for row in queries:
            rank_by_key = {key: rank for rank, key in enumerate(ranking[row.id], 1)}
            missed = [f"@{k}" for k in CUTOFFS if not row.gold <= set(ranking[row.id][:k])]
            if not missed:
                continue
            labels = []
            if row.same_name:
                labels.append("동명 후보")
            if row.spelling == "변형":
                labels.append("변형 표기")
            if "short" in row.tags:
                labels.append("짧은 문장")
            if row.language == "ar":
                labels.append("아랍어")
            positions = ", ".join(f"{key} {rank_by_key.get(key, '목록 없음')}" for key in sorted(row.gold))
            yield f"| {method} | {row.id} | {', '.join(labels) or '기타 순위 밀림'} | {positions} | {', '.join(missed)} |"


def catalog_size(entries):
    unique = len({name for names in entries.values() for name in names})
    names = sum(map(len, entries.values()))
    return f"{len(entries)}항목, 이름·별칭 {names}개(중복 제거 {unique}개)"


def outcome_table(outcomes):
    yield "| 언어 | 결과 있는 행 | ready | choose | 정답 없음 |"
    yield "| --- | ---: | ---: | ---: | ---: |"
    for language in (*LANGUAGES, "전체"):
        counts = Counter()
        for (lang, status), count in outcomes.items():
            if lang == language or language == "전체":
                counts[status] += count
        total = sum(counts.values())
        ready, choose = counts["ready"], counts["choose"]
        yield f"| {language} | {total} | {ready} | {choose} | {total - ready - choose} |"


def weight_table(queries, rankings):
    yield "| 회차 | 문자열 / E5 가중치 | 이유 | 전체 포함 @1 / @3 / @5 | 하나 이상 @1 / @3 / @5 |"
    yield "| --- | --- | --- | --- | --- |"
    reasons = ("균등 결합 초안", "표준 구절 일치에 더 큰 비중", "유사한 표현을 찾는 E5에 더 큰 비중")
    for index, (weight, reason) in enumerate(zip(WEIGHTS, reasons)):
        all_keys = " / ".join(f"{hits(queries, rankings[weight], k)}/{len(queries)}" for k in CUTOFFS)
        any_key = " / ".join(f"{hits(queries, rankings[weight], k, any_key=True)}/{len(queries)}" for k in CUTOFFS)
        yield f"| {index} | {weight:.2f} / {1-weight:.2f} | {reason} | {all_keys} | {any_key} |"


def scale_report(label, queries, results, weight):
    ranks, times = results
    by_language = [(lang, [row for row in queries if row.language == lang]) for lang in LANGUAGES]
    by_spelling = [(kind, [row for row in queries if row.spelling == kind]) for kind in ("표준", "변형")]
    choose = [("choose", [row for row in queries if row.status == "choose"])]
    yield from [f"## {label} 카탈로그", "", "### 언어별", "", *result_table(by_language, ranks, weight),
                "", "### 표기별", "", *result_table(by_spelling, ranks, weight),
                "", "### 후보 선택 행", "", *result_table(choose, ranks, weight),
                "", "### 정답 전체를 놓친 행", "", *failure_table(queries, ranks, weight), ""]
    for method in METHODS:
        key = weight if method == "hybrid" else method
        sample = times[key]
        p95 = quantiles(sample, n=20, method="inclusive")[-1] if len(sample) > 1 else sample[0]
        missed = [f"{lang} {hits(rows, ranks[key], 5)}/{len(rows)}" for lang, rows in by_language[:2]
                  if not rows or hits(rows, ranks[key], 5) / len(rows) < 0.95]
        goal = f"미달 ({', '.join(missed)}). 위 실패 표의 실제 순위 참조" if missed else "ko·en 관측치에서 충족"
        yield f"- {method} @5 목표 {goal}. 검색 지연 P50/P95 {median(sample):.2f}/{p95:.2f} ms."
    yield ""


def render_report(queries, outcomes, total, base, scale, base_results, scale_results, repeat_count, weight, device, vram):
    counted = sum(outcomes.values())
    groups = len({row.group for row in queries})
    no_gold = Counter()
    for (_, status), count in outcomes.items():
        if status not in {"ready", "choose"}:
            no_gold[status] += count
    excluded_statuses = ", ".join(f"`{status}` {count}행" for status, count in sorted(no_gold.items()))
    lines = [
        "# E-09 카탈로그 후보 검색 개발 평가", "",
        f"- 기본 카탈로그 — {catalog_size(base)}. `default` 상태에서 `L111`~`L116`을 제외했다.",
        f"- 크기 시험 — {catalog_size(scale)}. 6종의 지도 용어 템플릿을 순환하며 고유 `E09-####` 구역 번호를 붙였다. "
        "합성 키당 영·한·아 이름을 하나씩 만들고 정규화한 전체 이름의 충돌 0건을 확인했다. "
        "일반 지도 용어는 공유하며 합성 키에는 정답을 매기지 않았다.",
        f"- 평가 대상 — validation-v2 {total}행 중 `expectedOutcome`이 있는 {counted}행을 집계했다. "
        f"적중률 분모는 정답 키가 있는 {len(queries)}행({groups}개 문장의 번역 묶음)이다. "
        f"정답 없음 {counted - len(queries)}행, `expectedOutcome` 없는 {total - counted}행과 v1 validation은 적중률에서 제외했다.",
        "- 모든 검색은 문장 전체와 전체 종류의 항목을 사용했다. 정답 의도·구절·키·세션은 순위 계산에 입력하지 않았다. "
        "`ready`는 정답 키 하나, `choose`는 전체 정답 키를 요구한다. 각 셀의 앞은 전체 포함, 뒤는 하나 이상 포함이다.",
        "- 표준/변형은 `target.text`가 정답 키 중 하나의 `names`에 원문 그대로 있는지로 나눴다. "
        "권한·세션·실행 판단은 측정 범위 밖이다. 행의 `catalogRef`가 달라도 검색 카탈로그는 동일하다.",
        "- 작은 표본이다. Wilson 95% 구간은 행 기준이며 번역 행의 상관을 반영하지 않는다. "
        "이 결과는 전체 레이어·배경 지도·서비스·시설 유형의 일반화 성능을 추정하기에 부족하다.",
        "", "## 평가 대상 집계", "", *outcome_table(outcomes), "",
        f"정답 없음 상태는 {excluded_statuses}이다.", "", "## 검색과 결합 조정", "",
        "- 문자열은 NFKC·casefold·공백 정규화 후 완전 구절에 1점을 준다. "
        "그 밖에는 이름 앞뒤 한 단어 차이까지의 문장 조각을 공백 없이 비교한 `SequenceMatcher` 최대값에 0.99를 곱한다.",
        "- E5는 로컬 `multilingual-e5-small`에서 문장에 `query: `, 이름에 `passage: `를 붙인다. "
        "패딩을 제외한 평균 풀링 후 L2 정규화하고 코사인은 소수 6자리에서 반올림한다. 두 방식 모두 항목의 이름들 중 최고점을 쓴다.",
        "- 결합은 문자열 점수와 `(코사인 + 1) / 2`의 가중합이다. 모든 순위는 점수 내림차순, 동점은 키 사전순이다. "
        "기본 카탈로그에서 전체 포함 @5→@3→@1, 하나 이상 포함 @5→@3→@1 순으로 비교하고 동점은 초안 쪽을 유지했다.",
        "", *weight_table(queries, base_results[0]), "",
        f"총 조정 {len(WEIGHTS)-1}회. 최종 문자열 가중치 {weight:.2f}. "
        f"기본 카탈로그의 {repeat_count}개 (문장, 검색 방식) 전체 키 순위가 두 실행에서 일치했다. "
        "크기 시험은 선택한 가중치로 1회 실행했다.", "",
        *scale_report("기본", queries, base_results, weight),
        *scale_report("10배", queries, scale_results, weight),
        f"측정 장치 `{device}`. 모델 로드와 이름 임베딩 사전 계산은 요청 지연에서 제외했다. "
        f"문자열 검색 VRAM 0 MiB. E5·결합 공용 프로세스 최대 할당/예약 {vram[0]:.1f}/{vram[1]:.1f} MiB "
        "(모델과 10배 인덱스 포함).", "",
        "동명 후보의 `choose`는 k=1에서 전체 포함이 불가능하다. 아랍어는 원어민 검수 전으로 참고용이다. "
        "변형 또는 짧은 문장의 정답 키가 없다면 해당 유형의 성능과 실패 원인은 이 평가에서 판단할 수 없다.", "",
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
        queries, outcomes, total = load_queries(DATA / "validation-v2.jsonl", entries)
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
                if [key for key, _ in index.rank(row.text)] != expected[row.id]:
                    raise ValueError(f"{method} 반복 순위 불일치 ({row.id}).")
                repeat_count += 1
        expanded = expanded_catalog(entries)
        del index
        wide = CatalogRetriever(expanded, encoder=encoder)
        scale = collect(wide, queries, (weight,))
        content = render_report(
            queries, outcomes, total, entries, expanded, base, scale, repeat_count, weight, encoder.device, encoder.memory(),
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            output.write(content)
        print(f"{len(queries)}행 검색 평가 완료 ({encoder.device}).")
    except (OSError, ValueError, RuntimeError, ImportError, KeyError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
