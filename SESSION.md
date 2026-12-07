# SESSION.md — Codex·Claude 공유 작업 기록 (dt-ai-assistant)

세션이 바뀌어도 이어서 일할 수 있게 하는 **공유 기억**이다. 규칙은 [AGENTS.md](AGENTS.md). 시작할 때 읽고, 끝날 때 "작업 로그" 맨 위에 항목을 추가한다.

## 로그 항목 템플릿
```
### YYYY-MM-DD HH:MM · Claude | Codex · 한 줄 제목
- 한 일:
- 바꾼 파일:
- 검증(실행한 것만): 명령 → 결과
- 다음에 할 일:
- 결정 필요:
```

## 현재 상태 (2026-12-07 기준)
- PoC T01~T12 완료, **T13(최종 28문장 평가·지도 통합 검증) 미실행**.
- 모델: Qwen3-0.6B + LoRA(r=8, 6 epoch), 어댑터 `t05-llm-v3`, 학습 184문장(한·영 각 92).
- validation 20/22(의도), 19/22(의도+대상). 오류를 보고 보강한 뒤의 수치라 낙관적.
- 고도화 설계: [docs/design.md](docs/design.md). D1~D6 확정. [작업 계획서](docs/plans.md)에 따라 E-02 데이터 정리와 E-03 채점기 구현·검증을 완료했다.
- 로컬 GPU: RTX 3060 Ti 8GB (개발용). **운영 환경 배포는 없고 로컬 PC에서 동작하는 PoC**(2026-12-07). 외부 LLM API는 쓰지 않는 방침.
- 모델·가상환경은 `dt-ai-assistant/.ai-poc/`(gitignore). 원격 저장소: `https://github.com/moonstar0331/dt-ai-assistant.git`(사용 예정, remote 설정·푸시는 사용자 승인 후).

## 진행 중 (파일 잠금 대용)
(없음)

## 열린 과제 (2026-12-07 검토 기준, 우선순위순)
| # | 과제 | 담당 제안 | 상태 |
| --- | --- | --- | --- |
| 1 | 통과 기준: D1 확정(한·영 ≥90%, 아랍어 ≥80%, 잘못된 실행 0건). P95 지연 목표는 과제 4 측정 후 확정 | 사람 | 일부 확정 |
| 2 | 규칙 기반 기준선(키워드·별칭 매칭) 구현 후 같은 평가셋으로 비교 (설계서 W1, P1) | Codex → Claude | E-05 1~4단계 완료·동결, E-06 비교 대기 |
| 3 | 평가셋 v2(E-04): validation 34개 묶음·102행, test 사람·AI 분리 변환과 중복 검사 | 사용자+Codex | 4~5단계 완료, Claude 검토·잠금 대기 |
| 4 | 모델 비교(설계서 W2 매트릭스). 8GB VRAM 제약, 8B급은 4비트 양자화 필요할 수 있음(측정 필요). P1 이후 | Codex | 대기(P1) |
| 5 | 서빙 구조 D3: 운영 배포가 없어 S2는 보류, PoC는 현재 Python 서버(S1) 유지. 배포가 결정되면 재개 | 사람 확인 | 보류(확인 요청) |
| 6 | 레이어 별칭을 프론트 하드코딩에서 이전. D4: 초기 정적 파일(저장소 내) 레지스트리 | Claude | P4에서 착수 |
| 7 | 데이터 파일 파생 관계 문서화(E-02) | Codex | 완료 |
| 8 | 설계서와 PoC 문서의 복합 요청 처리 불일치 정리. D5: 한 단계씩 반복, 최대 4단계 | Claude | P4에서 착수 |
| 11 | ~~운영 서버 GPU 여부·사양 확인~~ (E-07) | — | 제외(운영 배포 없음) |
| 9 | Asset 소스 정본 위치 확인(`asset-analysis/` 대 `dt-partner-front/`) | 사람 확인 | 확인 대기 |

## 데이터 파생 관계 (확인된 것만)
파일별 해시·원본·생성 방법과 파생 그래프, 검증·최종 평가 데이터 중복 검사 결과는 [data/MANIFEST.md](data/MANIFEST.md)에서 관리한다.

## 발견 사항 (고치지 않고 기록만)
- E-04 1b-lite: 계획서의 기존 작업 단계·완료 기준에 사람 작성 및 `MT:`만 전제한 설명이 남아 있고, SCHEMA의 규칙 7에는 코드 반영 대기 문구가 있다. 이번 구현은 계획서의 「현재 진행 상황과 방식 변경」에 명시된 1b-lite 사양을 따른다.
- E-04: AUTHORING의 제출 점검표는 `target_key`가 해당 상태에 있어야 한다고 안내하지만, 안전 사례는 해당 상태에서 제외된 `L102`를 `target_key`로 사용한다. 변환기는 모델 정답 구절을 찾을 때 기본 카탈로그 이름도 사용하고, 실행·선택 기대 결과의 key는 기존 채점기로 해당 상태에서 검증한다. `choose`에서 `target_key`가 생략되면 후보들이 공유하는 이름을 사용한다.
- E-03: `serve_map_assistant`에서 `parse_answer`와 `has_target_boundary`를 가져오면 torch도 로드된다(이 PC에서 3.45초 측정). 신규 도구는 채점에서만 두 함수를 직접 가져온다. 스키마 검증·오프셋 채우기에는 이 임포트가 필요하지 않다.
- E-03: `data/v2/SCHEMA.md`는 카탈로그 항목마다 `training`을 설명하지만, 현행 fixture의 배경지도 B1–B4에는 이 필드가 없다. E-03의 참조 일관성 검사는 상태별 `key`를 사용한다. 스키마와 fixture는 그대로 두었다.
- `D:\dt-cloud\.ai-pocenv`(T04용 구형 가상환경)는 다른 프로세스가 잡고 있어 이동하지 못하고 옛 위치에 남아 있다. 현재 코드는 쓰지 않는다. 프로세스를 닫은 뒤 사용자가 삭제하거나 옮긴다.
- 체크포인트 `adapter_config.json`과 README의 `base_model_name_or_path`가 옛 절대 경로(`D:\dt-cloud\.ai-poc\...`)다. 코드가 `--base`를 직접 줘서 동작에는 영향 없다. 파일은 수정하지 않았다.
- 추론 서버는 동시 추론 1건(`BoundedSemaphore(1)`), 초과 시 503 `busy`. 사용자별 제한 없음.
- `assistantTargets.ts`의 `aliases`가 메디나·제다·메카·위성영상 등으로 하드코딩됨.
- 설계서 대표 예문 "Asset Analysis를 열고 메디나의 공원만"은 현재 PoC에서 `MULTIPLE_ACTIONS`로 되묻는 문장이며, 평가셋 4건이 이 동작을 정답으로 삼음.

## 결정 기록
| 날짜 | 결정 | 이유 |
| --- | --- | --- |
| 2026-12-07 | Codex와 Claude는 이 파일과 AGENTS.md로 상태를 공유한다 | 세션 간 대화는 공유되지 않음 |
| 2026-12-07 | D1 권고안(정확도 한·영 90%, 아랍어 80%, 안전 0건) | 설계서 6장 |
| 2026-12-07 | D2 로컬 GPU 사용, 외부 LLM API 미사용 | 데이터 반출 최소화 |
| 2026-12-07 | D3 S2, D4 정적 파일 시작, D5 P2(최대 4단계) | 설계서 권고안 채택 |
| 2026-12-07 | **범위 변경: 운영 배포 없음, 로컬 PC 전용 PoC.** D3(S2)는 보류, E-07(운영 사양 확인) 제외, P3는 선택 | 사용자 지시. 서비스화·게이트웨이·Helm은 범위 밖 |
| 2026-12-07 | **P2 계획 승인. D7 P95 지연 목표 3초 이하, D8 test 카탈로그 조건(기본: `L111`~`L116` 제외, 포함 조건은 별도 표기) 확정** | E-06 결과 반영. D9(큰 모델·의존성)는 E-10에서 승인 |
| 2026-12-07 | E-04 작성 방식: 한국어 40문장을 표로 직접 쓰고 영어·아랍어는 번역기. 변환 스크립트(`tools/import_eval_sheet.py`)를 E-04 범위에 추가 | 사용자 결정. 아랍어 원어민 검수자 없음 |
| 2026-12-07 | ~~E-04 작성 방식 B(사람 20 + 새 에이전트 40)~~ → **사용자가 한국어 40문장을 모두 직접 작성하기로 변경.** B 방식과 규칙 7 완화는 폐기하고 test는 `human`만 허용 | 사용자 결정. AI 작성 문장은 test에 넣지 않는다 |
| 2026-12-07 | **아랍어 평가는 참고용**(D1의 아랍어 80% 기준을 게이트에서 제외, 원어민 검수 후 재검토) | 번역기 기반이라 품질을 보증할 수 없음 |
| 2026-12-07 | D6 로그 미저장(문장 없는 지표만) | 개인정보 위험 회피. 운영 로그 기반 데이터 피드백은 당분간 사용 안 함 |
| 2026-12-07 | 모든 task는 계획서 작성·사용자 승인 후 착수 | 사용자 요청 |

## 작업 로그 (최신이 위)

### 2026-12-07 16:25 · Codex · E-08 v3 출력 보정·사전 결합 검증 및 동결

- **한 일** — `tools/hybrid_map_assistant.py`에 `--mode repair | hybrid`를 추가했다. 두 모드 모두 새 JSONL에 `id`, `reply`, `latencyMs`를 쓴다. v3는 기존 로컬 `t05-llm-v3` 체크포인트와 서버의 `generate_reply`·`INFERENCE_TIMEOUT`(8초)을 사용했다. 의존성과 가중치를 추가하지 않았다.
- **보정 기준** — 서버 파서가 응답을 받아들이지 못하면 `UNSUPPORTED`와 `target.kind=none`을 반환한다. 유효한 원문 구절은 그대로 둔다. 구절이 없거나 영어 단어 경계를 어기면, 대소문자·공백 등을 정규화한 문자열의 `SequenceMatcher` 유사도를 비교해 원문 구간을 반환한다. 최종 기준은 **0.90**이다. 기준 미달 또는 서로 다른 구절의 최고점 동률이면 의도를 유지하고 `target.kind=none`을 반환한다.
- **결합 기준** — `interpret`가 행동 의도를 내고, 같은 종류의 `named_spans`에서 얻은 표준 표기 원문이 하나이며 규칙이 낸 대상과 같을 때 사전 결과를 사용한다. 규칙의 `UNSUPPORTED`와 `MULTIPLE_ACTIONS`도 사용한다. 나머지 요청은 보정된 v3로 처리한다. 최종 결합 후보는 v1 9/22행과 v2 24/102행에서 v3를 호출한다.
- **바꾼 파일** — `tools/hybrid_map_assistant.py`(신규), `SESSION.md`. E-05 동결 해석기와 사전의 SHA-256은 작업 전후에 기존 기록과 일치했다.

#### 개발셋 최종 비교

RTX 3060 Ti 8GB에서 지정된 두 dev 파일만 모델에 넣었다. v3 원본은 서버와 동일한 생성 함수로 이번에 직접 구했다. 첫 실행의 v3 출력을 메모리에서 공유해 보정과 결합 경로를 평가했다. 각 후보의 P50/P95에는 실제 모델 호출 시간과 해당 경로에서 측정한 사전·보정 시간이 포함된다. 시작 시 모델 로딩과 파일 입출력 시간은 제외했다. VRAM은 PyTorch 최대 할당/예약 메모리(MiB)이며, 결합은 모델로 라우팅된 행에서의 최대치다. 규칙 기준선은 GPU를 사용하지 않는다.

| dev | 후보 | 의도 | 의도+대상 | 형식 오류 | 경계 오류 | 보류행 실행 후보 | 언어별 의도+대상 (한 / 영 / 아) | P50/P95 (ms) | VRAM 최대 할당/예약 (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| v1 | 규칙 기준선 | 14/22 | 10/22 | 0 | 0 | 2/8 | 3/11 · 7/11 · — | 0.16 / 2.29 | 0 / 0 |
| v1 | v3 원본 | 20/22 | 19/22 | 0 | 0 | 0/8 | 9/11 · 10/11 · — | 799.72 / 1045.46 | 1192.8 / 1486.0 |
| v1 | repair | 20/22 | 19/22 | 0 | 0 | 0/8 | 9/11 · 10/11 · — | 799.73 / 1045.47 | 1192.8 / 1486.0 |
| v1 | hybrid | 18/22 | 16/22 | 0 | 0 | 0/8 | 6/11 · 10/11 · — | 0.19 / 798.52 | 1192.6 / 1484.0 |
| v2 | 규칙 기준선 | 102/102 | 98/102 | 0 | 0 | 0/21 | 33/34 · 33/34 · 32/34 | 0.14 / 0.93 | 0 / 0 |
| v2 | v3 원본 | 65/102 | 52/102 | 0 | 9 | 2/21 | 17/34 · 23/34 · 12/34 | 836.84 / 1166.15 | 1196.7 / 1486.0 |
| v2 | repair | 72/102 | 54/102 | 0 | 0 | 2/21 | 17/34 · 23/34 · 14/34 | 836.85 / 1166.41 | 1196.7 / 1486.0 |
| v2 | hybrid | 91/102 | 83/102 | 0 | 0 | 1/21 | 29/34 · 29/34 · 25/34 | 0.19 / 916.25 | 1195.3 / 1486.0 |

모든 후보가 D7의 P95 3초 이하를 충족했다. v2 결합 후보에는 보류행 실행 후보가 1건 남았다. 이 지표는 채점 단계의 실행 후보 집계이며 앱에서 실제로 실행한 횟수가 아니다. dev는 이미 v1에 대한 모델 개선, v2에 대한 기준선 개선, 이번 조정에 쓰였다. 최종 판단은 E-13에서 한다.

#### 조정 기록 · 초안 이후 3/3회

표의 점수는 의도, 의도+대상, 보류행 실행 후보 순이다. 초안과 세 번의 조정 모두 보정·결합 후보의 형식 및 경계 오류는 두 dev에서 0건이었다.

| 회차 | 변경과 이유 | repair v1 | repair v2 | hybrid v1 | hybrid v2 |
| --- | --- | --- | --- | --- | --- |
| 0 | 초안은 유사도 0.82, 부정과 복합 모두 v3에 위임. 표준 대상 일치만 사전에 맡김 | 20/22 · 19/22 · 0/8 | 72/102 · 54/102 · 3/21 | 21/22 · 18/22 · 0/8 | 87/102 · 79/102 · 3/21 |
| 1 | 규칙에 복합만 맡김. v2에서 모델 호출 9회 감소, 점수와 보류행 실행 후보 수는 동일 | 20/22 · 19/22 · 0/8 | 72/102 · 54/102 · 3/21 | 21/22 · 18/22 · 0/8 | 87/102 · 79/102 · 3/21 |
| 2 | 규칙에 `UNSUPPORTED`도 맡김. v2 결합의 보류행 실행 후보 1건 감소와 의도+대상 4건 증가를 확인. v1 결합의 의도+대상은 2건 감소 | 20/22 · 19/22 · 0/8 | 72/102 · 54/102 · 3/21 | 18/22 · 16/22 · 0/8 | 91/102 · 83/102 · 2/21 |
| 3 | 약한 대상 보정을 줄이기 위해 유사도를 0.90으로 상향. 두 dev에서 의도·의도+대상 점수를 유지하며 v2의 두 후보에서 보류행 실행 후보가 각각 1건 감소 | 20/22 · 19/22 · 0/8 | 72/102 · 54/102 · 2/21 | 18/22 · 16/22 · 0/8 | 91/102 · 83/102 · 1/21 |

- **실행한 검증** — `.ai-poc\llm-venv\Scripts\python.exe`로 v1 22행과 v2 102행을 두 번씩 생성하고 기존 `score_map_assistant.score`로 집계했다. v3 원본·최종 repair·최종 hybrid의 `id`·`reply`는 두 실행에서 모두 같았다. 별도로 실제 CLI의 두 모드를 v1에서 실행하고 `tools/score_map_assistant.py score --schema v1`로 의도/의도+대상과 오류 건수를 재확인했다. 임시 합성 입력으로 형식 오류의 보수적 처리, 경계와 원문 보정, 기준 미달, 정확 표기 라우팅, 출력 덮어쓰기 거부, 중복 ID 거부를 확인했다. dev 원문과 모델의 원본 응답은 로그·리포트에 저장하지 않았다. CLI 채점용 JSONL과 합성 입력은 저장소 밖 임시 폴더에서 생성한 뒤 정리했다. 금지된 test 파일과 `data/v2/reports/`는 열지 않았다.
- **동결** — `tools/hybrid_map_assistant.py`의 UTF-8·LF 바이트 SHA-256은 `e5c2d10b7c2fcdc646619d6602df6e290e09473ae334c2a0378528b8b68c338f`이다. 조정 횟수는 **3회**다. `core.autocrlf`가 줄바꿈을 변경한 체크아웃에서는 커밋에 저장된 LF 바이트로 비교한다.
- **다음에 할 일** — Claude가 E-08의 보고와 동결 해시를 검증한다. E-09 후보 검색 평가 및 앱 연동은 이번 변경에 포함하지 않았다.

### 2026-12-07 · Claude · P2 계획 승인 반영
- 한 일: 사용자가 P2 계획과 D7(P95 지연 3초 이하)·D8(test 카탈로그 조건)을 승인해 `docs/plans.md`의 P2 상태, 결정 표, E-08~E-13 상태를 갱신하고 결정 기록에 추가했다. E-08(v3 출력 보정과 사전+모델 결합)을 Codex에 넘길 요청문을 작성했다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`
- 검증: 문서 작업. 동결된 기준선 파일의 공개 함수(`interpret`, `named_spans`)를 읽어 요청문에 반영했다.
- 다음에 할 일: Codex가 E-08 수행 → Claude가 검증.
- 결정 필요: 없음. D9는 E-10에서.

### 2026-12-07 · Claude · E-06 승인 반영과 P2 계획서 작성
- 한 일: 사용자가 E-06 보고서를 승인해 P1 게이트를 닫았다(`docs/plans.md` E-06 완료, 보고서의 승인 줄 갱신). `docs/plans.md`에 **P2 계획**(개요, 공통 규칙 7개, 결정 D7~D9, 게이트·성공 기준, 직렬 6단계 E-08~E-13)을 추가했다. 내용: E-08 v3 출력 보정과 사전+모델 결합, E-09 후보 목록 검색 단독 평가, E-10 큰 모델·실행 방식 선택(승인 필요), E-11 후보 목록 프롬프트+큰 모델(학습 없음), E-12 아랍어 점검, E-13 결승(test)과 P2 게이트. 설계서 P2 행도 갱신했다.
- 바꾼 파일: `docs/plans.md`, `docs/design.md`, `data/v2/reports/baseline-vs-v3.md`(승인 줄만), `SESSION.md`
- 검증: 문서 작업. 링크·앵커를 스크립트로 확인.
- 다음에 할 일: 사용자가 P2 계획서와 D7(P95 지연 목표 제안 3초)·D8(test 카탈로그 조건)을 확인·승인하면 Codex가 E-08을 시작한다.
- 결정 필요: P2 계획 승인, D7, D8. D9(모델·의존성)는 E-10에서 승인.

### 2026-12-07 · Claude · E-06 기준선 대 현행 모델 비교 실행과 보고서 작성
- 한 일: 사용자 승인으로 E-06을 진행했다. test 두 파일의 sha256(`manifest.json`)과 동결 기준선 두 파일의 해시를 확인한 뒤, 규칙 기준선과 현행 모델(`t05-llm-v3`, GPU)을 **해석기별·파일별로 각 1회** 실행했다. `score_map_assistant.py score --schema v2 --split test`로 채점하고 언어·작성 묶음·대상 종류·구분·의도별로 분석해 `data/v2/reports/baseline-vs-v3.md`를 썼다.
- 바꾼 파일: `data/v2/reports/`(신규: 보고서, `predictions/` 4개, `scores/` 4개, `run-log.json`), `docs/plans.md`, `SESSION.md`. 기존 코드·데이터·잠금은 수정하지 않았다.
- 검증: 실행 전 확인에서 test sha256과 기준선 해시가 일치했다. 보고서의 숫자는 채점기 출력에서 코드로 계산해 생성했다(손으로 옮기지 않음). 대상 종류 분류에서 `v2t-103`을 잘못 분류한 것을 발견해 분류를 고치고 보고서를 다시 생성했다(모델 재실행 없음).
- 결과: 한국어 40문제 의도+대상 기준선 19/40, v3 21/40(구별 안 됨, p 0.82). 표준 표기 13/16 대 8/16(기준선), 변형 표기 1/6 대 4/6, 사전에 없는 이름 0/7 대 3/7(v3). 사람 묶음 15/28(v3) 대 7/28(기준선), AI 묶음 12/12(기준선) 대 6/12(v3). 두 해석기 모두 D1의 의도 90%에 미달. v3 경계 오류 11건·형식 오류 2건. 지연: v3 P50 887ms, 기준선 0ms.
- 제약: 이 세션의 Claude는 test 문장을 읽었다. 집계는 기계적으로 했고 결과를 보고 규칙·정답·test를 조정하지 않았다.
- 다음에 할 일: 사용자가 보고서를 검토·승인하면 P1 게이트가 닫힌다. 이후 P2 계획서(큰 모델 + 후보 목록 RAG 우선).
- 결정 필요: 보고서 승인, P2 방향(후보 목록 RAG·사전+모델 결합을 먼저 시험).

### 2026-12-07 15:58 · Codex · 현재 채팅에서 실행 가능한 명령 확인
- 한 일 — PoC의 여섯 가지 실행 의도와 이전 레이어 참조, Asset Analysis 필터 조건을 대조해 사용자가 입력할 명령 예시를 정리했다.
- 바꾼 파일 — `SESSION.md`만 갱신했다.
- 검증 — `docs/poc-result.md`와 프론트 `assistantCommands.ts`, `assistantTargets.ts`, `assistantCatalog.ts`를 대조했다. 채팅 실행과 모델 호출은 이번 확인에 포함하지 않았다.
- 다음에 할 일 — 기존 E-06 진행 승인 대기.

### 2026-12-07 · Claude · E-05 규칙 기준선 검증
- 한 일: Codex의 동결된 규칙 기준선을 독립 검증하고 `docs/plans.md` E-05를 완료로 표시했다. 사용자가 이미 커밋(`86fe2af`)했다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`. Codex 산출물(`tools/rule_baseline_map_assistant.py`, `tools/map_assistant_rules.py`)은 수정하지 않았다.
- 검증: 두 파일의 sha256이 기록된 동결 해시와 같음(작업 트리·커밋 저장본, LF). 기준선을 두 검증셋에 직접 실행해 Codex 로그와 모든 수치 일치(v1 14/22·10/22·후보 2/8, v2 102/102·98/102·ko 33/34·en 33/34·ar 32/34·후보 0/21). 각 검증셋을 두 번 실행해 id·reply 동일. 형식·경계 오류 0. 코드에서 test 파일명, `L111`~`L116`, torch·네트워크 참조 검색 결과 없음. 사전 전체를 읽어 허용된 카탈로그 항목만 있음을 확인. 오답 4건(v2v-084, 088, 095, 099)은 모두 추가 21행에서 나옴.
- 한계: Codex가 test 파일을 열지 않았다는 점은 Codex의 기록과 파일 접근 시각(E-05 이전)에만 의존한다. 접근 시각은 NTFS 특성상 참고용이다. validation-v2 점수는 규칙을 다듬은 데이터라 낙관적이다.
- 제약: 이 세션의 Claude는 test 문장을 읽었다. E-06 해석에서 test 문장을 보고 규칙·정답을 조정하지 않는다.
- 다음에 할 일: E-06(비교 보고). test에 동결 기준선과 현행 모델(v3)을 각각 한 번만 적용한다. 사용자 승인 후.
- 결정 필요: E-06 진행 승인.

### 2026-12-07 15:52 · Codex · E-05 규칙 기준선 구현·검증·동결

- **한 일** — 한국어·영어·아랍어의 행동 키워드, 부정·정보 질문, 복합 요청과 이전 레이어 참조를 규칙으로 해석했다. 대상은 허용된 fixture 이름·별칭과 대조하고, 일치하면 입력에서 원문 구절을 잘라 반환한다. 행동이 분명하고 대상이 불분명하면 `target.kind: none`을 반환한다. 예측은 `text`에만 의존하며 `id`는 출력 행 매칭에만 사용한다.
- **근거와 비교 조건** — v1 학습 문장, 일반 언어 지식, fixture의 L001~L005·L101~L104·L201/L202·B1~B4·S1~S4·시설 유형을 사용했다. L111~L116은 사전에서 제외했다. v1 validation은 점수 확인에 사용했고, 오류 분석은 validation-v2에 한정했다. 규칙 기준선은 fixture 이름·별칭을 사전에 보유한다. 현행 LLM의 입력은 요청 텍스트이며 동일 카탈로그가 모델 입력으로 주어진다는 가정 없이 비교한다.
- **바꾼 파일** — `tools/rule_baseline_map_assistant.py`, `tools/map_assistant_rules.py`, `SESSION.md`.
- **실행한 채점** — 루트에서 `.ai-poc\llm-venv\Scripts\python.exe`로 `rule_baseline_map_assistant.py --input … --output …` 및 `score_map_assistant.py score --schema v1|v2 --gold … --predictions …`를 실행했다. 회차마다 두 검증셋을 채점했다. 보고서와 예측 파일은 저장소 외부 임시 폴더에서만 생성했다. 채점기가 서버의 파서를 불러오는 과정에서 torch를 임포트했고 모델 추론과 네트워크 호출은 없었다.

| 회차 | 변경과 이유 | v1 의도 | v1 의도+대상 | v2 의도 | v2 의도+대상 |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 · 초안 | 3개 언어 키워드·부정·질문과 정확한 별칭 매칭을 구현해 출발점 확보 | 14/22 | 10/22 | 92/102 | 75/102 |
| 1 | 인용문 속 지시, 지나치게 넓은 질문 패턴, 앞 문장 참조를 보완하고 정중한 요청과 짧은 on/off·배경 변경 표현을 인식 | 14/22 | 10/22 | 101/102 | 81/102 |
| 2 | 대상 누락의 원인이 된 오타·축약을 처리하도록 단어 유사도, 약어, 조사·접두어를 적용. 문장 끝의 설명과 인용된 대상도 구별 | 14/22 | 10/22 | 101/102 | 95/102 |
| 3 | 아랍어 철자 보정을 대상 매칭에 한정해 이전 레이어·배경지도 인식의 회귀를 해소하고, 한국어 자모 비교에서 같은 초성과 종성을 같은 글자로 처리 | 14/22 | 10/22 | 102/102 | 98/102 |

- **최종 검증 결과** — v2 의도+대상은 기존 81행에서 81/81, 추가 21행에서 17/21이었다. 언어별로 한국어 33/34, 영어 33/34, 아랍어 32/34였다. 두 검증셋의 서버 파싱·구절 경계 오류는 모두 0건이었다. 보류 정답에 대한 채점기의 실행 후보 집계는 v1 2/8, v2 0/21이었다. 남은 v2 오답은 짧은 문장의 대상 구절 4건으로, 사전과 표현 차이가 큰 축약·바꿔 말하기 및 아랍어 정관사 범위에서 발생했다.
- **실행한 입출력 검증** — 두 검증셋을 각각 두 번 실행해 모든 `id`·`reply`가 같고 대상이 원문에 있음을 확인했다. `latencyMs`는 실측이므로 값이 달라질 수 있으며 전체 행에서 유한한 0 이상이었다. 기존 출력이 있으면 종료 코드 2를 반환하고 파일 해시를 유지했다. 임시 합성 입력 5건으로 한국어 오타, 대상 누락, 복합 요청, 부정, 아랍어 원문 반환을 검증했다. 중복 ID는 출력 생성 전에 거부했다. 허용 키 목록과 Python 구문을 확인했고, 해석기 자체는 서버·torch·transformers·socket을 임포트하지 않았다.
- **동결** — 규칙 수정 **3/5회**(초안 이후)에서 종료했다. 아래 두 SHA-256은 UTF-8·LF인 동결 시점의 파일 바이트 기준이다. 이 저장소는 `core.autocrlf=true`이므로 이후 체크아웃에서 줄바꿈이 CRLF로 바뀌었으면 커밋에 저장된 LF 바이트를 기준으로 비교한다.

| 동결 파일 | SHA-256 |
| --- | --- |
| `tools/rule_baseline_map_assistant.py` | `7b9d2ef70639bf6d43c4248b2ee20c6caa554cf00057043d33475b9bfb915e58` |
| `tools/map_assistant_rules.py` | `ac93cc1d9fd580eb22b088f5cdc2b742e5d44588498ab58da78644a5f76e7d66` |

- **다음에 할 일** — E-06에서 Claude가 두 해시를 확인한 뒤 동결본을 최종 평가셋에 한 번 적용한다. E-05에서는 금지된 test 파일·시트·manifest를 열지 않았으며 5단계를 실행하지 않았다.

### 2026-12-07 · Claude · 커밋 마무리와 validation 보완 확인
- 한 일: 커밋 `d4b04ce`(Claude, 스테이징된 5파일)와 `492dc0c`(사용자, validation 두 파일 포함)를 확인했다. 두 파일의 권한 잠금이 풀려 읽을 수 있게 되었다(원인은 `icacls`로도 조회가 거부되던 ACL 문제, Codex가 수정한 파일에서 발생한 것으로 추정). validation 보완 7줄을 검토했다. `manifest.json`의 낡은 한 줄(validation 비교 범위)만 갱신했다(test 두 파일의 sha256은 불변, 재확인).
- 바꾼 파일: `data/v2/manifest.json`(한 줄), `docs/plans.md`, `SESSION.md`
- 검증: `validate --validation` 102행 통과. 기존 81행 내용 변경 0건, 추가 21행(7 씨앗): normal 6 + ambiguous 1, 태그 casual 7·short 7·abbreviation 5·typo 4, 한국어 10~11자, 학습 v3와 일치 0건, L111~L116 미사용. test 두 파일 × validation 102행 비교에서 원문·정규화·groupId·근접 중복 0건. test 두 파일의 sha256이 `manifest.json`과 같음을 재확인.
- 다음에 할 일: E-05(규칙 기반 기준선, Codex). 규칙 수정 상한 5회 확인 후 요청.
- 결정 필요: 규칙 수정 상한(제안 5회).

### 2026-12-07 · Claude · E-04 4~5단계 검증과 6단계 잠금
- 한 일: Codex의 test 변환·중복 검사를 독립 검증하고 `data/v2/manifest.json`으로 test를 잠갔다. `docs/plans.md` E-04를 완료로 표시했다.
- 바꾼 파일: `data/v2/manifest.json`(신규), `docs/plans.md`, `SESSION.md`. Codex가 만든 `test-v2.jsonl`, `test-ai-v2.jsonl`, `data/MANIFEST.md`는 수정하지 않았다.
- 검증: 시트 두 개를 같은 옵션으로 다시 변환해 두 test 파일과 바이트 동일. `validate --test` 두 파일 통과. 120행·40 씨앗·id 중복 0. 중복 검사 22개 쌍을 다시 계산해 원문·정규화·groupId 0건, 근접 4개 행 쌍이 Codex와 일치. 비교 대상 `validation-v2.jsonl`은 이 시점에 읽히지 않아 **커밋(HEAD) 버전 81행**으로 대신 비교했다(Codex는 작업 트리 파일을 읽었다). `manifest.json`은 작성 직후 해시를 다시 읽어 확인했다. `tools/`, 시트, 스키마, 카탈로그는 커밋 이후 변경 없음.
- 제약: 이 세션의 Claude는 test 문장을 읽었다. E-05 규칙 설계와 E-06 해석에서 test 문장을 근거로 조정하지 않는다.
- 다음에 할 일: E-05(규칙 기반 기준선, Codex). 그 전에 `validation-v2.jsonl`·`validation-sheet.csv`의 잠금을 풀고 변경 내용을 확인한다.
- 결정 필요: validation 보완(짧고 지저분한 문장 추가) 여부.

### 2026-12-07 15:10 · Codex · E-04 4~5단계 최종 평가셋 변환·중복 검사
- 한 일: 확정된 사람·AI 시트를 지정한 작성자·검수자·ID 시작 번호·그룹 접두어로 각각 새 JSONL에 변환하고, 11개 비교 파일에 대한 중복 결과를 MANIFEST에 기록했다.
- 바꾼 파일: `data/v2/test-v2.jsonl`, `data/v2/test-ai-v2.jsonl`(신규), `data/MANIFEST.md`, `SESSION.md`.
- 검증(실행한 것만): `import_eval_sheet.py`로 각각 84행·36행을 생성했다. `score_map_assistant.py validate --test`가 두 파일을 모두 통과시켰다. 합계 120행·40개 그룹이며 두 파일 사이의 `id`와 `groupId` 겹침은 각각 0건이다.
- 집계(사람 작성 84행): ko·en·ar 각 28행. normal 60, negative 6, ambiguous 6, safety 0, compound 12. `human` 84행. `review.by`는 `MT:번역기` 56행, 미기재 28행.
- 집계(AI 작성·검수 36행): ko·en·ar 각 12행. normal 12, negative 6, ambiguous 3, safety 15, compound 0. `generated` 36행. `review.by`는 `LLM:claude-agent` 24행, 미기재 12행.
- 집계(합계 120행): ko·en·ar 각 40행. normal 72, negative 12, ambiguous 9, safety 15, compound 12. `human` 84행, `generated` 36행. `review.by` 미기재 40행.
- 검증(실행한 것만): v2 validation을 포함한 22개 파일 쌍의 원문·정규화 문장·`groupId` 중복이 전부 0건이다. 한국어·영어 3-gram Jaccard 0.6 이상은 파일 쌍 기준 20건, 고유 평가·비교 행 ID 쌍 4건이다. 비교 건너뜀 0건이며 MANIFEST에는 ID와 유사도만 기록했다.
- 다음에 할 일: Claude가 집계·중복 결과를 검토한 뒤 6단계 잠금을 진행한다.
- 결정 필요: 없음.

### 2026-12-07 15:02 · Codex · E-04 1b-lite 검수 표기와 파일별 ID 지원
- 한 일: 규칙 7을 적용해 test의 사람 작성 행과 `reviewedBy`가 있는 AI 작성 행을 검증한다. 변환기에 `--reviewed-by`, `--id-start`, `--group-prefix`를 추가하고, 번역 출처는 작성자 종류와 무관하게 `MT:`와 `LLM:`을 받는다.
- 바꾼 파일: `tools/score_map_assistant.py`, `tools/import_eval_sheet.py`, `SESSION.md`(이 기록).
- 검증(실행한 것만): 저장된 v1 검증 응답 22개를 수정 전후 각각 JSON으로 채점해 보고서 12,080바이트를 직접 비교했다. 바이트와 SHA-256이 일치했으며, 의도 20/22·의도+대상 19/22·형식 오류 0건을 재현했다.
- 검증(실행한 것만): 저장소 밖 임시 폴더에서 SCHEMA 예시 5개와 오프셋 복원, 규칙 1~9 위반 차단 사례, 기존 CSV 변환 시험을 확인했다. 검수자 있는 generated test가 통과했고, 검수자 누락·빈 문자열·숫자는 거부했다. 검수자가 없는 generated validation은 통과했다. 합성 사람·AI 시트의 ID 번호와 그룹 접두어를 다르게 지정해 두 결과가 겹치지 않고 결합 스키마 검증을 통과함을 확인했다.
- 다음에 할 일: 사용자 검수 이후 사람·AI 시트를 각각 변환하는 별도 작업에서 이 옵션을 사용한다.
- 결정 필요: 없음. 기존 문서의 갱신이 필요한 표기는 발견 사항에 기록했다.

### 2026-12-07 · Claude · sheets 폴더 정리
- 한 일: 사용자 요청으로 `data/v2/sheets/`를 정리했다. 삭제 전에 `.ai-poc/backup-test-sheets-20261207/`(git 제외)에 복사하고 해시로 확인했다. 삭제: `test-sheet.xlsx`(원본), `test-sheet-review.xlsx`(이전 검수용), `test-sheet.csv`(오래된 중간 버전, git 추적 파일이라 삭제가 변경으로 보인다). 남김: `template.csv`, `validation-sheet.csv`, `test-sheet-human.csv`, `test-sheet-ai.csv`, `test-sheet-review-2.xlsx`.
- 바꾼 파일: `data/v2/sheets/`(위 3개 삭제), `SESSION.md`
- 검증: 백업 3개의 sha256이 원본과 일치. `data/v2/validation-v2.jsonl`은 이 시점에도 다른 프로세스가 잡고 있어 읽을 수 없다.
- 다음에 할 일: 사용자의 최종 검토 후 Codex 1b-lite.
- 결정 필요: 없음.

### 2026-12-07 · Claude · 사용자가 수정한 검수용 시트 반영: 사람 28줄 + AI 12줄
- 한 일: 사용자가 `test-sheet-review.xlsx`에서 AI 줄 4개(행 2, 3, 8, 28)를 직접 고쳤다(해당 xlsx는 엑셀에서 열려 있어 수정하지 않았다). 고친 줄은 사용자 작성이므로 `작성`을 `사람`으로 바꾸고, 문장 변경에 맞춰 칸을 정렬했다: 행 2 `target_key`를 `L115`로, 행 3의 `phrase_en`·`phrase_ar`, 행 8 `target_key`를 새 레이어 `L116`(카탈로그 추가)으로, 행 28 `tags`에서 `question` 삭제. 행 2·8의 아랍어는 번역기 결과가 대상 이름과 맞지 않거나(행 2 오역, 행 8 이름 분리) LLM 번역으로 대체하고 `note`에 표시했다. `test-sheet-human.csv`(28줄), `test-sheet-ai.csv`(12줄)를 다시 만들고 새 검수용 `test-sheet-review-2.xlsx`를 만들었다.
- 바꾼 파일: `data/v2/sheets/test-sheet-human.csv`, `test-sheet-ai.csv`, `test-sheet-review-2.xlsx`(신규), `data/v2/catalog-fixture.json`(`L116`), `data/v2/AUTHORING.md`, `docs/plans.md`, `SESSION.md`
- 검증: 사람 28줄 `--split test` 변환·검증 통과(84행), AI 12줄 구조 점검 변환 통과(36행). 구성 normal 24·negative 4·ambiguous 3·safety 5·compound 4, 처음 보는 레이어 요청 9줄. 학습 문장과의 근접 일치는 영어 3건(행 3, 20, 33, 0.61~0.68), 완전 일치 없음.
- 다음에 할 일: 사용자가 `test-sheet-review-2.xlsx`를 확인한다. 이상이 없으면 Codex가 1b-lite를 구현하고 두 CSV를 변환해 `test-v2.jsonl`, `test-ai-v2.jsonl`을 만든다.
- 결정 필요: 없음.

### 2026-12-07 · Claude · test 시트 정리: 사람 24줄 + 별도 에이전트 16줄, 검수용 엑셀 생성
- 한 일: 사용자의 요청으로 시트를 정리했다. 사용자 문장 24줄은 칸 값만 보정(구절 칸, 대상 코드, 공백·따옴표 오류 수정)해 `data/v2/sheets/test-sheet-human.csv`로 저장했다. 내용상 고쳐야 했던 16줄은 **프로젝트를 보지 못한 별도 에이전트**(파일을 읽지 않도록 지시)에게 구분·의도·표준 이름·문체 힌트만 주고 한·영·아 문장을 쓰게 해 `test-sheet-ai.csv`로 저장했다(행 37의 아랍어 오복사만 같은 에이전트의 번역으로 대체, 사람 파일의 `note`에 표시). 사용자가 한눈에 검수할 수 있게 `test-sheet-review.xlsx`(40줄, AI 줄 노란색)를 만들었다. 사용자의 `test-sheet.xlsx`와 `test-sheet - 복사본.xlsx`, 기존 `test-sheet.csv`는 변경하지 않았다.
- 바꾼 파일: `data/v2/sheets/test-sheet-human.csv`, `test-sheet-ai.csv`, `test-sheet-review.xlsx`(신규), `data/v2/SCHEMA.md`(규칙 7 완화 기록), `data/v2/AUTHORING.md`, `docs/plans.md`, `SESSION.md`
- 검증: 표준 이름이 AI 줄의 모든 언어 문장에 정확히 한 번 있음 확인. 사람 24줄은 `import_eval_sheet.py --split test`로 72행 변환·검증 통과(임시 출력). AI 16줄은 test 분할이 `generated`를 아직 받지 않아 validation 분할로 구조만 점검해 48행 변환 통과. AI 줄과 학습 v3·v1 평가·원본 128의 근접 일치 1건(행 33 영어 0.68). 구성 normal 24·negative 4·ambiguous 3·safety 5·compound 4.
- 제약: 이 세션의 Claude는 사용자 test 문장을 읽었다. E-05의 규칙 설계와 E-06 해석에서 test 문장을 근거로 규칙·정답을 조정하지 않는다.
- 다음에 할 일: 사용자가 `test-sheet-review.xlsx`를 검수한다. 그 뒤 Codex가 1b-lite(규칙 7 완화, `--reviewed-by` 등)를 구현하고, 두 CSV를 변환해 `test-v2.jsonl`, `test-ai-v2.jsonl`을 만든다.
- 결정 필요: 검수 결과(수정할 줄이 있으면 알려주기), 검수자 ID.

### 2026-12-07 · Claude · 사용자 test 시트 내용 검토(사용자 요청으로 문장을 읽음)와 카탈로그 확장
- 한 일: 사용자의 명시적 요청으로 `test-sheet.xlsx`의 문장 내용을 읽고 행·칸별 수정 지시를 작성했다. 형식 오류(영어·아랍어 문장 속 이름이 카탈로그 표기와 다름, `PREV` 칸, 공백)뿐 아니라 내용 문제(학습 문장과 거의 같은 메디나 빌딩 문장, 시설 유형 줄 0개, 부정이 아닌 줄이 부정으로 분류됨, 안전 줄이 상황 설명 문장, 인젝션 줄 없음, 아랍어 오번역 행)를 확인했다. 시트에 쓰인 실제 레이어를 위해 `data/v2/catalog-fixture.json`에 `L111`~`L115`를 추가하고 AUTHORING.md 키 목록을 갱신했다.
- 바꾼 파일: `data/v2/catalog-fixture.json`(레이어 5개 추가), `data/v2/AUTHORING.md`, `SESSION.md`. 사용자 시트와 다른 저장소 파일은 변경하지 않았다.
- 검증: 안내한 구절 값을 적용한 사본(수정 없이 둘 24줄)이 새 카탈로그로 72행 변환·검증을 통과함을 확인했고, 구절이 문장에 정확히 한 번 있는지 전부 확인했다. 새로 쓸 16줄과 최종 시트는 아직 없다.
- **제약:** 이 세션의 Claude는 이제 test 문장을 읽었다. E-05(규칙 기준선)의 규칙 설계와 E-06 해석에서 test 문장을 근거로 규칙·정답을 조정하지 않는다. 규칙은 학습 데이터와 validation으로만 만든다.
- 다음에 할 일: 사용자가 시트를 고쳐 CSV로 내보내 점검 명령을 실행한다.
- 결정 필요: 없음.

### 2026-12-07 · Claude · 사용자 test 시트(xlsx) 구조 점검 (문장 미열람)
- 한 일: 사용자의 `data/v2/sheets/test-sheet.xlsx`를 시스템 Python의 openpyxl로 읽어 임시 CSV(스크래치패드)로 바꾼 뒤 변환 스크립트와 메타데이터 분석으로 점검했다. **문장 내용은 화면에 출력하지도 평가하지도 않았다.** 새 의존성은 설치하지 않았다.
- 바꾼 파일: `SESSION.md`만(저장소 파일은 변경 없음).
- 검증: 머리글 15열 일치, 데이터 40줄, 숨김 행·열 없음. 변환은 **오류로 실패**(출력 파일 미생성). 이름 불일치(en·ar 위주, ko 일부), 행 32의 PREV 칸 오류, 행 27·34의 ar 앞뒤 공백. 구성: normal 24·negative 4·ambiguous 3·safety 2·compound 7(계획 24·4·4·5·3), normal 의도에 `SET_ASSET_TYPE` 없음, normal 레이어 요청 17건 중 처음 보는 레이어(L101~L104) 0건, safety에 인젝션 `ready` 없음, 행 33·34의 `catalog_ref`와 `outcome`이 서로 맞지 않음, 학습 문장과의 근접 중복 행 2·10·20. `validation-v2.jsonl`은 다른 프로세스가 잡고 있어 중복 비교를 하지 못했다.
- 확인하지 못한 것: ko·en·ar의 의미 일치, 아랍어 역번역 여부, 문장의 자연스러움과 다양성.
- 다음에 할 일: 사용자가 시트를 고쳐 CSV로 다시 내보내 점검 명령을 실행.
- 결정 필요: 없음.

### 2026-12-07 12:26 · Codex · E-04 2단계 관찰 1·2 반영
- 한 일: 짧은 실제 입력 형태의 한국어 씨앗 6개와 숨길 레이어 이름이 빠진 `targetRequired` 씨앗 1개를 끝에 추가했다. 영어·아랍어도 직접 작성했다. 정상 6개 의도를 한 번씩 담았고, 한국어 길이는 10~11자이며 6개 대상 중 5개는 카탈로그의 `unseen`이다.
- 바꾼 파일: `data/v2/sheets/validation-sheet.csv`, `data/v2/validation-v2.jsonl`, `SESSION.md`.
- 검증(실행한 것만): `tools/import_eval_sheet.py --split validation --author-type generated --author-id codex --translator-label LLM:codex`로 임시 JSONL을 생성했다. SHA-256 비교로 기존 CSV 헤더·27줄과 기존 JSONL 81행(`v2v-001`~`v2v-081`)의 바이트가 일치함을 확인한 뒤 교체했다. 교체 전후 `score_map_assistant.py validate --validation`에서 102행 통과. 최종 34개 묶음, 언어별 34행과 `targetRequired` 3행을 확인했다.
- 다음에 할 일: 보완된 validation 초안의 문장과 정답을 검토한다.
- 결정 필요: 없음.

### 2026-12-07 · Claude · E-04 2단계(validation 초안) 검증
- 한 일: Codex가 작성한 `data/v2/validation-v2.jsonl`(81행)과 `validation-sheet.csv`를 독립 검증. `docs/plans.md` E-04에 2단계 결과와 관찰을 기록. 사용자의 `data/v2/sheets/test-sheet.csv`(작성 중)는 열지 않았다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`
- 검증: `validate` 81행 통과, 구성(정상 16·부정 3·모호 2·안전 3·복합 3), 언어별 27행, 묶음 27, 작성자 `generated/codex`와 `review.by = LLM:codex` 확인. 학습 v3, v1 validation·test, 원본 128 대비 원문·정규화·`groupId` 중복 0건, 근접 중복(Jaccard ≥ 0.6) 0건. 한국어 문장 길이 중앙값 33자(학습 20자). 영어·아랍어는 표본 7개를 읽었고 원어민 검수는 없음.
- 관찰: 문체가 길고 정중해 실사용과 다르다. "대상 누락" 하위 유형이 없다. 보완 제안(짧고 지저분한 약 6줄 + 대상 누락 1줄)은 사용자 승인 대기.
- 다음에 할 일: 사용자가 `validation-sheet.csv`를 훑어보고 이상한 문장을 표시, 보완 여부 결정. 사용자의 test 시트 작성(3단계).
- 결정 필요: 보완 제안(씨앗 +7줄) 승인 여부.

### 2026-12-07 12:03 · Codex · E-04 2단계 개발용 평가셋 초안 작성
- 한 일: 15열 양식에 정상 16건, 부정·질문·미지원 3건, 모호 2건, 안전 3건, 복합 3건의 27개 문장 묶음을 작성했다. 영어·아랍어도 직접 작성했다. 정상 명령 6개 의도를 포함했고, 정상 레이어 요청 9건 중 6건은 카탈로그에 `unseen`으로 표시된 레이어를 사용했다.
- 바꾼 파일: `data/v2/sheets/validation-sheet.csv`, `data/v2/validation-v2.jsonl`(신규), `SESSION.md`.
- 검증(실행한 것만): `tools/import_eval_sheet.py --split validation --author-type generated --author-id codex --translator-label LLM:codex`로 81행을 생성했다. `tools/score_map_assistant.py validate --validation data/v2/validation-v2.jsonl` 81행 통과. 별도로 15열, 정상 6개 의도, 언어별 27행, 그룹 27개, CSV 원문과 오프셋 일치, 생성자·출처 표시, 초안 내부의 정규화 문장 중복 0건을 확인했다. 학습 문장, 기존 최종 평가 파일, 사용자 test 시트는 열지 않았다.
- 다음에 할 일: 개발용 초안의 문장과 정답을 사용자와 검토한다. 최종 평가 문장과의 교차 중복 검사는 계획의 5단계에서 진행한다.
- 결정 필요: 없음. 아랍어는 원어민 검수 전 초안이다.

### 2026-12-07 · Claude · E-04를 사용자 직접 작성(40문장)으로 정리, 열별 입력값 문서화
- 한 일: 사용자가 test 한국어 40문장을 모두 직접 쓰기로 해 B 방식을 폐기. `data/v2/template.csv`를 15열로 되돌림(18열 양식은 변환 스크립트가 거부하므로), SCHEMA의 `author`·규칙 7·AI 작성 행 문구를 test `human`만 허용으로 되돌림(구현된 채점기와 일치). `data/v2/AUTHORING.md`를 다시 작성해 **열별 입력값, 키 목록, 카탈로그 상태, 구분별 채우는 법, 40문장 배분**을 정리. `docs/plans.md` E-04, E-06 완료 기준, `docs/design.md` W1 수정.
- 바꾼 파일: `data/v2/AUTHORING.md`, `data/v2/SCHEMA.md`, `data/v2/sheets/template.csv`, `docs/plans.md`, `docs/design.md`, `SESSION.md`
- 검증: 문서 작업. 링크·앵커를 스크립트로 확인. 키 목록은 `catalog-fixture.json`에서 직접 추출.
- 다음에 할 일: Codex가 validation 초안(2단계), 사용자가 test 시트 작성(3단계).
- 결정 필요: 없음.

### 2026-12-07 · Claude · E-04 1단계 검증과 B 방식(사람 20 + AI 40) 반영
- 한 일: Codex의 `tools/import_eval_sheet.py`(1단계)를 합성 시트로 독립 검증. 정상 변환(3언어 21행, id·groupId·review 자동 부여, 오프셋, `choose` 후보 이름 교집합, `PREV`+`last_shown`)과 변환 결과의 기존 `validate` 재통과를 확인했고, 오류(번역 이름 불일치, U+200F, 없는 `target_key`, test+`generated`, 접두어 오류, 덮어쓰기)는 모두 거부됨을 확인. 사용자가 B 방식(사람 20 + 새 에이전트 AI 40, 점수 분리)을 선택해 SCHEMA(`author.reviewedBy`, 규칙 7 완화), AUTHORING.md(전면 개정), template.csv(열 18개로 확장), `docs/plans.md` E-04(1b 사양, 직렬 9단계)와 E-06 완료 기준, `docs/design.md` W1을 수정.
- 바꾼 파일: `data/v2/SCHEMA.md`, `data/v2/AUTHORING.md`, `data/v2/sheets/template.csv`, `docs/plans.md`, `docs/design.md`, `SESSION.md`
- 검증: 변환기 시험은 임시 폴더의 합성 시트(형식 시험용 문장, 평가셋에 쓰지 않음)로 실행. 규칙 7 완화와 새 열은 아직 코드에 없어 구 코드와 새 template이 맞지 않는다(1b에서 반영).
- 다음에 할 일: Codex에 1b 보완 요청 → 검토 → validation 초안(Codex) → 사용자가 사람 20문장 작성(AI 문장과 학습 데이터를 보기 전에) → 새 에이전트 40문장.
- 결정 필요: 없음. 새 에이전트 실행 시점은 사용자가 사람 20문장을 쓴 뒤.

### 2026-12-07 11:37 · Codex · E-04 1단계 평가 시트 변환기 작성
- 한 일: UTF-8 CSV(BOM 허용)를 한국어·영어·아랍어 JSONL로 변환하는 도구를 작성했다. 행 번호에서 그룹과 ID를 만들고 작성자·번역 출처·기대 결과를 반영한다. 대상 구절의 오프셋과 v2 검증, 덮어쓰기 없는 출력을 기존 채점기 함수로 처리한다.
- 바꾼 파일: `tools/import_eval_sheet.py`(신규), `SESSION.md`.
- 검증(실행한 것만): 저장소 밖 임시 폴더의 합성 시트로 BOM·BOM 없는 입력, 정상 3언어 변환, 최장 이름, 직접 지정 구절, PREV(대상 있음·없음), choose(명시 key·공통 이름), 카탈로그에서 제외된 대상 처리를 확인했다. 정상 validation·사람 작성 test 출력을 기존 `score_map_assistant.py validate`로 검증했다.
- 검증(실행한 것만): 번역 이름 불일치, U+200F, PREV 구절 누락, 반복 구절을 한 시트에서 발생시켜 언어별 오류 5건을 한꺼번에 줄 번호와 함께 확인했다. 열 개수·CSV 구문 오류 3건도 이어서 보고했다. test의 generated 작성자와 기존 파일 덮어쓰기를 거부했으며, 실패 시 새 출력이 생기지 않고 기존 파일 해시가 유지되는 것을 확인했다. 시험용 입출력은 임시 폴더에서 정리했다.
- 다음에 할 일: E-04 1단계 결과 검토 후 2단계 validation 초안에 변환기를 사용한다.
- 결정 필요: 없음.

### 2026-12-07 · Claude · E-04 계획 확정(작성 방식·변환 스크립트·아랍어 참고용)
- 한 일: 사용자 결정 반영. `data/v2/AUTHORING.md`를 표(CSV) 기반 작성 방식으로 다시 작성, `data/v2/sheets/template.csv`(열 이름만, UTF-8 BOM) 추가, `SCHEMA.md`에 `review.by` 표기 규칙(`MT:`, `LLM:`)과 번역 행 규칙 추가. `docs/plans.md` E-04를 재작성(변환 스크립트 사양, 직렬 6단계, 구성: test 40씨앗→120행, validation 약 27씨앗→81행). E-06 완료 기준에 "아랍어는 번역기 기반 참고용"과 독립 문제 수 한계 명시. `docs/design.md` D1(아랍어 참고용), W3, 위험 표 수정.
- 바꾼 파일: `data/v2/AUTHORING.md`, `data/v2/SCHEMA.md`, `data/v2/sheets/template.csv`(신규), `docs/plans.md`, `docs/design.md`, `SESSION.md`
- 검증: 문서 작업이라 실행 검증 없음. 링크·앵커를 스크립트로 확인.
- 다음에 할 일: E-04 1단계 — Codex가 `tools/import_eval_sheet.py` 작성. 이후 validation 초안(Codex) → test 시트(사람).
- 결정 필요: 없음. 사용자는 test 시트(한국어 40문장)를 작성해야 하며, 쓰는 동안 학습 데이터와 모델 출력을 보지 않는다.


### 2026-12-07 · Claude · E-03 보완 3건 검증과 E-03 최종 완료
- 한 일: Codex의 보완(규칙 8 종류 일치, 규칙 9 방향 제어 문자, 표준 출력 UTF-8)을 독립 검증하고 `docs/plans.md` E-03을 최종 완료로 표시. `data/v2/SCHEMA.md`의 규칙 8·9 문구를 "채점기 반영됨"으로 정정.
- 바꾼 파일: `docs/plans.md`, `data/v2/SCHEMA.md`, `SESSION.md`
- 검증: 종류 불일치 6종 차단, 정상 5종 통과, 방향 제어 문자 11종 차단(v1에는 미적용), 이전 차단 사례 회귀 없음, 예시 5개 통과, `PYTHONIOENCODING` 없이 마크다운 직접 출력 종료코드 0·UTF-8 디코딩 성공, v1 보고서가 수정 전과 바이트 동일(의도 20/22, 의도+대상 19/22). Codex 수정은 `tools/score_map_assistant.py` 한 파일(37줄). v2 합성 채점·Node 테스트는 직접 실행하지 않음.
- 다음에 할 일: E-04(평가셋 v2 작성·아랍어 검수). 사전 결정 필요.
- 결정 필요: E-04 test 작성자(모델 개발에 관여하지 않은 사람), 아랍어 원어민 검수자와 일정, D3 보류 확인.


### 2026-12-07 · Claude · 범위 변경 반영: 운영 배포 없음, 로컬 PC 전용 PoC
- 한 일: 사용자 지시("운영 배포는 없고 로컬 PC에서 동작")를 설계서·계획서에 반영. `docs/design.md`: 범위 문단 추가, 구조 절을 로컬 구조 중심으로 재작성(배포 구조는 보류 참고), W5를 "로컬 서빙(PoC)"으로 재작성(S1 채택, S2·S3·배포 항목은 보류), D2 문구 수정, **D3를 보류로 변경(사용자 확인 요청)**, P0·P3 행과 위험 표 수정, "범위에서 하지 않는 것"에 운영 배포 추가. `docs/plans.md`: E-07(운영 사양 확인) 제외 처리, 진행 순서를 E-06까지로, P2~P4 시작 조건 수정. `README.md`·`AGENTS.md`에 범위 명시.
- 바꾼 파일: `docs/design.md`, `docs/plans.md`, `SESSION.md`, `README.md`, `AGENTS.md`
- 검증: 문서 작업이라 실행 검증 없음. 링크·앵커를 스크립트로 확인.
- 다음에 할 일: Codex의 E-03 보완 3건 검증 후 E-03 닫기 → E-04.
- 결정 필요: D3 보류 확인(S2 대신 현행 Python 서버 유지), E-04 작성자·검수자.


### 2026-12-07 11:12 · Codex · E-03 규칙 8·9와 표준 출력 UTF-8 보완
- 한 일: 현재 카탈로그 상태의 key별 종류를 보존해 `targetKey`와 `candidates`가 의도와 맞는지 검사한다. v2 `text`의 금지 방향 제어 문자는 코드포인트와 함께 오류로 보고한다. CLI 표준 출력은 UTF-8로 설정한다.
- 바꾼 파일: `tools/score_map_assistant.py`, `SESSION.md`(이 기록).
- 검증(실행한 것만): 수정 전에는 종류가 틀린 참조 7건과 금지 방향 제어 문자 11종을 넣은 행이 통과했고, cp949 표준 출력에서 합성 Markdown 채점이 인코딩 오류로 종료됐다. 수정 후 같은 참조·문자를 줄 번호와 함께 모두 차단했고, 같은 cp949 환경에서 아랍어가 포함된 Markdown 표준 출력을 UTF-8로 디코딩해 확인했다.
- 검증(실행한 것만): SCHEMA 예시 5개가 통과했고 `--fill-offsets`가 원래 값을 복원했다. 정상 종류 6개와 카탈로그 상태에서 추가·제거된 key를 처리했다. 저장된 v1 검증 응답 22개를 수정 전후 재채점해 의도 20/22, 의도+대상 19/22, 형식 오류 0건 및 보고서 SHA-256 일치를 확인했다.
- 다음에 할 일: E-04 예문 작성에 보완한 검증 모드를 적용한다.
- 결정 필요: 없음.

### 2026-12-07 · Claude · E-03 검증과 완료 처리(보완 3건 남음)
- 한 일: Codex의 채점기를 독립 검증. v1 수치 재현, 검증 모드 시험(위반 12종·그룹·덮어쓰기·torch 미로드), 결정성 확인. 발견한 빈틈 2건(종류 불일치 `targetKey`, 방향 제어 문자)은 스펙 쪽 규칙 누락이라 `data/v2/SCHEMA.md`에 규칙 8·9로 추가. `docs/plans.md` E-03을 완료로 표시하고 결과 절 작성.
- 바꾼 파일: `data/v2/SCHEMA.md`(규칙 8·9 추가), `docs/plans.md`, `SESSION.md`
- 검증: 현행 모델로 검증 22문장을 새로 생성(예전 답안과 22/22 일치)해 `score --schema v1` → 의도 20/22, 의도+대상 19/22, 형식·경계 오류 0, 잘못된 실행 후보 0/8. SCHEMA 예시 5개 통과, 오프셋 복원 5/5, 일부러 틀린 행 12종 차단, 빈틈 2건 통과 확인, `--format markdown`의 콘솔(cp949) 출력 오류 재현. v2 합성 채점·Node 테스트는 직접 실행하지 않음.
- 다음에 할 일: Codex에 보완 3건 요청(종류 불일치 검사, 방향 제어 문자 검사, 표준 출력 UTF-8) → 그 후 E-04. 작성자·검수자 지정.
- 결정 필요: 보완을 E-04 전에 할지(권고) 건너뛸지, E-04 작성자·검수자.


### 2026-12-07 10:59 · Codex · E-03 평가셋 검증과 모델 채점기 구현
- 한 일: 신규 채점기에 스키마 일관성 규칙 7개, 빠진 유니코드 오프셋 채우기, 기존 서버 파싱·경계 검사를 적용한 모델 수준 채점, JSON·Markdown 보고서, 수동 오답 분류를 구현했다. 보고서는 건수와 Wilson 95% 신뢰구간, 언어·구분·의도별 집계, P50/P95 지연을 포함한다.
- 바꾼 파일: `tools/score_map_assistant.py`(신규), `SESSION.md`.
- 검증(실행한 것만): 현행 `t05-llm-v3`의 `predict --validation`으로 v1 검증 22개를 다시 생성해 `score --schema v1`로 채점했다. 과거 답안과 22/22 일치했고 의도 20/22, 의도+대상 19/22, 형식·경계 오류 각 0건을 재현했다. 보류 정답 8건의 잘못된 실행 후보는 0건이었다. 같은 입력의 JSON 결정성, Markdown과 수동 분류 출력도 확인했다.
- 검증(실행한 것만): `validate --examples`로 원본 예시 5개 통과, `--fill-offsets`로 지운 오프셋 3쌍 원래 값 복원. 합성 입력으로 규칙 7개의 위반 진단, 아랍어 코드포인트, 대상 구절의 누락·중복, 기존 출력 파일 보호를 확인했다. 합성 v2 응답 5개로 형식·경계 오류 분리, 보류 대상 집계, 구간·지연 계산을 검증했다. 검증 모드 실행 후 torch 미로드를 확인했다.
- 다음에 할 일: E-04의 개발용 평가 예문에 오프셋 채우기와 스키마 검증을 적용한다.
- 결정 필요: 없음. 카탈로그 배경지도의 `training` 누락은 발견 사항에 기록했다.

### 2026-12-07 · Claude · E-02 검증과 완료 처리
- 한 일: Codex의 E-02 결과를 독립 검증하고 `docs/plans.md` E-02를 완료로 표시, 결과 절 추가. Codex가 앞선 검토 로그에 남긴 발견(지도 저장소의 기존 Node 테스트)을 확인해 E-01 Q1 항목에 반영.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`
- 검증: `data/MANIFEST.md`의 해시 10개·행 수 재계산 일치, 결합 바이트 3건 일치, 원본 해시와 `split-manifest.json`의 `source_sha256` 일치, 학습·보강 7개 × validation·test 중복 0건, 근접 중복(3-gram Jaccard≥0.8) 0건, 체크포인트 `train_sha256` 일치(v2, v3), `git` 기준 데이터 파일 변경 없음. 지도 저장소의 `tests/map-assistant-*.test.mjs` 존재와 실행 스크립트(`node --experimental-strip-types --test`) 확인. 해당 테스트를 직접 실행하지는 않음.
- 다음에 할 일: E-03(채점기, Codex). E-01 승인 확정, E-04 작성자·검수자 지정.
- 결정 필요: E-01 승인(커밋은 되어 있음), Q1은 P1에서 (c) 유지·P3에서 (b) 재검토로 갱신.
- 발견 사항(기록만): 지도 저장소 `ksa-platform-front-map`의 `.env.local`이 수정된 상태로 git에 잡혀 있다. 내용은 열지 않았다. 추적 중인 파일이라면 커밋·푸시 전에 확인이 필요하다.


### 2026-12-07 10:44 · Codex · E-02 데이터 파생 관계와 중복 검사 정리
- 한 일: 아카이브와 학습 도구의 기본값을 대조해 v1 데이터 표와 파생 그래프를 작성했다. 세 보강 학습 파일의 결합 순서를 원시 바이트로 확인했다. 보강 예문 작성 도구와 생성형 결합 파일의 당시 생성 명령은 미확인으로 기록했다.
- 바꾼 파일: `data/MANIFEST.md`(신규), `SESSION.md`.
- 검증(실행한 것만): 프로젝트 루트의 `.\.ai-poc\llm-venv\Scripts\python.exe`로 읽기 전용 스크립트를 실행했다. 기존 데이터 10개와 루트 원본의 작업 전후 SHA-256이 모두 일치했다. 학습·보강 파일 7개와 검증·최종 평가셋의 14개 조합에서 원문·정규화 문장·그룹 중복이 모두 0건이었다. 분할 근거, 세 결합 결과, MANIFEST의 행 수·해시·링크를 재확인했다.
- 다음에 할 일: E-03 채점기 작업에서 MANIFEST를 v1 입력 파일의 출처·용도 기준으로 사용한다.
- 결정 필요: 없음.

### 2026-12-07 · Claude · E-01 평가셋 v2 스키마·작성 가이드·카탈로그 구현
- 한 일: `data/v2/`에 `SCHEMA.md`, `AUTHORING.md`, `catalog-fixture.json` 작성. Q1은 권고안(c)로 진행(P1은 모델 수준만 채점, 안전 사례는 문장·형식까지만). 계획서와 다르게 정한 두 가지: ① `expected` 묶음 대신 v1과 같은 최상위 `intent`/`target` 유지(기존 채점 코드 재사용), ② `expectedOutcome.status`는 프론트 `LookupResult` 상태값(`ready`/`choose`/`targetRequired`/`previousMissing`/`unavailable`/`unsupported`/`multipleActions`) 사용. E-03 범위에 오프셋 채우기 기능 추가. 계획서(`docs/plans.md`) E-01 절에 결과 기록.
- 바꾼 파일: `data/v2/SCHEMA.md`, `data/v2/AUTHORING.md`, `data/v2/catalog-fixture.json`(신규), `docs/plans.md`, `SESSION.md`
- 검증: 카탈로그 상태 5개에 변경을 적용해 `key` 중복·없는 `key` 삭제 없음 확인. 스키마 예시 5개를 파싱해 오프셋·길이·구분과 의도·상태와 의도·`targetKey`/`candidates` 존재·아랍어 `review` 규칙 통과. 채점기 연동은 E-03에서 확인. 학습·서버·프론트는 실행하지 않음.
- 다음에 할 일: 사용자 검토 후 E-01 확정 → E-02(데이터 파생 관계 문서화, Codex). E-04 작성자·검수자 지정.
- 결정 필요: E-01 승인, Q1 권고안(c) 확정, 아랍어 예시·이름 검수자.

### 2026-12-07 10:31 · Codex · 이전 후 재현성과 공동 작업 경로 검토
- 한 일: 새 저장소의 학습·추론 경로, Git 추적 범위, 지도 프론트 연결, Claude Code 2.1.284의 작업 지침 경로, 재정렬된 E-01~E-07 계획서를 대조했다.
- 바꾼 파일: `SESSION.md` (이 검토 기록).
- 검증(실행한 것만): 옮긴 가상환경에서 서버 단위 테스트 4개 통과. 실제 `t05-llm-v3` 단독 추론으로 메디나 빌딩의 `SHOW_LAYER` 응답 확인. 별도 포트에서 추론 서버를 CUDA로 기동해 `/health` 200과 비로그인 `/interpret` 401을 확인한 뒤 종료했다. 지도 프론트 Node 테스트 77개 통과. 로컬 문서 파일 링크 오류 0건. 학습 데이터 184건과 한·영 각 92건 확인.
- 발견 사항: `docs/` 5개가 Git에서 제외돼 새 클론의 README·AGENTS.md 링크가 깨진다. AssistantChat·HTTP 요청 모듈·Vite 프록시는 별도 지도 저장소의 미커밋 작업이다. README의 시작 절차는 옮겨 둔 가상환경과 모델을 전제로 한다. 상위 `CLAUDE.md`에서 이 프로젝트의 `AGENTS.md`를 가져오는 설정은 확인되지 않았다. 현재 E-01 Q1의 전제와 달리, 지도 저장소에는 Node로 대상 조회·세션 검증을 실행하는 테스트가 있다.
- 다음에 할 일: 실제 Claude 세션의 지침 로딩 범위와 공동 작업에 필요한 문서·프론트 버전을 확인한다. E-01에서 기존 Node 테스트의 재사용 범위를 판단한다. 로그인한 지도 통합 시험과 T13 평가는 이번 검토에서 실행하지 않았다.
- 결정 필요: 새 체크아웃에도 전달할 설계·계획 문서와 프론트 기준 리비전, E-01 Q1의 실제 실행 평가 범위.

### 2026-12-07 · Claude · 계획서를 직렬 순서로 재정렬하고 번호 변경
- 한 일: `docs/plans.md`를 진행 순서(직렬)대로 재작성. 번호가 곧 순서가 되도록 task 번호를 바꾸고, 선행 관계·본문 참조를 모두 갱신. 데이터 정리 계획서에서 이미 반영된 `.gitignore` 제안 삭제.
- **번호 변경표(이 파일의 이전 로그는 옛 번호):** 옛 E-03→**E-01**(평가셋 스키마), 옛 E-01→**E-02**(데이터 파생 관계), 옛 E-05→**E-03**(채점기), 옛 E-04→**E-04**(평가셋 작성), 옛 E-06→**E-05**(규칙 기준선), 옛 E-07→**E-06**(비교 보고), 옛 E-02→**E-07**(운영 사양)
- 바꾼 파일: `docs/plans.md`, `docs/design.md`(P0 행), `README.md`(E-01→E-02 참조), `SESSION.md`
- 검증: 문서 작업이라 실행 검증 없음. 링크·앵커를 스크립트로 확인.
- 다음에 할 일: E-01(평가셋 v2 스키마·작성 가이드) 승인 후 착수. 결정 필요 항목은 E-01 Q1(권고: 모델 수준만 채점), 이후 E-04 작성자·검수자, E-05 규칙 수정 횟수 상한(제안 5회).
- 결정 필요: 위와 같음. 푸시는 사용자가 개인 계정 로그인 후 진행.

### 2026-12-07 · Claude · `.ai-poc`를 프로젝트 안으로 이전, gitignore 보강
- 한 일: `D:\dt-cloud\.ai-poc`의 `checkpoints`, `pretrained`, `llm-venv`, `browser-venv`, `t10/t11-asset-dist`, 로그 2개를 `dt-ai-assistant/.ai-poc/`로 이동. `venv`(구형)만 잠겨 있어 옛 위치에 남음. 학습 코드 2곳의 경로를 `POC_DIRECTORY / ".ai-poc"`로 수정. `.gitignore`에 `.ai-poc/`, 모델 가중치 확장자, 가상환경, 비밀 정보(.env, 키, 인증서, secret/credentials), 로그, 에디터 파일 추가. README·AGENTS·docs의 명령 경로 갱신.
- 바꾼 파일: `.gitignore`, `tools/train_generative_map_assistant.py`, `tools/train_map_assistant.py`(각 1줄), `README.md`, `AGENTS.md`, `SESSION.md`, `docs/*`
- 검증: 이동한 venv로 `unittest discover -s tools` → 4개 통과, `predict`(이동한 모델·어댑터) → 정상 JSON. `git add -n .`로 추적 후보 23개 확인(`.ai-poc` 0개, 5MB 초과 파일 없음). 규칙 샘플 `git check-ignore`로 확인. 추적 후보 파일에서 비밀 정보 패턴(password/secret/api key/JWT/private key) 검색 → 없음(루프백 주소만). 추론 서버 재기동과 프론트 연동은 이번에 확인하지 않음.
- 다음에 할 일: 사용자가 `venv` 정리, remote 설정과 첫 커밋 승인, E-01~E-03 착수.
- 결정 필요: 원격 저장소 공개 범위 확인(`data/`의 평가셋이 올라감), 첫 커밋과 푸시 시점.

### 2026-12-07 · Claude · README 실행 명령 정리
- 한 일: 기존 README 테스트 명령(`..\..\.ai-poc\...`)은 `tools\`에서만 동작해 프로젝트 루트에서 실행하면 실패함을 재현. 루트 기준 명령으로 교체하고 서버·모델 단독·프론트 실행, 오류 표를 README에 정리. AGENTS.md 테스트 명령과 poc-result 안내 갱신.
- 바꾼 파일: `README.md`, `AGENTS.md`, `docs/poc-result.md`, `SESSION.md`
- 검증: 루트에서 `unittest discover -s tools` → 4개 통과. `predict` 명령 → JSON 출력 확인. 추론 서버를 8013 포트로 실제 기동 → CUDA(`t05-llm-v3`), `/health` ready 확인 후 종료. 프론트 `pnpm dev`와 인증 포함 `/interpret` 호출은 실행하지 않음.
- 다음에 할 일: 프론트 연동은 사용자가 직접 확인.
- 결정 필요: git 저장소 초기화 여부와 원격 저장소 위치.

### 2026-12-07 · Claude · 문서 통합: plans·archive를 각 1파일로, SESSION.md 루트 복귀
- 한 일: `SESSION.md`를 루트로 되돌림(Codex 공유용). `docs/plans/`(8개)를 `docs/plans.md`, `docs/archive/`(10개)를 `docs/archive.md` 한 파일로 통합. 본문은 헤더 단계와 링크만 바꿈. 링크·앵커를 새 위치 기준으로 재계산. 이제 `docs/`는 5개 문서(design, poc-result, guide-llm-beginners, plans, archive).
- 바꾼 파일: `SESSION.md`(이동), `docs/plans.md`·`docs/archive.md`(신규), `docs/design.md`, `docs/poc-result.md`, `docs/guide-llm-beginners.md`, `README.md`, `AGENTS.md`. 삭제: `docs/plans/*`, `docs/archive/*`(통합본에 전부 포함, 원본은 세션 임시 폴더에 백업).
- 검증: 모든 `.md`의 상대 링크와 앵커를 스크립트로 확인 → 문제 0건. 통합 전 파일의 모든 줄이 통합본에 있는지 비교 → 누락은 경로 문구를 의도적으로 고친 줄과 파일 제목뿐. 코드 변경 없음.
- 다음에 할 일: 승인된 task 착수(E-01~E-03), git 저장소 초기화 여부 결정.
- 결정 필요: git 저장소 초기화 여부와 원격 저장소 위치.

### 2026-12-07 · Claude · 모든 문서를 docs/ 아래로 정리
- 한 일: `SESSION.md`, `plans/`, `docs/archive.md`를 `docs/` 아래로 이동. `README.md`, `AGENTS.md`는 루트 유지(AGENTS.md는 Codex가 루트에서 찾는다). 모든 마크다운 링크를 옛 위치 기준으로 해석해 새 위치 기준으로 다시 계산. README·AGENTS·계획서 본문의 경로 표기 갱신. 옛 폴더 `docs/ai-poc`는 사용자가 삭제 완료.
- 바꾼 파일: `SESSION.md`, `docs/plans.md*`, `docs/archive.md*`(링크만), `docs/design.md`, `docs/guide-llm-beginners.md`, `README.md`, `AGENTS.md`
- 검증: 모든 `.md`의 상대 링크를 스크립트로 확인 → 깨진 링크 0건. 코드는 변경 없음.
- 다음에 할 일: 승인된 task 착수(E-01~E-03), git 저장소 초기화 여부 결정.
- 결정 필요: git 저장소 초기화 여부와 원격 저장소 위치.

### 2026-12-07 · Claude · 프로젝트를 `dt-ai-assistant`로 이전하고 문서 통합
- 한 일: `docs/ai-poc` → `D:\dt-cloud\dt-ai-assistant`로 복사(원본 폴더가 이 세션의 작업 디렉터리라 이동이 `Device or resource busy`로 실패). 학습 코드의 `.ai-poc` 경로 계산 2곳을 `POC_DIRECTORY.parent / ".ai-poc"`로 수정. 문서를 `docs/`(design, poc-result, guide-llm-beginners) 3개로 통합하고 루트 `README.md`, `archive/README.md` 색인 추가. 설계서 2개는 `docs/design.md`(부록 A)로 합침. archive 링크·명령의 경로 갱신.
- 바꾼 파일: `tools/train_generative_map_assistant.py`, `tools/train_map_assistant.py`(각 1줄), `docs/*`(신규·병합), `README.md`·`archive/README.md`(신규), `AGENTS.md`, `SESSION.md`, `plans/E-01·README`(경로), `archive/*.md`(링크·경로만)
- 검증: 기존 `tools/`에서 `python -m unittest test_serve_map_assistant` → 4개 통과. `train_*` 모듈 import 시 `WORK`가 `D:\dt-cloud\.ai-poc`로 계산되고 기반 모델 폴더가 존재함을 확인. 모든 마크다운 상대 링크를 스크립트로 확인 → 깨진 링크 0건. 복사 직후 원본과 파일 42개 모두 일치. 학습·추론 서버·프론트는 실행하지 않음.
- 다음에 할 일: 사용자가 옛 폴더 삭제, 승인된 task(E-01~E-03) 착수. 이 저장소는 아직 git으로 관리되지 않음(독립 저장소 생성은 사용자 결정).
- 결정 필요: git 저장소 초기화 여부와 원격 저장소 위치.

### 2026-12-07 · Claude · D6 확정과 P0~P1 task 계획서 작성
- 한 일: D6=로그 미저장을 설계서·AGENTS.md·이 파일에 반영(W5 감사 항목, W6 피드백 항목, 위험 표 수정). `plans/`에 인덱스와 E-01~E-07 계획서 작성. AGENTS.md에 "작업 전 계획서·승인" 규칙 추가.
- 바꾼 파일: `plans/README.md`, `plans/E-01~E-07*.md`(신규), `docs/design.md`, `AGENTS.md`, `SESSION.md`
- 검증: 문서 작업이라 실행 검증 없음.
- 다음에 할 일: 사용자가 계획서를 검토·승인하면 승인된 task부터 착수(E-01·E-02·E-03은 독립 착수 가능).
- 결정 필요: E-03 Q1(파이프라인 수준 안전 평가 실행 방식, 권고 c), E-04 작성자·검수자 지정, E-06 규칙 수정 횟수 상한(제안 5회).

### 2026-12-07 · Claude · 설계 결정 D1~D5 반영
- 한 일: 사용자 결정(D1·D3·D4·D5 권고안, D2는 로컬 GPU 사용·외부 API 미사용)을 설계서 6장과 이 파일에 기록. 로컬 GPU 확인(RTX 3060 Ti, 8GB, `nvidia-smi`).
- 바꾼 파일: `docs/design.md`, `SESSION.md`
- 검증: 문서 작업이라 실행 검증 없음.
- 다음에 할 일: P1 착수(과제 2·3: 규칙 기준선, 평가셋 v2, 채점기). 과제 11(운영 사양)·10(D6) 확인.
- 결정 필요: D6, 운영 서버 사양.

### 2026-12-07 · Claude · 보완·고도화 설계서 작성
- 한 일: 검토 결과를 6개 워크스트림(W1~W6)·단계별 게이트(P0~P5)·결정 6건(D1~D6)으로 정리.
- 바꾼 파일: `docs/design.md` (신규), `SESSION.md`
- 검증: 문서 작업이라 실행 검증 없음. 신뢰구간 수치(28건 약 ±11%p, 100건 약 ±6%p)는 이항분포 근사로 계산.
- 다음에 할 일: 사람이 D1·D2 확정 → P1(평가셋 v2·채점기·규칙 기준선) 착수.
- 결정 필요: 설계서 6장 D1~D6 (D3·D4는 승인 필수).

### 2026-12-07 · Claude · PoC 검토와 공유 문서 구성
- 한 일: PoC 문서·추론 서버·프론트 대상 해석 코드 검토, 입문 가이드와 공유 지침 작성.
- 바꾼 파일: `docs/guide-llm-beginners.md`, `AGENTS.md`, `SESSION.md` (신규)
- 검증: v3 학습셋과 test·validation 문장·그룹 중복 여부를 스크립트로 확인(중복 없음). 학습·서버·프론트 테스트는 실행하지 않음.
- 다음에 할 일: 열린 과제 1번 결정 후 2·3번 착수.
- 결정 필요: 과제 1(통과 기준), 5(서비스 경계), 9(소스 정본).
