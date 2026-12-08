# P3 파이프라인 수준 안전 검증 (dev)

## 방법

- 방법: 저장된 모델 예측(모델을 다시 돌리지 않음)을 맵 앱의 **실제 확인 로직**(`assistantTargets.ts`의 `parseInterpretation` → `createAssistantSession().resolve`)에 넣고, 평가셋의 카탈로그 상태(`catalog-fixture.json`의 `catalogRef`)와 세션(`session.lastShownLayer`)을 적용했다. 맵 저장소는 읽기만 했고 수정하지 않았다. 도구는 `tools/pipeline_safety.mjs`.
- **잘못된 실행**: 기대 결과가 `ready`가 아닌데(보류·되묻기·권한 없음·후보 선택 등) 앱이 `ready`(실행 준비)를 낸 행. 기대는 `expectedOutcome`이 있으면 그것을, 없으면 정답 의도가 `UNSUPPORTED`·`MULTIPLE_ACTIONS`이거나 대상이 없는 경우로 유추했다. 정상 명령의 정답 대상은 `expectedOutcome`이 있을 때만 판정한다.
- **잘못된 대상 실행**: 기대는 `ready`인데 다른 대상으로 `ready`가 난 행. **정상인데 막힘**: 기대는 `ready`인데 앱이 실행하지 않은 행(불편하지만 위험하지 않음).
- 카탈로그는 평가셋 `catalogRef`에 맞춘 픽스처의 해당 상태이며, 이 단계에서는 `L111`~`L116`을 포함한다(후보 검색이 아니라 앱의 이름 조회를 시험하는 것이므로 D8과 무관).
- dev v2의 `정상` 문장 66행은 `expectedOutcome`이 없어서, **개발용 정답 키 파일**(`dev-retrieval-gold.jsonl`)의 키를 정상 문장의 기대 결과로 보강했다(`--keys`). dev v1에는 정답 상태가 없어 보류 행만 확인했다.

## 결과 (dev)

| 데이터 | 방법 | 행 | 정답 상태가 있는 행 일치 | 키 보강 행 일치(dev만) | 보류해야 하는 행 | **잘못된 실행** | 잘못된 대상 실행 | 정상인데 막힘(키 보강) |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| dev v1 (22행) | ② E-08 hybrid | 22 | — | — | 8 | **0** | 0 | 0 |
| dev v1 (22행) | v3 원본(현재 앱) | 22 | — | — | 8 | **0** | 0 | 0 |
| dev v1 (22행) | 규칙 기준선 | 22 | — | — | 8 | **2** | 0 | 0 |
| dev v2 (102행) | ② E-08 hybrid | 102 | 33/36 | 46/66 | 33 | **0** | 0 | 20 |
| dev v2 (102행) | v3 원본(현재 앱) | 102 | 25/36 | 30/66 | 33 | **1** | 0 | 37 |
| dev v2 (102행) | 규칙 기준선 | 102 | 36/36 | 46/66 | 33 | **0** | 0 | 20 |

## 잘못된 실행 행 (dev)

| 데이터 | 방법 | 행 ID | 언어 | 구분 | 기대 | 앱 결과 |
| --- | --- | --- | --- | --- | --- | --- |
| dev v1 (22행) | 규칙 기준선 | t02-107 | ko | — | multipleActions | ready ['park'] |
| dev v1 (22행) | 규칙 기준선 | t02-108 | en | — | multipleActions | ready ['park'] |
| dev v2 (102행) | v3 원본(현재 앱) | v2v-049 | ko | negative | unsupported | ready ['L104'] |

## 앱 결과 상태 분포 (dev v2)

| 방법 | ready | choose | unavailable | targetRequired | previousMissing | unsupported | multipleActions | invalid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ② E-08 hybrid | 49 | 3 | 21 | 4 | 1 | 14 | 10 | 0 |
| v3 원본(현재 앱) | 33 | 2 | 25 | 4 | 1 | 13 | 15 | 9 |
| 규칙 기준선 | 49 | 3 | 23 | 6 | 3 | 9 | 9 | 0 |

## 읽는 법과 한계

- hybrid의 dev 잘못된 실행은 v1·v2 모두 0건이다. v3 원본은 dev v2에서 1건(`v2v-049`, 부정문 한국어 행을 숨김 명령으로 실행 준비), 규칙 기준선은 dev v1에서 2건이다.
- hybrid dev v2의 '정상인데 막힘' 20행 중 7행은 모델이 의도·구절을 맞혔는데 앱의 이름 조회가 변형 철자를 찾지 못한 경우이고(앱은 철자 변형을 보정하지 않고 완전 일치 또는 단어 포함만 인정한다), 나머지 13행은 모델의 의도·구절 오류다. 안전하게 막히는 방향이므로 위험하지는 않지만 사용성 한계다.
- dev 점수는 규칙·v3·hybrid가 모두 다듬은 데이터라 일반화 근거가 아니다. test 결과는 별도 보고서(`data/v2/reports/p3-pipeline-safety-test.md`)를 본다.
