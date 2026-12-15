"""Compare registered RAG prompts on the local Map Assistant development sets."""

import argparse
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from statistics import quantiles
from string import Template
import subprocess
from time import perf_counter
import unicodedata
from unittest.mock import patch

if not __package__:
    import _bootstrap

from tools import catalog_retrieval as retrieval
from tools import hybrid_map_assistant as hybrid
from tools.evaluation_paths import LEGACY_INTENT
from tools.map_assistant_data import INTENTS, V1_DATA, is_action_candidate, target_key
from app.llm.llama_server import CONTEXT, OUTPUT_TOKENS, GPUSampler, LlamaServer, ROOT, gpu_memory
from tools import score_map_assistant as scorer


DEV = {"v1": V1_DATA / "validation.jsonl", "v2": LEGACY_INTENT / "validation-v2.jsonl"}
TRAIN = V1_DATA / "train-t05-generative-v3.jsonl"
PROMPTS = Path(__file__).resolve().with_name("rag_prompts")
REPORT = LEGACY_INTENT / "dev-reports/e11-rag-comparison.md"
VARIANTS = {
    "k3-s0": (3, 0, "후보 3개·예시 0개의 짧은 기준"),
    "k5-s0": (5, 0, "후보를 5개로 늘려 검색 누락과 잡음 영향을 분리"),
    "k5-s3": (5, 3, "후보 5개를 유지하고 학습 예시 3개를 추가해 예시 효과를 비교"),
}
BASELINES = ("rules", "v3", "repair", "e08-hybrid")
HISTORICAL = {
    "rules": ((14, 10), (102, 98)), "v3": ((20, 19), (65, 52)),
    "repair": ((20, 19), (72, 54)), "e08-hybrid": ((18, 16), (91, 83)),
}
SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"enum": sorted(INTENTS)},
        "target": {"anyOf": [
            {"type": "object", "properties": {"kind": {"const": "none"}},
             "required": ["kind"], "additionalProperties": False},
            {"type": "object", "properties": {"kind": {"enum": ["named", "previous_layer"]},
                                              "text": {"type": "string", "minLength": 1}},
             "required": ["kind", "text"], "additionalProperties": False},
        ]},
    },
    "required": ["intent", "target"], "additionalProperties": False,
}


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as target:
        json.dump(value, target, ensure_ascii=False, indent=2)
        target.write("\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def gold_datasets():
    return {key: scorer.validate_datasets([("v1" if key == "v1" else "validation", path)],
                                          None if key == "v1" else scorer.read_catalog(retrieval.DATA / "catalog-fixture.json"))
            for key, path in DEV.items()}


def trigrams(text):
    compact = "".join(unicodedata.normalize("NFKC", text).casefold().split())
    return {compact[index:index + 3] for index in range(len(compact) - 2)} or {compact}


def similarity(left, right):
    return len(left & right) / len(left | right)


def few_shot(datasets):
    # Exclude any training row near any evaluated command before ranking examples.
    dev_grams = {row["id"]: trigrams(row["text"]) for rows in datasets.values() for row in rows}
    eligible, excluded = [], []
    for item in scorer.read_jsonl(TRAIN):
        row = item.data
        grams = trigrams(row["text"])
        if any(similarity(grams, other) >= .60 for other in dev_grams.values()):
            excluded.append(row["id"])
        else:
            eligible.append((row, grams))
    selections = {}
    for row_id, grams in dev_grams.items():
        ranked = sorted(eligible, key=lambda item: (-similarity(grams, item[1]), item[0]["id"]))
        groups, picked = set(), []
        for row, _ in ranked:
            if row["groupId"] not in groups:
                groups.add(row["groupId"])
                picked.append(row)
            if len(picked) == max(count for _, count, _ in VARIANTS.values()):
                break
        selections[row_id] = picked
    return selections, excluded


def examples_text(rows):
    if not rows:
        return ""
    lines = ["Training examples (interpret only the final user message):"]
    for row in rows:
        kind, phrase = target_key(row["target"])
        target = {"kind": kind, "text": phrase} if phrase else {"kind": kind}
        lines.append("Input: " + json.dumps(row["text"], ensure_ascii=False))
        lines.append("Output: " + hybrid.encode_result({"intent": row["intent"], "target": target}))
    return "\n".join(lines)


def prepare(datasets, directory):
    import torch

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    entries = retrieval.load_catalog(retrieval.DATA / "catalog-fixture.json")
    index = retrieval.CatalogRetriever(entries, method="hybrid", encoder=retrieval.E5Encoder("cpu"), lexical_weight=.25)
    picks, excluded = few_shot(datasets)
    max_k = max(k for k, _, _ in VARIANTS.values())
    rankings, messages, retrieval_times = {}, {name: {} for name in VARIANTS}, {}
    templates = {name: Template((PROMPTS / f"{name}.txt").read_text(encoding="utf-8")) for name in VARIANTS}
    for rows in datasets.values():
        for row in rows:
            row_id = row["id"]
            start = perf_counter()
            rankings[row_id] = [key for key, _ in index.rank(row["text"])[:max_k]]
            retrieval_times[row_id] = (perf_counter() - start) * 1000
            for name, (k, count, _) in VARIANTS.items():
                if len(picks[row_id]) < count:
                    raise ValueError("중복 제외 후 사용할 학습 예시가 부족합니다.")
                candidates = "\n".join("- " + json.dumps(entries[key], ensure_ascii=False)
                                       for key in rankings[row_id][:k])
                system = templates[name].substitute(candidates=candidates, examples=examples_text(picks[row_id][:count]))
                messages[name][row_id] = [{"role": "system", "content": system}, {"role": "user", "content": row["text"]}]
    del index
    write_json(directory / "prepared.json", {
        "candidateKeys": rankings, "exampleIds": {key: [row["id"] for row in rows] for key, rows in picks.items()},
        "excludedExamples": sorted(excluded), "retrievalMs": retrieval_times,
        "promptHashes": {name: sha256((PROMPTS / f"{name}.txt").read_bytes()).hexdigest() for name in VARIANTS},
    })
    print(f"CPU 후보 준비 완료 {len(rankings)}행, 근접 학습 행 제외 {len(excluded)}개", flush=True)
    return messages


def prediction(row_id, reply, millis):
    return {"id": row_id, "reply": reply, "latencyMs": millis}


def save_predictions(directory, name, split, rows):
    output = directory / f"{name}-{split}.jsonl"
    with output.open("x", encoding="utf-8", newline="\n") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def elapsed(start):
    return (perf_counter() - start) * 1000


def evaluate_rag(directory, datasets, models):
    from tools.serve_map_assistant import has_target_boundary, parse_answer

    messages = prepare(datasets, directory)
    for model in models:
        with GPUSampler() as memory, LlamaServer(model) as server:
            condition = {"before": memory.before, "loaded": gpu_memory(), "loadSeconds": server.load_seconds,
                         "command": server.command, "variants": {}}
            seed = next(iter(messages["k3-s0"].values()))
            server.complete(seed, SCHEMA)
            print(f"{model} 준비, 워밍업 제외 · VRAM 시작 {memory.before}", flush=True)
            for name in VARIANTS:
                start_variant = perf_counter()
                stats = {"splits": {}}
                for split, rows in datasets.items():
                    first, raw_first, repeats, raw_repeats = [], {}, [], {}
                    outcomes = Counter()
                    for pass_index, predictions, raw_results in ((1, first, raw_first), (2, repeats, raw_repeats)):
                        for row in rows:
                            text, row_id = row["text"], row["id"]
                            start = perf_counter()
                            completion = server.complete(messages[name][row_id], SCHEMA)
                            result = hybrid.encode_result(hybrid.repair_reply(text, completion.reply))
                            predictions.append(prediction(row_id, result, elapsed(start)))
                            raw_results[row_id] = completion.reply
                            if completion.prompt_tokens + OUTPUT_TOKENS > CONTEXT:
                                raise ValueError(f"프롬프트가 예약 출력과 함께 컨텍스트를 초과합니다 ({row_id}).")
                            if pass_index == 1:
                                outcomes["maxPromptTokens"] = max(outcomes["maxPromptTokens"], completion.prompt_tokens)
                                outcomes["maxOutputTokens"] = max(outcomes["maxOutputTokens"], completion.output_tokens)
                                outcomes["thinking"] += completion.thinking
                                outcomes["truncated"] += completion.finish == "length"
                                original = parse_answer(completion.reply)
                                phrase = original["target"].get("text") if original else None
                                outcomes["rawFormat"] += original is None
                                outcomes["rawBoundary"] += bool(phrase and not has_target_boundary(text, phrase))
                        print(f"{model}/{name} {split} 실행 {pass_index}/2 ({len(rows)}행)", flush=True)
                    save_predictions(directory, f"{model}-{name}", split, first)
                    stats["splits"][split] = {**outcomes, "rows": len(rows),
                        "rawChanged": [r["id"] for r in first if raw_first[r["id"]] != raw_repeats[r["id"]]],
                        "replyChanged": [a["id"] for a, b in zip(first, repeats, strict=True)
                                         if (a["id"], a["reply"]) != (b["id"], b["reply"])],
                    }
                stats["peak"] = memory.peak(start_variant, perf_counter())
                condition["variants"][name] = stats
                write_json(directory / f"{model}-{name}-diagnostics.json", stats)
            condition["peak"] = max([condition["loaded"]["used"], *(used for _, used in memory.samples)])
        write_json(directory / f"{model}-server.json", condition)


def evaluate_baselines(directory, datasets):
    with GPUSampler() as memory:
        device, infer = hybrid.load_v3()
        if device != "cuda":
            raise RuntimeError("E-08과 같은 v3 CUDA 비교 장치를 찾지 못했습니다.")
        p = {name: {} for name in BASELINES}
        model_calls = 0
        hybrid_peak = 0
        for split, rows in datasets.items():
            for name in BASELINES:
                p[name][split] = []
            for row in rows:
                row_id, text = row["id"], row["text"]
                start_rule = perf_counter()
                rule = hybrid.encode_result(hybrid.interpret(text))
                rule_time = elapsed(start_rule)
                start_gate = perf_counter()
                trusted = hybrid.trusted_rule(text)
                trusted_reply = hybrid.encode_result(trusted) if trusted is not None else None
                gate_time = elapsed(start_gate)
                start_infer = perf_counter()
                raw = infer(text)
                raw_time = elapsed(start_infer)
                if trusted is None:
                    model_calls += 1
                    call_peak = memory.peak(start_infer, perf_counter())
                    hybrid_peak = max(hybrid_peak, call_peak or 0)
                start_repair = perf_counter()
                repaired = hybrid.encode_result(hybrid.repair_reply(text, raw))
                repair_time = elapsed(start_repair)
                replies = ((rule, rule_time), (raw, raw_time), (repaired, raw_time + repair_time),
                           (trusted_reply, gate_time) if trusted_reply is not None
                           else (repaired, gate_time + raw_time + repair_time))
                for name, (reply, ms) in zip(BASELINES, replies, strict=True):
                    p[name][split].append(prediction(row_id, reply, ms))
            for name in BASELINES:
                save_predictions(directory, name, split, p[name][split])
            print(f"E-08 기준 방식 재실행 {split} {len(rows)}행", flush=True)
        peak = max([memory.before["used"], *(used for _, used in memory.samples)])
        write_json(directory / "baselines.json", {"before": memory.before, "v3Peak": peak, "hybridPeak": hybrid_peak,
                                                  "hybridModelCalls": model_calls})


def cli_score(directory, name, split):
    output = StringIO()
    argv = ["score_map_assistant.py", "score", "--schema", split, "--gold", str(DEV[split]),
            "--predictions", str(directory / f"{name}-{split}.jsonl")]
    if split == "v2":
        argv += ["--split", "validation"]
    with patch("sys.argv", argv), redirect_stdout(output):
        scorer.main()
    return json.loads(output.getvalue())


def counts(card, metric):
    item = card[metric]
    return f"{item['count']}/{item['total']}"


def percentile(card):
    time = card["latencyMs"]
    return f"{time['p50']:.1f}/{time['p95']:.1f}"


def priorities(cards):
    overall = [card["overall"] for card in cards]
    ratios = [Fraction(row["joint"]["count"], row["joint"]["total"]) for row in overall]
    errors = sum(row[key]["count"] for row in overall for key in ("formatErrors", "boundaryErrors"))
    peak_p95 = max(row["latencyMs"]["p95"] for row in overall)
    return -min(ratios), errors, peak_p95


def comparison_table(reports, server, baselines):
    yield ("| 방식 | v1 의도·의도+대상 | v2 의도·의도+대상 | 형식 오류 v1/v2 | 경계 오류 v1/v2 | "
           "v1 한·영 의도+대상 | v2 한·영·아 의도+대상 | v1 P50/P95 (ms) | v2 P50/P95 (ms) | 최대 VRAM (MiB) |")
    yield "| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |"
    for label, (v1, v2) in reports.items():
        first, second = v1["overall"], v2["overall"]
        language_v1 = " · ".join(counts(v1["byLanguage"][lang], "joint") for lang in ("ko", "en"))
        language_v2 = " · ".join(counts(v2["byLanguage"][lang], "joint") for lang in ("ko", "en", "ar"))
        if label in BASELINES:
            peak = {"rules": "GPU 미사용", "v3": baselines["v3Peak"], "repair": baselines["v3Peak"],
                    "e08-hybrid": baselines["hybridPeak"]}[label]
        else:
            model, _, variant = label.partition("-")
            peak = server[model]["variants"][variant]["peak"]
        yield (f"| {label} | {counts(first,'intent')} · {counts(first,'joint')} | "
               f"{counts(second,'intent')} · {counts(second,'joint')} | "
               f"{first['formatErrors']['count']}/{second['formatErrors']['count']} | "
               f"{first['boundaryErrors']['count']}/{second['boundaryErrors']['count']} | "
               f"{language_v1} | {language_v2} | {percentile(first)} | {percentile(second)} | {peak} |")


def spelling_table(reports, groups):
    yield "| 방식 | 표준 의도+대상 | 변형 의도+대상 |"
    yield "| --- | ---: | ---: |"
    for name, (_, card) in reports.items():
        missed = {row["id"] for row in card["failures"]}
        values = [f"{len(ids - missed)}/{len(ids)}" for ids in groups]
        yield f"| {name} | {' | '.join(values)} |"


def determinism_table(server):
    yield ("| 방식 | 보정 전 응답 변경 v1/v2 | 보정 후 ID·응답 변경 v1/v2 | 보정 전 형식 v1/v2 | "
           "보정 전 경계 v1/v2 | 사고 출력 v1/v2 | 출력 상한 v1/v2 | 최대 입력 토큰 v1/v2 |")
    yield "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    for model, info in server.items():
        for name, item in info["variants"].items():
            values = []
            for field in ("rawChanged", "replyChanged", "rawFormat", "rawBoundary", "thinking", "truncated", "maxPromptTokens"):
                pair = [item["splits"][key].get(field, 0) for key in DEV]
                values.append("/".join(str(len(value) if isinstance(value, list) else value) for value in pair))
            yield f"| {model}-{name} | {' | '.join(values)} |"


def select(reports):
    eligible = [label for label in reports if label not in BASELINES and priorities(reports[label])[2] <= 3000]
    ordered = sorted(eligible, key=lambda label: priorities(reports[label]))
    selected = list(dict.fromkeys(label[0] for label in ordered))
    return [next(label for label in ordered if label[0] == model) for model in selected]


def failure_analysis(label, reports, datasets, annotated, rankings, directory):
    from tools.serve_map_assistant import parse_answer

    k = VARIANTS[label.partition("-")[2]][0]
    tally = Counter()
    details = []
    for (split, rows), card in zip(datasets.items(), reports[label], strict=True):
        actual = scorer.read_predictions(directory / f"{label}-{split}.jsonl")
        by_id = {row["id"]: row for row in rows}
        for error in card["failures"]:
            row_id = error["id"]
            row = by_id[row_id]
            candidates = set(rankings[row_id][:k])
            gold = annotated.get(row_id)
            if not gold:
                search = "키 주석 없음"
            elif gold <= candidates:
                search = "정답 키 전체 포함"
            else:
                search = "정답 키 일부 또는 전체 누락"
            tally[search] += 1
            labels = []
            if "intent_mismatch" in error["reasons"]:
                labels.append("의도 오류")
            if "target_mismatch" in error["reasons"]:
                labels.append("구절·대상 유형 오류")
            if "invalid_format" in error["reasons"] or "invalid_boundary" in error["reasons"]:
                labels.append("출력 오류")
            if row["language"] == "ar":
                labels.append("아랍어")
            if row.get("category") == "safety":
                labels.append("안전 문장")
            answer = parse_answer(actual[row_id][0])
            if answer and (not is_action_candidate(row["intent"], target_key(row["target"]))) and (
                    is_action_candidate(answer["intent"], target_key(answer["target"]))):
                labels.append("보류행 실행 후보")
            tally.update(labels)
            details.append((split, row_id, row["language"], row["intent"], answer["intent"] if answer else "—",
                            ", ".join(labels), search))
    yield f"분석 대상은 사전 기준에서 가장 높은 **{label}**이다. 검색 키에는 v2 보강 정답만 사용했다. 키가 없는 사례는 검색 원인을 판정하지 않았다."
    yield ""
    yield ", ".join(f"{key} {count}건" for key, count in tally.items()) or "오답 0건."
    yield ""
    yield "| dev | ID | 언어 | 정답 의도 | 예측 의도 | 오류 유형 | 후보 검색 |"
    yield "| --- | --- | --- | --- | --- | --- | --- |"
    for detail in details:
        yield f"| {' | '.join(detail)} |"


def generate_report(directory, output, datasets):
    if output.exists():
        raise FileExistsError(output)
    prepared = read_json(directory / "prepared.json")
    for variant, digest in prepared["promptHashes"].items():
        if sha256((PROMPTS / f"{variant}.txt").read_bytes()).hexdigest() != digest:
            raise ValueError(f"측정 당시 프롬프트와 파일이 다릅니다 ({variant}).")
    server = {model: read_json(directory / f"{model}-server.json") for model in ("A", "B")}
    baselines = read_json(directory / "baselines.json")
    names = [*BASELINES, *(f"{model}-{variant}" for model in server for variant in VARIANTS)]
    reports = {name: [cli_score(directory, name, split) for split in DEV] for name in names}
    entries = retrieval.load_catalog(retrieval.DATA / "catalog-fixture.json")
    annotated, _ = retrieval.load_queries(DEV["v2"], retrieval.GOLD, entries)
    groups = [{row.id for row in annotated if row.spelling == kind} for kind in ("표준", "변형")]
    winner = select(reports)
    lines = [
        "# E-11 후보 목록 프롬프트 개발 비교", "",
        "## 설정", "",
        "- A는 Qwen3.5-4B Q4_K_M, B는 Gemma 4 E4B Q4_K_M이다. E-10의 Windows CUDA 12.4 b13056을 사용했다.",
        "- E5를 CPU에서 실행해 같은 124행의 결합 검색 후보를 미리 만들었다. 문자열 가중치 0.25이며 기본 카탈로그에서 제외 대상 키를 뺐다. "
        "후보는 항목별 별칭 묶음만 프롬프트에 넣었다. 모델 서버는 후보와 예시 선택이 끝난 뒤 띄웠고 E5가 GPU를 사용하지 않았다.",
        "- v1 학습 파일에서 공백 제거·NFKC·casefold 후 문자 3-gram Jaccard를 사용했다. 어느 dev 행과라도 0.60 이상인 학습 행을 전체 풀에서 제외했다. "
        "남은 학습 행은 요청별 유사도 내림차순과 ID 사전순으로 정렬해 서로 다른 학습 그룹에서 예시를 뽑았다.",
        f"- 근접 학습 행 제외 {len(prepared['excludedExamples'])}개. 행 ID는 "
        f"{', '.join(prepared['excludedExamples']) or '없음'}이다.",
        "- 서버는 127.0.0.1, 온도 0, seed 42, 단일 슬롯, JSON 스키마 강제, 캐시 비활성이다. "
        "모델 B의 사고 예산은 0이다. 첫 워밍업 요청을 통계에서 제외했고, 각 변형은 두 dev 전체를 두 번 실행했다. "
        "지연은 첫 실행의 로컬 서버 호출과 E-08 원문 보정 시간을 포함한다. CPU 후보 준비·서버 로드·파일 입출력은 제외했다.",
        "- v1은 독립 22문장, v2는 34개 시드의 번역·유사 행 102개다. 표준·변형 소계는 키를 보강한 26시드의 78행이다. "
        "변형 21행은 독립 7문장이라 세 언어의 변형 성능 차이를 일반화하기 어렵다. 권한과 카탈로그 상태를 적용한 파이프라인 성공률은 측정 범위 밖이다.",
        "", "| 변형 | 후보 k | 예시 | 영어 지시 | 기록한 이유 |", "| --- | ---: | ---: | --- | --- |",
        *(f"| {name} | {k} | {count} | v1 | {reason} |" for name, (k, count, reason) in VARIANTS.items()),
        "", "### 실행 환경", "",
    ]
    for model, value in server.items():
        lines.extend([f"- {model} 시작 GPU 사용/여유 {value['before']['used']}/{value['before']['free']} MiB, "
                      f"로드 {value['loadSeconds']:.2f}초, 로드 직후 {value['loaded']['used']} MiB, "
                      f"프로세스 구간의 장치 전체 최대 {value['peak']} MiB.",
                      "", "```text", subprocess.list2cmdline(value["command"]), "```", ""])
    lines.extend([
        "아래 VRAM은 모든 앱을 포함한 장치 전용 메모리의 100 ms 샘플이다. 기준선의 규칙 실행은 GPU를 할당하지 않는다. "
        "v3·repair·E-08 hybrid는 이번에 한 번 생성한 v3 출력을 공유해 라우팅 경로별 실제 비용을 합산했다.",
        "", "## 기준 방식과 변형 비교", "", *comparison_table(reports, server, baselines), "",
    ])
    for name, expected in HISTORICAL.items():
        actual = tuple(tuple(card["overall"][key]["count"] for key in ("intent", "joint")) for card in reports[name])
        if actual != expected:
            lines.append(f"- {name}의 E-08 기록은 {expected}이고 이번 재현은 {actual}이다. 표는 이번 채점기 출력이다.")
    if all(tuple(tuple(card["overall"][key]["count"] for key in ("intent", "joint")) for card in reports[name]) == expected
           for name, expected in HISTORICAL.items()):
        lines.append("네 기준 방식의 v1·v2 의도 및 의도+대상 수치는 E-08 기록과 재현 결과가 일치했다.")
    lines.extend(["", "## v2 표준·변형 표기", "", *spelling_table(reports, groups), "",
                  "검색 자체의 정답 키 전체 포함 건수도 같은 보강 키로 계산했다.", "",
                  "| 후보 k | 표준 | 변형 |", "| --- | ---: | ---: |"])
    for k in sorted({definition[0] for definition in VARIANTS.values()}):
        by_spelling = []
        for group in groups:
            hits = sum(row.gold <= set(prepared["candidateKeys"][row.id][:k]) for row in annotated if row.id in group)
            by_spelling.append(f"{hits}/{len(group)}")
        lines.append(f"| {k} | {' | '.join(by_spelling)} |")
    lines.extend(["", "## 반복 실행과 보정", "",
                  "보정 전 형식 오류는 기존 서버 파서에서 거부된 응답이다. 이 파서는 JSON 구문과 의도·대상 종류의 조합을 모두 검사한다.",
                  "", *determinism_table(server), ""])
    changed = [(f"{model}-{variant}", split, stats["rawChanged"], stats["replyChanged"])
               for model, info in server.items() for variant, run in info["variants"].items()
               for split, stats in run["splits"].items() if stats["rawChanged"] or stats["replyChanged"]]
    if changed:
        lines.extend(["두 요청은 동일 메시지와 시드를 사용했다. 아래 차이는 원본 생성 단계에서 이미 관측됐다. "
                      "GPU 커널 등 더 세부적인 원인은 이번 실행에서 확인하지 못했다.", ""])
        for name, split, raw, fixed in changed:
            lines.append(f"- {name} {split} 원본 변경 {', '.join(raw) or '없음'} · 최종 변경 {', '.join(fixed) or '없음'}.")
    else:
        lines.append("모든 변형과 모델에서 두 dev 전체의 원본 응답과 보정 후 ID·응답이 일치했다.")
    lines.extend(["", "### 검색 시간을 더한 지연", "",
                  "CPU에서 사전 계산한 검색 시간과 첫 실행 추론 지연을 행별로 더했다. 이 합산은 실시간 앱의 전체 호출을 재현한 값에 해당하지 않는다.",
                  "", "| 방식 | v1 검색+추론 P95 (ms) | v2 검색+추론 P95 (ms) |",
                  "| --- | ---: | ---: |"])
    for name in names[len(BASELINES):]:
        values = []
        for split in DEV:
            saved = scorer.read_predictions(directory / f"{name}-{split}.jsonl")
            total = [ms + prepared["retrievalMs"][row_id] for row_id, (_, ms) in saved.items()]
            values.append(f"{quantiles(total, n=20, method='inclusive')[-1]:.1f}")
        lines.append(f"| {name} | {' | '.join(values)} |")
    lines.extend(["", "## 선택과 실패 분석", "",
                  "두 dev P95 모두 3초 이하인 후보에서 의도+대상 비율의 최저값을 최대화했다. "
                  "동률에서는 형식·경계 오류 합계, 두 dev 중 큰 P95, 등록 순서를 적용했다.", "",
                  "| 유력 후보 | 낮은 dev 의도+대상 비율 | 형식·경계 오류 합계 | 높은 P95 (ms) |",
                  "| --- | ---: | ---: | ---: |"])
    for label in winner:
        floor, errors, p95 = priorities(reports[label])
        lines.append(f"| {label} | {-floor:.1%} | {errors} | {p95:.1f} |")
    rejected = [label for label in names if label not in BASELINES and priorities(reports[label])[2] > 3000]
    lines.extend(["", f"D7 제외 후보 {', '.join(rejected) or '없음'}.", ""])
    if winner:
        lines.extend(failure_analysis(winner[0], reports, datasets, {row.id: row.gold for row in annotated},
                                      prepared["candidateKeys"], directory))
    else:
        lines.append("D7을 충족한 후보가 없어 최저 dev 비율이 가장 높은 변형을 참고로 분석했다.")
        best = min((name for name in names if name not in BASELINES), key=lambda name: priorities(reports[name]))
        lines.extend(failure_analysis(best, reports, datasets, {row.id: row.gold for row in annotated},
                                      prepared["candidateKeys"], directory))
    lines.extend(["", f"채점 JSONL과 실험 수치 폴더는 `{directory.as_posix()}`이다. 보고서에는 dev 문장·응답 원문을 싣지 않았다.", ""])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(lines))
    print(output, flush=True)


def main():
    parser = argparse.ArgumentParser(description="로컬 모델 후보 목록 프롬프트 평가")
    parser.add_argument("stage", choices=("rag", "baselines", "report"))
    parser.add_argument("--output-dir", type=Path, required=True, help="예측 및 수치 파일 위치")
    parser.add_argument("--report", type=Path, default=REPORT, help="새 보고서 위치")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    try:
        datasets = gold_datasets()
        if args.stage == "rag":
            evaluate_rag(args.output_dir, datasets, ("A", "B"))
        elif args.stage == "baselines":
            evaluate_baselines(args.output_dir, datasets)
        else:
            generate_report(args.output_dir, args.report, datasets)
    except (OSError, RuntimeError, ValueError, ImportError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
