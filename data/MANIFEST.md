# PoC v1 데이터 매니페스트

E-02에서 확인한 아래 입력 10개와 분할 원본은 [v1 보관 폴더](archive/v1/)에 있다. SHA-256은 작업 시작 시 읽은 파일의 원시 바이트에서 계산했다. JSONL의 행 수는 레코드 수다. `split-manifest.json`은 물리 줄 수와 JSON 객체 수를 함께 적었다.

## 파일별 출처와 용도

| 파일 | 행 수 | SHA-256 | 원본 또는 작성 근거 | 생성 방법과 근거 | 용도 | 사용 현황 |
| --- | ---: | --- | --- | --- | --- | --- |
| `train.jsonl` | 78 | `9f7d6366e82d31efdabdb7496cd305a241aa72bedd841738882cee773b96b929` | T02 원본 128개 | T03 `split`에서 `groupId`로 학습 그룹을 배정 [1] | 학습 | 두 학습 CLI의 기본 입력, T04 학습 |
| `validation.jsonl` | 22 | `9f1338fe35d1e673169f46bf0e42dd3e6589174de2786e2ba81d4e9576bc5968` | T02 원본 128개 | T03 `split`에서 지정된 검증 그룹을 배정 [1] | 검증 | T04·T05 비교 및 오류 검토 |
| `test.jsonl` | 28 | `4e2e60ade87feaa26c899fc2ccd523cec3ade8057305f1ebd30c0654c662f4dd` | T02 원본 128개 | T03 `split`에서 지정된 최종 평가 그룹을 배정 [1] | 테스트 | T13 최종 평가용으로 보관 |
| `split-manifest.json` | 75줄, 객체 1개 | `c7d61c2db8d1e3d9fe3bc1772d6fcb8f4955169565d95c74f94e193c8c8194e9` | T02 원본, T03 분할 결과 | T03 `split`이 원본 해시와 세트별 집계를 기록 [1] | 중간산출물 | 분할 재현 확인 |
| `t05-augmentation.jsonl` | 66 | `0c38ac857732d508e8c7cf147e0c6a790d84786943df4a58b03fe195b683daf1` | T04 검증에서 확인한 오류 유형 | 한국어·영어 보강 예문 각 33개 추가 [2]. 개별 작성 도구·명령 미확인 | 학습 | 인코더 T05와 생성형 T05의 보강 입력 |
| `train-t05.jsonl` | 144 | `4b870ffdd7a7bf43cbc7a5df33467092c0232357b4aa1487714614fa68b22a1d` | `train.jsonl` + `t05-augmentation.jsonl` | `analyze_map_assistant.py prepare` 기본값으로 검증 후 순서대로 결합 [2] | 학습 | 인코더 T05 비교 및 생성형 보강의 재료 |
| `t05-generative-augmentation.jsonl` | 24 | `b57a718d053b3f01b5796c2ac2963ada2c648beeb5e6c50f9c04c15ea12aee4c` | 첫 생성형 모델에서 확인한 오류 유형 | 대상 생략·간접 요청·시설 필터·미지원 예문 보강 [3]. 개별 작성 도구·명령 미확인 | 학습 | 생성형 T05 첫 보강 입력 |
| `train-t05-generative.jsonl` | 168 | `7709ce67330166e0cb18cc7613b6a6206e05377f7be5515f32c525b2879c58bc` | `train-t05.jsonl` + `t05-generative-augmentation.jsonl` | 두 파일을 순서대로 이어 붙인 바이트와 일치 [3]. 당시 생성 명령 미확인 | 학습 | 첫 생성형 보강 후보 `t05-llm-v2` |
| `t05-generative-followup.jsonl` | 16 | `0c1294a28b58a430cc2345ea6c5dedd873511ca2609b618addae2eab5ec378ff` | 첫 생성형 보강 이후 추가한 예문 | 표시·이동·시설 유형 요청과 대상이 빠진 표현을 구분하는 예문 보강 [3]. 개별 작성 도구·명령 미확인 | 학습 | 생성형 T05 두 번째 보강 입력 |
| `train-t05-generative-v3.jsonl` | 184 | `fc4287c5602bd0931434bf3f5a56622c80018ace0236a275920ec35a6be8ac24` | `train-t05-generative.jsonl` + `t05-generative-followup.jsonl` | 두 파일을 순서대로 이어 붙인 바이트와 일치 [3]. 당시 생성 명령 미확인 | 학습 | 현행 서빙 기본 어댑터 `t05-llm-v3`의 학습 입력 |

**분할 원본** [map-assistant-training-examples.jsonl](archive/v1/map-assistant-training-examples.jsonl)은 한국어·영어 명령 예문에 의도와 대상 구절을 붙인 JSONL 128행이다. T03 분할의 입력이다. SHA-256은 `128d9f8a49d55f779af90a5cc8fb4560c2524e0f862185807cd2ca2d894c3a8e`이고, 분할 기록의 `source_sha256`과 일치한다. [T02 예문 작성 기록](../docs/archive.md#t02-한국어영어-명령-학습-예문)

**필드 구성** JSONL의 공통 라벨 형식은 `id`, `groupId`, `text`, `language`, `intent`, `target`이다. 이름 또는 이전 레이어 참조가 있으면 `target`에 `kind`, `text`, `start`, `end`를 기록하고, 대상 없음은 `kind`로 표시한다. 분할 기록은 `source_sha256`, `held_out_layer_examples`, `splits`로 구성된다. [라벨 형식](../docs/archive.md#파일-읽는-법)

1. **T03 분할과 학습 기본값.** `split`은 v1 보관 폴더의 원본을 읽고, 재생성한 파일은 기본적으로 `.ai-poc/v1-split/`에 저장한다. 원본의 그룹 배정 규칙으로 다시 고른 학습·검증 레코드의 순서가 현재 파일과 일치했다. 인코더·생성형 학습 CLI의 기본 입력은 `data/archive/v1/train.jsonl`이다. [T03 분할 기록](../docs/archive.md#t03-데이터-분할과-모델-평가-도구) · [분할 CLI](../tools/map_assistant_data.py#L228) · [인코더 학습 CLI](../tools/train_map_assistant.py#L226) · [생성형 학습 CLI](../tools/train_generative_map_assistant.py#L258)
2. **인코더 T05 보강.** 아카이브의 재현 명령은 `tools/analyze_map_assistant.py prepare`다. 기본 입력은 `train.jsonl`과 `t05-augmentation.jsonl`이고, 기본 출력은 `.ai-poc/train-t05.jsonl`이다. [T05 인코더 기록](../docs/archive.md#t05-모델-오류-분석과-명령-확인-기준) · [결합 코드](../tools/analyze_map_assistant.py#L18) · [CLI 기본값](../tools/analyze_map_assistant.py#L144)
3. **생성형 T05 보강.** 아카이브에 기존 인코더용 보강 66개를 재사용하고 보강 24개와 16개를 차례로 더했다고 기록돼 있다. 현재 파일의 바이트 연결 결과와 로컬 체크포인트의 `training-run.json`에 기록된 `train_sha256`으로 168행·184행의 학습 입력을 확인했다. 생성형 학습 CLI는 완성된 파일을 `--train`으로 받아 학습한다. [T05 생성형 기록](../docs/archive.md#t05-첫-모델의-오류를-보고-예문-보강하기) · [학습 CLI](../tools/train_generative_map_assistant.py#L256)

## 파생 그래프

```text
map-assistant-training-examples.jsonl (128)
  └─ T03 split (groupId 기준)
       ├─ train.jsonl (78)
       ├─ validation.jsonl (22)
       ├─ test.jsonl (28)
       └─ split-manifest.json (원본 해시·분할 집계)

train.jsonl (78) + t05-augmentation.jsonl (66)
  └─ train-t05.jsonl (144)
       + t05-generative-augmentation.jsonl (24)
       └─ train-t05-generative.jsonl (168)
            + t05-generative-followup.jsonl (16)
            └─ train-t05-generative-v3.jsonl (184)
```

세 결합 단계 모두 위 순서로 입력 파일의 원시 바이트를 이어 붙인 결과가 해당 출력 파일과 일치했다.

## 평가 데이터 중복 검사

학습 파일 4개와 보강 파일 3개를 검증셋·최종 평가셋에 각각 대조했다. **14개 조합에서 중복은 모두 0건**이다. 건수는 양쪽에 공통으로 있는 고유 값을 센다. 문장 원문은 `text`를 그대로 비교했다. 정규화 문장은 기존 `folded()`와 같이 유니코드 `casefold()`를 적용하고 모든 공백을 제거했다. 그룹은 `groupId`를 그대로 비교했다. [정규화 코드](../tools/map_assistant_data.py#L64)

| 학습·보강 파일 | 행 수 | validation 원문 | validation 정규화 | validation 그룹 | test 원문 | test 정규화 | test 그룹 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `train.jsonl` | 78 | 0 | 0 | 0 | 0 | 0 | 0 |
| `train-t05.jsonl` | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| `train-t05-generative.jsonl` | 168 | 0 | 0 | 0 | 0 | 0 | 0 |
| `train-t05-generative-v3.jsonl` | 184 | 0 | 0 | 0 | 0 | 0 | 0 |
| `t05-augmentation.jsonl` | 66 | 0 | 0 | 0 | 0 | 0 | 0 |
| `t05-generative-augmentation.jsonl` | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| `t05-generative-followup.jsonl` | 16 | 0 | 0 | 0 | 0 | 0 | 0 |

128행 원본은 분할 전 자료이므로 학습 파일 목록에서 제외했다. 최종 평가셋은 파일 메타데이터 확인과 이 중복 검사에만 사용했다.

## 평가셋 v2 중복 검사

사람 작성 `evaluation/legacy-intent/test-v2.jsonl`(84행)과 AI 작성·검수 `evaluation/legacy-intent/test-ai-v2.jsonl`(36행)을 각각 11개 파일과 비교했다. 원문·정규화 문장·`groupId`는 두 파일에 공통인 고유 값의 개수를 셌다. 정규화에는 E-02와 같은 `folded()`를 사용했다. 유니코드 `casefold()`를 적용하고 모든 공백을 제거한다. [정규화 코드](../tools/map_assistant_data.py#L64)

근접 중복은 양쪽의 한국어·영어 행에서 정규화 문장의 연속 3글자 집합을 만들고, Jaccard 유사도가 0.6 이상인 **행 쌍**을 셌다. 동일한 행 쌍이 여러 비교 파일에 있으면 각각의 파일 쌍에 포함했다. **원문·정규화·그룹 중복은 22개 파일 쌍에서 모두 0건**이었다. 근접 일치는 파일 쌍 기준 20건, 행 ID 기준 4쌍이었다.

| 평가 파일 | 비교 파일 | 원문 | 정규화 | `groupId` | 근접 |
| --- | --- | ---: | ---: | ---: | ---: |
| `test-v2.jsonl` | `data/archive/v1/train.jsonl` | 0 | 0 | 0 | 2 |
| `test-v2.jsonl` | `data/archive/v1/train-t05.jsonl` | 0 | 0 | 0 | 2 |
| `test-v2.jsonl` | `data/archive/v1/train-t05-generative.jsonl` | 0 | 0 | 0 | 2 |
| `test-v2.jsonl` | `data/archive/v1/train-t05-generative-v3.jsonl` | 0 | 0 | 0 | 2 |
| `test-v2.jsonl` | `data/archive/v1/t05-augmentation.jsonl` | 0 | 0 | 0 | 0 |
| `test-v2.jsonl` | `data/archive/v1/t05-generative-augmentation.jsonl` | 0 | 0 | 0 | 0 |
| `test-v2.jsonl` | `data/archive/v1/t05-generative-followup.jsonl` | 0 | 0 | 0 | 0 |
| `test-v2.jsonl` | `data/archive/v1/validation.jsonl` | 0 | 0 | 0 | 0 |
| `test-v2.jsonl` | `data/archive/v1/test.jsonl` | 0 | 0 | 0 | 0 |
| `test-v2.jsonl` | `map-assistant-training-examples.jsonl` | 0 | 0 | 0 | 2 |
| `test-v2.jsonl` | `evaluation/legacy-intent/validation-v2.jsonl` | 0 | 0 | 0 | 0 |
| `test-ai-v2.jsonl` | `data/archive/v1/train.jsonl` | 0 | 0 | 0 | 2 |
| `test-ai-v2.jsonl` | `data/archive/v1/train-t05.jsonl` | 0 | 0 | 0 | 2 |
| `test-ai-v2.jsonl` | `data/archive/v1/train-t05-generative.jsonl` | 0 | 0 | 0 | 2 |
| `test-ai-v2.jsonl` | `data/archive/v1/train-t05-generative-v3.jsonl` | 0 | 0 | 0 | 2 |
| `test-ai-v2.jsonl` | `data/archive/v1/t05-augmentation.jsonl` | 0 | 0 | 0 | 0 |
| `test-ai-v2.jsonl` | `data/archive/v1/t05-generative-augmentation.jsonl` | 0 | 0 | 0 | 0 |
| `test-ai-v2.jsonl` | `data/archive/v1/t05-generative-followup.jsonl` | 0 | 0 | 0 | 0 |
| `test-ai-v2.jsonl` | `data/archive/v1/validation.jsonl` | 0 | 0 | 0 | 0 |
| `test-ai-v2.jsonl` | `data/archive/v1/test.jsonl` | 0 | 0 | 0 | 0 |
| `test-ai-v2.jsonl` | `map-assistant-training-examples.jsonl` | 0 | 0 | 0 | 2 |
| `test-ai-v2.jsonl` | `evaluation/legacy-intent/validation-v2.jsonl` | 0 | 0 | 0 | 0 |

### 근접 중복 행

아래 각 행 쌍은 `data/archive/v1/train.jsonl`, `data/archive/v1/train-t05.jsonl`, `data/archive/v1/train-t05-generative.jsonl`, `data/archive/v1/train-t05-generative-v3.jsonl`, `map-assistant-training-examples.jsonl`에서 동일하게 확인됐다.

| 평가 파일 | 평가 행 ID | 비교 행 ID | 유사도 |
| --- | --- | --- | ---: |
| `test-v2.jsonl` | `v2t-005` | `t02-016` | 0.6111 |
| `test-v2.jsonl` | `v2t-044` | `t02-016` | 0.6087 |
| `test-ai-v2.jsonl` | `v2t-107` | `t02-066` | 0.6818 |
| `test-ai-v2.jsonl` | `v2t-107` | `t02-072` | 0.6364 |
