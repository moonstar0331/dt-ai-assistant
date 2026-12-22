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

## 현재 상태 (2026-12-14 기준)
- 현재 지도 앱은 `/plan`을 호출한다. 로컬 Qwen3.5-4B가 명령을 계획하고 앱이 검증된 단계를 실행한다. 사용법 질문은 감수된 지식 카드 20장을 찾아 답한다. [실행과 코드 안내](README.md)
- E-25 지식 RAG는 사용자 브라우저 확인을 포함해 로컬 PoC 범위에서 완료했다. 미공개 질문으로 답변 품질을 재는 E-25.5는 보류 상태다. [완료 범위와 평가 기록](docs/knowledge-rag-plan.md)
- E-26 공원 데이터 설명은 플랫폼 개발 DDL과 코멘트를 수집해 정의를 확인한다. E-26.5 통계 URL을 설정하면 기존 API에서 권한이 있는 도시의 공원 통계 건수를 읽는다. [실행 설정](README.md#공원-통계-건수-조회까지-연결하기) · [구현 계획과 단계별 학습 내용](docs/schema-rag-semantic-layer-plan.md)
- 첫 대화에는 지도 질문과 현재 메뉴 권한에 따른 공원 필터 질문을 제안한다. 승인 관리자 계정은 관리 화면에서 추천 문구, 공원 ERD, 시멘틱 정의와 공원 통계 SQL 미리보기를 확인할 수 있다. [사용 방법](README.md#ai-assistant-추천-질문과-관리-화면)
- DB 직접 수집과 검색 색인 갱신, 시멘틱 정의, 추천·조회 검증의 구현 순서와 학습 범위를 E-35에 정리했다. [DB 연결형 구축·학습 가이드](docs/on-prem-data-agent-guide.html)
- E-35 PostgreSQL 연결 모드에서 하나의 활성 카탈로그를 스키마 RAG, 채팅 추천과 관리 화면의 ERD·시멘틱 정보에 공유한다. 로컬 AST 연결은 승인 목록 89개 중 60개를 수집했다. 실제 플랫폼 세션으로 공원 통계 값 대조가 남아 있다. [PostgreSQL 연결 설정](README.md#postgresql-연결로-스키마-수집하기-e-35)
- E-36은 공원·시설의 위치와 분포에 자산 분석, 건물 주변 일조에 일조 분석을 추천한다. 검증된 도메인과 현재 메뉴 권한이 맞으면 답변에 열기 버튼을 표시한다. [서비스 추천 안내](docs/on-prem-data-agent-guide.html#service-recommendations)
- RTX 3060 Ti 8GB의 로컬 개발 PoC다. 모델·가상환경은 `.ai-poc/`에 있다.
- 초기 Qwen3-0.6B LoRA 자료는 [데이터 안내](data/README.md), hybrid 기록은 [평가 안내](evaluation/README.md)에서 찾는다. [초기 모델 결과](docs/poc-result.md)의 T13 최종 평가는 미실행이다.

## 진행 중 (파일 잠금 대용)

- Codex · E-12 진단·E-13 준비 · `tools/finalist_map_assistant.py`, `evaluation/legacy-intent/dev-reports/e12-arabic-diagnosis.md`, `docs/plans.md`, `SESSION.md`

## 열린 과제 (2026-12-14 기준)

| 과제 | 상태 |
| --- | --- |
| E-26.5 플랫폼 데이터 대조 | 통계 조회 경로 구현과 모의 인증·통계 HTTP 통합 시험 완료. 실제 플랫폼 주소와 권한이 있는 로그인으로 자산 화면과 통계 건수를 대조해야 한다. |
| 서비스 패널 닫기 점검 | 서비스 닫기의 브라우저 확인과 아랍어 문구 검수 남음. |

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

### 2026-12-22 15:33 · Codex · E-38 MVP 보완·검증 계획서 작성
- 한 일: 기존 구현과 목표 구조의 차이, 재사용 API, 단계별 변경 범위, 프로젝트 권한·지도 ACK·AST 스키마 확인 및 인수 기준을 계획서로 작성했다. E-38 인덱스와 기존 구현 계획에서 연결했다.
- 바꾼 파일: `docs/e38-mvp-plan.md`, `docs/plans.md`, `docs/dt-ai-agent-implementation-plan.md`, `SESSION.md`.
- 검증: 새 문서의 로컬 링크 39개와 계획서에서 들어오는 링크 2개, `git diff --check`를 확인했다. 서버 테스트와 실제 계정·DB·브라우저 검증은 실행하지 않았다.
- 다음에 할 일: 승인 후 단계 1의 기존 테스트와 개발 평가 기준선을 확인한다.
- 결정 필요: 단계 1 착수 승인.

### 2026-12-22 15:14 · Codex · E-37 문서 Git 제외 해제와 중복 정리
- 한 일: `docs/`의 Git 제외를 해제했다. 입문 실습을 HTML 가이드에, E-32 조사 근거를 계획서에 통합했다. 중복 문서 두 개와 재생성 가능한 지식 카드 감수 목록을 삭제했다.
- 바꾼 파일: `.gitignore`, `README.md`, `AGENTS.md`, `SESSION.md`, `knowledge/README.md`, `docs/{plans.md,design.md,poc-result.md,knowledge-rag-plan.md,llm-agent-concepts.html}`. 삭제한 파일은 `docs/{guide-llm-beginners.md,semantic-layer-status.md}`, `knowledge/REVIEW.md`다.
- 검증: 원본 두 개와 `.ai-poc/archive/e37-doc-cleanup-20261222/` 사본의 SHA-256이 일치했다. Git에 추가 가능한 `docs/` 파일 15개와 감수 목록 제외 규칙을 확인했다. 지식 카드 테스트 6개와 안내 문서의 로컬 링크 130개를 확인했다. 보존용 `docs/archive.md`와 이전 작업 로그에는 당시의 문서 링크가 있다.
- 다음에 할 일: E-38 브라우저 확인 결과를 이어서 기록한다.
- 결정 필요: 없음.

### 2026-12-22 15:09 · Codex · 문서 정리 후보 조사
- 한 일: 현재 README·브라우저 확인 가이드·계획서와 이전 PoC 문서의 내용 및 참조를 대조했다. 지식 카드 감수 목록은 재생성할 수 있고, 초기 계획·결과와 E-32 조사 문서는 이력 보관 후보로 확인했다.
- 바꾼 파일: `SESSION.md`(이 작업 로그).
- 검증: `git ls-files`, `git check-ignore`, `rg`, `Test-Path`로 추적 여부와 문서 참조를 확인했다. 감수 목록을 메모리에서 재생성해 현재 내용과 일치함을 확인했다(카드 20장·감수 질문 0개). `docs/history/`는 현재 없으며 E-27 조사 문서 3개는 `.ai-poc/archive/e27-before-cleanup-20261214/`에 사본이 있다.
- 다음에 할 일: 문서를 정리할 때 기존 참조를 함께 갱신하고 Git 제외 문서는 보관 위치를 먼저 확인한다.
- 결정 필요: 삭제·이동 범위는 후보 조사 결과를 사용자가 검토한 뒤 정한다.

### 2026-12-22 · Claude · 브라우저 확인 R-2/R-3/R-4 보고 분석
- 사용자 보고: R-2 "실행할 지도 동작이 없습니다.", R-3·R-4 "이 질문에 답할 자료를 찾지 못했습니다."
- R-2: 코드 변경 없는 기존 동작. "보여줘"가 `MAP_COMMAND`에 걸려 지도 명령(`plan`)으로 분류되고, 서비스 카탈로그가 있으면 모델이 `no_action`을 낸다(서버와 같은 파이프라인·모델 서버로 재현). 지식 답변은 "알려줘"류 문장에서 나온다(`일조 분석은 뭘 알려줘?` 등 3문장 출처 `sunlight-analysis`로 확인). 가이드 R-2를 수정. README 129줄의 같은 예시 문장은 미수정(제안만).
- **R-3/R-4 원인 확정(관리 화면 확인)**: 활성 소스 `ksa-ast · PostgreSQL`(수집 15:02, 버전 5282289b2841)에서 "승인 범위에서 수집되지 않은 테이블 · 57". 승인 범위(`knowledge/schema/scope.json`)는 89개 테이블이고 수집은 32개. 미수집 57개는 모두 범위 안의 테이블이며 `asset-park` 10개·`asset-facility` 3개 전부 포함. 공원 데이터셋이 없어 스키마 답변 경로를 타지 못하고 카드 검색에서 `no_source`가 된다. 환경 문제로 보이며 코드 결함 아님. 이 테이블들이 DB에 없는지 수집 계정 권한 문제인지는 **미확인**(usecase 분리로 asset 테이블이 플랫폼 DB에 없을 가능성이 있으나 추정). 시설 집계·공원 주변 영역은 스키마 수집과 무관(통계 주소만 필요).
- R-3/R-4(분석 당시 가설): `no_source`는 `schema_answer`의 `schema_drift/unavailable`·`no_definition`, 또는 공원 데이터셋 없음으로 카드 검색에 빠졌을 때 나온다. 작업 트리가 깨끗하고 지식·스키마 코드는 이번 작업에서 바뀌지 않았으며, 기본 DDL 모드에서는 R-4가 정상 답변(공원 항목 설명)이다. 사용자 서버는 PostgreSQL 라이브 스키마를 쓰므로 그쪽 상태가 의심되나 **원인은 미확정**(비밀값을 읽지 않고는 라이브 스냅샷을 재현할 수 없음).

### 2026-12-22 · Claude · 브라우저 확인 가이드 문서 작성
- `docs/browser-check-guide.md` 신규(docs는 Git 제외 대상): 준비·확인 방법(Network의 `skill`·`trace`·`/agent/ack`)과 시나리오 표 R(회귀 6)·S(집계 8)·M(지자체별 3)·F(후속 7)·G(공원 주변 영역 11)·X(오인식 방지 4)·E(설정·오류 3), 알려진 한계, 서버 검증과 브라우저 전용 확인의 구분.
- 기대 문구는 코드의 실제 문자열 기준. 미검증으로 표시: X-3(사용법 질문 오인식 여부), 지형 위 폴리곤 밀착, 오류 시 채팅 문구.

### 2026-12-22 · Claude · README.md 갱신 (P1~P6 구조 반영)
- 반영: 주요 기능 표(시설 집계·지자체별·후속 질문·공원 주변 영역), 아키텍처·구성요소·폴더 구조(agent/runner·skills·router·results·workflows, agent-skills, tools/asset·contracts), 새 절 "Agent 실행과 Skill"·"시설 집계와 공원 주변 영역", API 표(`/agent/run`·`/agent/ack`), 자산 통계 연결 절(loopback 포트 예외, 미설정 시 동작), 환경 변수 설명, 문제 해결 5행, 설계 결정 3항.
- 코드와 대조한 값: 한도(단계 6·도구 4·30초), 결과 저장소(30분·200·사용자당 20·64KB), ACK 기록(10분), Skill별 허용 도구(manifest), 프록시 허용 경로. 기존 서술(모델·GPU·DB 수집·평가)은 바꾸지 않았다.
- 미확인: 집계·주변 영역 실패 시 채팅 화면에 보이는 문구(상태 코드로만 서술), README의 링크 대상 존재 여부 전수 점검은 하지 않음(새 링크는 기존 파일만 사용).

### 2026-12-22 · Claude · E-38 P6 단계 2(B안) · 공원 이름(아랍어)으로 주변 영역 표시
- 결정(사용자): 공원 지정은 B(아랍어 이름 검색). 요청 예: "메디나 حديقة إدمان 주변 영역 보여줘".
- dt-ai-assistant: `app/tools/asset.py`에 `search_parks`(`POST /api/asset/list`, 도시별 `unqId`·이름·분류만 30분 메모리 캐시, 아랍어 접힘 매칭)·`park_buffer`(`GET /api/asset/buffer`, 다각형 검증) 추가, `app/agent/workflows/asset_park_area.py` 신규, `router.py`에 `park_area_request`/`run_park_area`, `routes.py` 분기, `contracts.py`에 데이터 도구 2개와 서버가 만드는 UI 단계 `map.showGeoJson`(features.json 밖 — planner가 인자를 못 채움), `asset-analysis` manifest·SKILL.md 갱신.
- front-map: `assistantMapTools.ts`에 `map.showGeoJson`(geoJsonManager 호출, 한 번에 한 결과로 교체) + ko/en/ar 문구.
- 응답: 한 곳 일치 → `actions[{kind:"plan", steps:[map.showGeoJson]}]`(문구는 "준비했습니다", 완료는 ACK). 이름 없음·도시 없음·0건·여러 건·버퍼 없음은 사실대로 안내. 반경은 자산 서비스가 분류별 고정(800m, 분류 4는 300m)이며 바꿀 수 없다고 명시.
- **정정**: 앞서 "이름 없는 공원 9건"은 공백 이름을 값으로 센 오류. 실데이터(메디나 2,459곳): 이름 있는 공원 176곳(7%), 고유 이름 136곳, 영어 이름 39곳. 이름으로 찾을 수 있는 범위가 매우 좁다.
- 검증(실행한 것): 가짜 자산 서비스로 정확·악센트 변형·"حديقة" 생략·영어 문장·선택 도시·권한 밖(403)·이름 없음·도시 없음/둘·0건·모호(중복)·버퍼 `{}`·잘못된 지오메트리(503)·분류 4 반경 300m·캐시(목록 1회)·쿠키 전달·회귀(레이어·집계·후속·공원 개수·학교 주변·공원 레이어) 확인, 실제 9090 백엔드로 `search_parks`·`park_buffer` 호출 확인(첫 호출 0.49초, 이후 캐시). `unittest` 90개 통과. 프론트 `tsc`·`eslint` 새 코드 오류 없음(기존 `BasemapProvider.ts(24)` 오류 유지).
- 미확인: 브라우저 실제 표시·카메라 이동, `map.showGeoJson` 실행기 단독 실행(Node 로더가 모듈 체인을 못 읽음), 코드 리뷰 서브에이전트, 통계 URL 설정 후 실서버 end-to-end(주소는 `.env.local` 사용자 설정).

### 2026-12-22 · Claude · E-38 P6 단계 1 · map-sdk 공통 GeoJSON 표시 도구(`geoJsonManager`)
- 결정(사용자): P6를 "map-sdk에 지도 GeoJSON 그리기 공통 도구 + 어시스턴트 연결" 2단계로 진행. 이번은 단계 1(SDK만). 어시스턴트 연결(단계 2)·공원 `unqId` 확보 방법은 미착수.
- 변경(`KSA-MFA/ksa-platform-front-map/map-sdk/src`): `managers/GeoJsonManager.ts` 신규(`show/remove/clear/dispose`), `index.ts` export 추가(추가형), `BottomControl.tsx`의 맵 세션 초기화에 `geoJsonManager.clear()` 추가.
- 설계: Polygon/MultiPolygon(Feature·FeatureCollection 포함)만 허용, 스타일 고정(`properties` 무시), 폴리곤 500·좌표 50,000 상한, 좌표 범위 검증, 전부 검증 후 추가(부분 표시 없음), 지면 밀착(채움 + 지면 폴리라인 외곽선). `EntityManager`가 폴리곤을 의도적으로 제외한 주석 때문에 별도 매니저로 둠.
- 검증: 가짜 뷰어로 5개 시나리오 통과(채움·외곽선, 구멍·MultiPolygon·Feature, 같은 id 교체·owner 정리, 잘못된/초과 입력 15종 거부 후 기존 결과 유지, 뷰어 없음). 임시 테스트는 삭제. `tsc`·`eslint`에서 새 파일 오류 없음. 기존 오류 2건(`BasemapProvider.ts(24)` 타입, `BottomControl.tsx:30` any)은 변경 이전에도 존재(stash로 확인)해 손대지 않음 → `pnpm build`는 기존 오류로 통과하지 못함.
- 단계 2 사전 확인(실호출): `/api/asset/list`·`/api/asset/buffer` 응답 형식 확인, 상세는 계획서 P6 블록. 핵심: 공원 이름이 아랍어 위주라 이름으로 공원을 지정하기 어렵고 `unqId` 확보 경로(지도 선택 등)가 설계 쟁점.
- 미확인: 실제 Cesium 화면에서의 렌더(지형·3D Tiles 위 밀착, 카메라 이동), 코드 리뷰 서브에이전트 미실행.

### 2026-12-22 · Claude · 로컬 통계 주소 출처 검사 완화 (loopback 한정)
- 증상: 로컬에서 인증(`localhost:8000`)과 자산 백엔드(`localhost:9090`) 포트가 달라 `--asset-stats-url` 시작 검사가 실패.
- 변경: `app/tools/park_statistics.py` — 인증·통계 주소가 둘 다 `localhost`/`127.0.0.1`/`::1`이고 스킴이 같으면 포트 차이 허용. 원격·운영은 기존대로 같은 출처만. 쿼리·사용자 정보·`/api/asset/statistics` 경로 검사는 그대로.
- 테스트: 이전 동작(loopback 포트 차이 거부)을 고정하던 `test_park_statistics_cannot_use_a_different_origin`을 비 loopback 거부 + loopback 허용으로 수정(의도적 변경).
- 검증: 허용 2·거부 7(스킴 다름, 외부 호스트, 쿼리, 경로, 사용자 정보, 인증 주소 외부·스킴 다름) 스크립트 확인, 원격 동일 출처 유지.

### 2026-12-22 · Claude · E-38 P6 사전 조사 · `/api/asset/buffer` 가 반경 분석 API 가 아님
- 계획서 P6의 전제(반경 분석 연동)를 소스로 확인: `buffer`는 공원 1건의 고정 반경(800m/300m) 버퍼 GeoJSON만 반환한다. 반경 입력·시설 수 집계 없음. 상세는 `docs/dt-ai-agent-implementation-plan.md` P6 블록.
- 코드 변경 없음. 범위(A 지도 표시만 / B 신규 API 요청 / C 미지원 안내만) 결정 대기.
### 2026-12-22 · Claude · E-38 P5 후속 · 집계 경로가 켜지지 않던 문제 수정
- 증상(사용자 브라우저 확인): "메디나 시설 유형별로 집계해 줘"에 "어느 도시를 선택할까요?"가 반복된다(`/agent/run` 호출은 됨).
- 원인 후보와 수정: 집계·후속·지자체별 경로의 활성 조건이 공원 통계 전용 조건(`statistics_ready`: 매퍼 SQL 검증·조인 카탈로그)에 묶여 있어, 그 검증이 꺼진 환경에서는 조용히 기존 planner로 빠졌다. 활성 조건을 통계 URL 설정(`asset_tools`)·결과 저장소·memberId로만 바꿨다(`app/api/routes.py`). 공원 개수 질문의 기존 조건은 그대로다.
- 추가 증상: 재시작(09:40, 수정 이후) 후에도 `/agent/run`이 `skill: map-control`, `ask_user`를 반환. 서버 명령줄에는 `--auth-url`만 보였다(통계 주소는 `.env.local`/환경변수일 수 있어 읽지 않고는 단정 불가). 집계 요청을 인식하고도 조용히 planner로 넘기는 동작이 진단을 어렵게 해서, 인식했는데 집계를 쓸 수 없으면 `asset_not_configured` 안내를 직접 답하도록 바꿨고(`run_unavailable`), 시작 시 `Facility statistics ... on/OFF`를 출력한다. 가짜 서버(`asset_tools=None`)에서 안내 응답과 지도 명령 불변을 확인했다.
- 검증(실행한 것만): live schema 상태에서 `statistics_enabled=False`·조인 없음인 서버를 재현해 집계(학교 15·병원 3·공원 7·모스크 20)·지자체별·후속이 동작하고 공원 개수 질문은 기존대로 `data-info`로 가는 것을 확인했다. `unittest` 90개 통과. **이 조건이 사용자 환경의 실제 원인이었는지는 확인하지 못했다**(서버 설정 파일은 읽지 않음). 어시스턴트 서버를 재시작해야 반영된다.
### 2026-12-22 · Claude · E-38 P5 · 제한 조회 확장(승인된 템플릿) + Text-to-SQL 결정안
- 한 일: 승인된 파라미터 템플릿 `by_municipality`(도시·시설 유형 하나·상위 N≤20)를 `query_assets`로 추가했다. 기존 `/api/asset/statistics` 응답만 쓰므로 새 의존성·DB 직접 접근이 없고, 템플릿 밖 이름·파라미터·범위는 `invalid_input`으로 거부한다. "메디나 학교를 지자체별로 집계해 줘"가 표(상위 10)를 돌려주고 결과(`resultId`, 전 유형 합계 포함)는 후속 질문("그중 병원만 표시")에 그대로 쓰인다. 자유 형식 Text-to-SQL은 구현하지 않고 선택지·장단점·권장안·결정 항목을 계획서 P5에 적었다(의존성 추가 없음).
- 바꾼 파일(dt-ai-assistant): `app/tools/asset.py`(`query_assets`, 행 조회 분리 — `aggregate_assets` 동작 불변), `app/agent/workflows/asset_query.py`(신규), `app/agent/router.py`(`query_request`, `run_query`, 집계어 단어 경계), `app/api/routes.py`, `app/tools/contracts.py`, `agent-skills/asset-analysis/*`. 프론트: `assistantRun.ts`(행 상한 20), `AssistantAssetTable.tsx`(행 key). 문서: 계획서, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): `unittest` 90개 통과, `check_registry` 통과. 가짜 통계 서버로 정상(정렬·미지정 지자체·상위 10 절단 경고)·영어·권한 밖 도시 403·도시 없음·API 500(503)·지자체 이름 쌍 기준 합산(서로 다른 지자체가 합쳐지지 않음)·64자 라벨 절단, 템플릿 검증 6종(미지원 템플릿·limit 없음/21/bool·인젝션 문자열·추가 키) 거부, 후속 질문 연동을 확인했다. 요청 인식 3종(집계·후속·지자체별)은 dev 30+회귀 61건에서 0건 적중, "지자체별 학교 보여줘" 같은 표시 동사만 있는 문장은 기존 planner로 간다. 프론트 변경 파일 eslint 통과. 코드 리뷰 지적(라벨 길이 불일치·이름 병합·`row.get`·표시 동사 탈취·단어 경계)을 반영했다.
- 실행하지 않은 것: 실제 자산 API 호출(`municipality1/2`가 어떤 이름인지 미확인), 브라우저 동작(사용자가 P5 완료 후 확인 예정), 프론트 `vite build`, 새 단위 테스트 파일.
- 알려진 한계: 같은 이름의 서로 다른 지자체 쌍은 표에서 같은 라벨의 별도 행으로 나온다. 아랍어 질문은 집계어("إحصاء")가 있어야 인식한다.
- 다음에 할 일: 사용자 브라우저 확인 → Text-to-SQL 결정(①실행 여부 ②sqlglot 의존성 ③읽기 전용 DB 계정·뷰 ④평가셋) → P6(공간·분석)/P7(평가·Local-only 점검).
- 결정 필요: Text-to-SQL 선택지(계획서 P5), P1~P5 단위 테스트 작성 여부.
### 2026-12-22 · Claude · E-38 P4 · Map Context·후속 질문·지도 Action·ACK
- 한 일: 표 다음 "그중 학교만 표시해 줘"를 처리한다. `/agent/run`이 `mapContext{revision, previousResultId}`를 검증하고, 저장 결과의 도시로 `service.open → asset.selectCity → asset.setFacilityType` 단계를 `actions`로 돌려준다(이미 열려 있으면 생략, revision이 다르면 통계 재조회, 이전 결과 없음·만료·0건·자산 서비스 없음은 안내). 브라우저가 단계를 실행하고 `POST /agent/ack`로 ok/failed/cancelled를 보낸다. 서버 문구는 "준비했습니다"까지만이다. 게이트웨이 route 확인을 위해 사용자 승인에 따라 `dt-back-gateway.yaml`을 `assistant` 검색으로만 열람했고(내용 출력 없음) map-assistant 경로가 없음을 확인했다.
- 바꾼 파일(dt-ai-assistant): `app/agent/workflows/asset_followup.py`(신규), `runner.py`(`map_context`, `run_id`), `results.py`(`ActionLedger`), `router.py`(`followup_request`, `run_followup`), `app/api/routes.py`(`/agent/ack`, 후속 분기), `app/main.py`, `agent-skills/asset-analysis/*`(허용 도구에 map 단계 3개 추가). 프론트(front-map): `vite.config.ts`(dev 프록시 허용 목록에 `agent/run|agent/ack`), `services/mapAssistant.ts`(mapContext, `/plan` 대체 시 제거, ACK), `AssistantChat.tsx`·`assistantRun.ts`(후속 단계 실행·ACK). 문서: `docs/plans.md`, 계획서, `SESSION.md`.
- 검증(실행한 것만): `unittest` 90개 통과. 가짜 통계 서버로 집계(revision 저장), 후속(3단계, API 호출 0회, 열려 있으면 1단계), 영어 후속, revision 불일치 재조회(새 resultId), 0건, 이전 결과 없음·없는 id·타 사용자 id·자산 서비스 없음 안내, 지칭 없는 문장은 map-control, mapContext 오류 400, `/plan`은 mapContext 거부 유지, ACK(성공·중복 409·타 사용자·잘못된 action·run 404, 잘못된 status·추가 키 400), `ActionLedger` TTL·사용자당 상한을 확인했다. 요청 인식(집계·후속)은 dev 30+회귀 61건 모두 0건 적중. 프론트는 eslint 통과, `tsc --noEmit` 변경 파일 오류 없음, `parseAssetRun`(actions 포함) 경계값을 Node로 확인했다.
- 실행하지 않은 것: 브라우저에서 실제 지도 단계 실행과 ACK(프론트 `vite build`·화면 확인 포함), 실제 자산 API·모델 재측정, 새 단위 테스트 파일.
- 알려진 한계: `revision`은 어시스턴트가 적용한 변경만 센다. ACK는 기록만 한다. 채팅 패널을 닫을 때 미리보기 ACK는 보내지만 컴포넌트가 언마운트되는 경우는 처리하지 않았다. 후속 단계에는 planner 상세 검증을 적용하지 않았고 manifest `limits`는 선언일 뿐이다. 운영에는 어시스턴트 게이트웨이 경로가 없다(로컬 vite 프록시 전용).
- 다음에 할 일: P5(제한 조회 확장; Text-to-SQL 의존성은 이 시점에 결정) 승인 후 착수. 브라우저 확인은 사용자 환경에서 필요.
- 결정 필요: P5 착수 승인과 범위, P1~P4 단위 테스트 작성 여부, 브라우저 동작 확인.
### 2026-12-22 · Claude · E-38 P3 · 자산 데이터 Skill(시설 유형별 집계)
- 한 일: "도시 하나의 시설 유형별 집계" 요청을 `/agent/run`이 처리한다. `aggregate_assets`가 사용자 JWT로 기존 `/api/asset/statistics`를 호출해 유형별 `cnt`를 합산하고, 표·차트용 데이터와 `resultId`(메모리 TTL 저장소, 사용자·도시 바인딩)를 반환한다. 모델은 쓰지 않아 숫자는 API 응답에서만 나온다. 프론트 채팅에 표(비례 막대) 렌더와 `forbidden` 문구를 추가했다.
- 바꾼 파일(dt-ai-assistant): `app/tools/asset.py`·`app/agent/results.py`·`app/agent/workflows/asset_aggregate.py`·`agent-skills/asset-analysis/*`(신규), `app/agent/router.py`·`runner.py`·`skills.py`, `app/api/routes.py`(`Cities`가 memberId 보관, asset 분기), `app/main.py`, `app/tools/contracts.py`. 프론트(`KSA-MFA/ksa-platform-front-map/map-sdk/src`): `assistantRun.ts`·`AssistantAssetTable.tsx`(신규), `AssistantChat.tsx`·`.css`, `services/mapAssistant.ts`, `i18n/messages.ts`. 문서: `docs/plans.md`, 계획서, `SESSION.md`.
- 검증(실행한 것만): `unittest` 90개 통과(한 번 1건 오류가 났으나 재현되지 않았고 원인은 확인하지 못함), `check_registry` 통과. 가짜 자산 통계 서버로 정상(학교 15=10+5, 병원 3, 공원 7, 모스크 20, 알 수 없는 유형 제외 경고)·영어·아랍어·도시 없음/둘·selectedCity 사용·권한 밖 도시 403·API 500(503, 복구 가능)·잘못된 cnt(503)·빈 결과·공원 개수 질문은 data-info·지도 명령은 map-control·긴 입력 400, `ResultStore`의 사용자·도시 바인딩·TTL·개수·크기 상한을 확인했다. 요청 인식은 dev 30 + 회귀 61건 모두 asset로 가지 않고(0건), 리뷰가 지적한 가로채기 문장 9개(레이어·메뉴·테이블 '유형별' 등)도 모두 제외된다. 프론트는 변경 파일 eslint 통과, `tsc --noEmit`에서 변경 파일 오류 없음(기존 Cesium 타입 오류 3건은 이번 변경과 무관), `parseAssetRun` 경계값을 Node로 확인했다.
- 실행하지 않은 것: 실제 자산 API·게이트웨이 경유 호출, 실제 모델 재측정(asset 경로는 모델을 쓰지 않으며 인식 정규식이 기존 91개 입력에 닿지 않음을 확인), 프론트 `vite build`와 브라우저 동작, 새 단위 테스트 파일.
- 알려진 한계: `search_assets`·`/api/asset/list` 미구현(필드 투영 확인 필요). 질문형 문장("…건수 알려줘")은 기존 knowledge 경로. 게이트웨이에 `agent/run` 경로가 있는지 미확인(없으면 프론트가 `/plan`으로 대체). asset 경로도 추론 슬롯을 공유한다. 계획 공원 포함 여부 등 `/statistics` 집계 기준은 기존 안내 문구를 그대로 썼다.
- 다음에 할 일: P4(mapContext·후속 질문 "그중 학교만 표시"·`/agent/ack`) 승인 후 착수.
- 결정 필요: P4 착수 승인, P1~P3 단위 테스트 작성 여부, 게이트웨이 `agent/run` 경로 확인 방법.
### 2026-12-22 · Claude · E-38 P2 · Skill / Tool Registry
- 한 일: 기존 4개 답변 경로를 Skill 3종(map-control·platform-guide·data-info)으로 선언하고 `SkillRegistry`(엄격한 manifest 검증), Tool 계약(`features.json` ui 33개 + 서버 도구 3개), route→Skill 매핑(`observe`로 실제 탄 route 수신)을 추가했다. `/agent/run` 응답이 실제 Skill 이름을 싣고, Skill 밖 도구는 `forbidden`(403)으로 막는다(`ctx.call_tool`, 응답 steps 검사).
- 바꾼 파일: `agent-skills/*`(신규 6개), `app/agent/skills.py`·`router.py`·`app/tools/contracts.py`(신규), `app/agent/runner.py`(`set_skill`/`call_tool`/`forbidden`), `app/api/routes.py`·`app/main.py`(주입), `docs/plans.md`, `docs/dt-ai-agent-implementation-plan.md`, `SESSION.md`.
- 검증(실행한 것만): `unittest` 90개 통과, `check_registry` 통과. 로컬 Qwen3.5-4B로 `/agent/run` 경유 dev 30·회귀 61건을 재측정해 P0 기준선과 status·decision·route·인용·steps가 전부 동일(차이 0건; 회귀 61건 중 58건 map-control, 502 세 건은 기준선과 같고 Skill 미결정). 스크래치로 manifest 거부(미등록 Tool·중복 route·추가 키·한도 초과·잘못된 종류·이름 불일치), Skill 밖 step(403), `call_tool` 차단을 확인했다. dev 30건의 Skill 이름은 응답에서 기록하지 않았다(route 분포만 확인). 실제 인증·자산 API, 프론트는 실행하지 않았다. 새 단위 테스트 파일은 만들지 않았다.
- 알려진 한계: Skill 사전 선택·`ask_user` 모호성은 P3. Skill `limits`는 아직 Runner에 적용하지 않는다. P1 스크래치 스크립트는 `/agent/run`이 이제 `skills`·`route_recorder` 없이는 404라 더 이상 그대로 돌지 않는다.
- 다음에 할 일: P3(자산 데이터 Skill) 승인 후 착수. 착수 전 `services/mapAssistant.ts`·`assistantPlanDeps.ts`를 읽는다.
- 결정 필요: P3 착수 승인, P1·P2 단위 테스트 작성 여부.
### 2026-12-22 · Claude · E-38 P1 · Agent Core 최소 구현
- 한 일: `AgentRunner`(RunState, 단계 6·도구 4·30초 한도, 협조적 취소, 문장 없는 trace)와 `ModelGateway` 프로토콜을 추가하고, `POST /agent/run`이 기존 `/plan` 흐름을 한 단계로 호출하는 pass-through로 동작하게 했다. 본문은 `/plan` 본문 + 선택 `conversationId`이고 `mapContext`는 P4 전까지 거부한다. `/plan` 코드 경로는 그대로다.
- 바꾼 파일: `app/agent/runner.py`(신규), `app/llm/gateway.py`(신규), `app/api/routes.py`(`/agent/run`·오류 상태 매핑 추가), `app/main.py`(`AgentRunner` 주입), `docs/plans.md`, `docs/dt-ai-agent-implementation-plan.md`, `SESSION.md`.
- 검증(실행한 것만): `.ai-poc\llm-venv` 인터프리터로 `unittest` 90개 통과. 스크래치 스크립트로 가짜 plan을 붙인 서버에서 정상(200)·`invalid_input`(400)·`invalid_reply`(502)·`unavailable`(503)·`timeout`(504)·예기치 않은 예외(503)·잘못된 `conversationId`(400)·`/plan` 불변 응답, 취소(`CANCELED`, 이후 단계 미실행)·단계 한도·도구 호출 한도·deadline 초과를 확인했다. 실제 모델(llama-server)과 실제 인증·자산 API, 평가셋 라우팅 재측정, 프론트는 실행하지 않았다. 새 단위 테스트 파일은 만들지 않았다(승인 후 작성 규칙).
- 알려진 한계: 총 시간 제한은 단계 사이에서만 검사한다(단일 단계는 기존 8초 모델 타임아웃). 입력 검증 실패도 `executed: true`로 표시된다(단계 안에서 검증하기 때문).
- 다음에 할 일: P2(Skill/Tool Registry) 승인 후 착수. 필요하면 P1 단위 테스트 작성 승인.
- 결정 필요: P2 착수 승인, P1 단위 테스트 작성 여부.
### 2026-12-21 · Claude · E-38 P0 · DT AI Agent 확장 결정·확인·기준선
- 한 일: 설계·계획서를 작성하고 결정 D-1~D-7(메모리 TTL 결과 저장, Redis/Valkey는 후속 P8)을 기록했다. 자산 API(`/statistics`, `/list`, `/buffer`) 스키마와 채팅 UI 구조를 읽어 확인했고, 개발 입력으로 현재 동작 기준선을 측정했다. 계획서에 P0 결과(`/list` 필드 투영, 표 렌더링 신규, 후속 질문은 기존 단계 재사용)를 반영했다.
- 바꾼 파일: `docs/dt-ai-agent-implementation-plan.md`(신규), `docs/e38-p0-baseline.md`(신규), `docs/e38-p0-baseline-rows.json`(신규), `docs/plans.md`(E-38 항목), `SESSION.md`. 코드·설정·프론트는 수정하지 않았다.
- 검증(실행한 것만): `unittest` 90개 통과, 카드 20장 검사·레지스트리 33개 검사·P4 잠금 해시 일치. 로컬 Qwen3.5-4B로 개발 질문 30건·계획 회귀 61건 측정(분기 오판 0/30, 정답 인용 13/16, 지식 답변 P50 1.5초·P95 2.2초, 계획 P95 2.0초, 회귀 중 502 세 건은 직전 보고서와 동일). 실제 자산 API·PostgreSQL 호출, 잠긴 최종 평가셋 사용, 프론트 빌드는 실행하지 않았다.
- 다음에 할 일: P1(Agent Core 최소 구현) 승인 후 착수. 착수 전 `services/mapAssistant.ts`와 `assistantPlanDeps.ts`를 확인한다.
- 결정 필요: P1 착수 승인. P5의 Text-to-SQL 의존성은 P4 이후 질의.

### 2026-12-15 14:41 · Codex · E-37 후속 · Cortex 순서로 README 재구성
- 한 일: Cortex README의 주요 절 순서를 적용하고, 현재 지도 Assistant의 Windows 실행 방법, 아키텍처, 동작 원리, API, DB, 환경 설정과 운영 정보를 한국어로 정리했다.
- 바꾼 파일: `README.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): 로컬 링크 35개와 기존 유입 앵커 6개를 확인했다. 소스에서 API 4개와 환경 변수 13개를 대조했다. `python -m app.main --help`와 `git diff --check`가 통과했다.
- 다음에 할 일: 없음.
- 결정 필요: 없음.

### 2026-12-15 14:35 · Codex · E-37 후속 · 실행 코드와 평가 폴더 재배치
- 한 일: `app/`을 HTTP API, 에이전트, LLM, 검색, 데이터 연결, 도구와 프롬프트로 나눴다. 서버가 쓰는 검색과 프롬프트를 실험 CLI에서 분리했다. 테스트를 `tests/`에 모았고 지식·P4·이전 의도 평가 자료 76개를 `evaluation/`의 세 폴더로 옮겼다. 서버 실행 경로와 평가 잠금 해시를 보존했다.
- 바꾼 파일: `app/`, `tools/`, `tests/`, `registry/` 코드 위치, `evaluation/`, 데이터 매니페스트의 경로, `README.md`, `AGENTS.md`, 도구·평가 안내, 관련 HTML 및 작업 문서.
- 검증(실행한 것만): Python 시험 90개, 카드 20장, 레지스트리 33개, 두 서버 진입점과 개발 CLI, P4 개발 24그룹·v2 개발 102행, 잠긴 v2·P4 해시 4개, HTML 로컬 참조 80개 통과. 서버 플래너·색인·스키마 초기화에서 평가·훈련 파일과 개발 CLI를 읽지 않았다. 구형 Node 실행기 검사는 변경 전 코드와 동일한 9건이 실패했다.
- 다음에 할 일: 없음. 이번에는 실제 LLM·PostgreSQL 호출과 잠긴 최종 평가 실행을 생략했다.
- 결정 필요: 없음.

### 2026-12-15 14:10 · Codex · E-37 실행 자료와 이전 PoC 정리
- 한 일: v1 데이터 11개를 `data/archive/v1/`에 옮겼다. 시멘틱 초안 생성기와 번역 자료는 `tools/authoring/`, 지식 검색·답변 평가는 `tools/evaluation/`에 모았다. 이전 평가 도구 초안과 로컬 작업물 5개를 각각 `docs/history/`와 `.ai-poc/archive/`로 옮겼다. 현행 서버 진입점과 v2·P4 경로를 유지했다.
- 바꾼 파일: 위 이동 대상, v1 학습·평가 CLI의 기본 경로, 지식 평가를 가져오는 시험, `README.md`, `AGENTS.md`, 데이터·도구·지식 안내, 관련 로컬 문서와 `SESSION.md`.
- 검증(실행한 것만): Python 시험 90개, 카드 20개·레지스트리 33개 검사, 이동한 CLI 3개의 도움말, v1 기본 입력을 사용하는 규칙 기준선, v1 해시 11개와 링크 12개, P4 평가셋 잠금 해시, 기본 플래너·색인·스키마 초기화 통과. 실제 LLM·PostgreSQL 호출과 잠긴 최종 평가는 실행하지 않았다.
- 다음에 할 일: 없음. 수정 금지 기록의 예전 경로에 해당하는 새 위치는 `data/README.md`에 정리했다.
- 결정 필요: 없음.

### 2026-12-15 14:00 · Codex · 현재 실행 파일과 평가 자료 확인
- 한 일: 지도 서버 진입점과 플래너, 지식 카드, 스키마 관련 파일의 참조를 확인했다. 평가·실험과 실행 단계에서 함께 사용하는 코드도 확인했다.
- 바꾼 파일: `SESSION.md`.
- 검증(실행한 것만): 로컬 Python에서 플래너, 지식 인덱스, 기본 스키마를 초기화하고 파일 열기를 기록했다. `data/` 읽기 없이 지식 파일, `registry/features.json`, 플래너 프롬프트 JSON 3개를 읽었다. 실모델 호출과 PostgreSQL 연결은 실행하지 않았다.
- 다음에 할 일: 파일 정리를 시작할 때 공용 모듈의 참조와 평가 데이터 경로를 먼저 확인한다.
- 결정 필요: 없음.

### 2026-12-14 17:02 · Codex · E-36 추천 서비스 키보드 실행
- 한 일: 빈 입력창에 초점이 있을 때 새 서비스 추천 버튼에 초점을 이동한다. Enter·Space로 열고 Esc로 입력창에 돌아간다. 초안과 조합 입력을 유지하며 반복 키 입력으로 서비스를 열지 않는다.
- 바꾼 파일: 지도 앱 `AssistantChat.tsx`, `README.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): Chromium에서 Shadow Analysis 추천 초점, 키 반복, Enter·Space·Esc, 입력 유지, 권한 재검증, 기존 실행 미리보기를 확인했다. Node 시험 12개, 변경 TSX ESLint, Vite 번들이 통과했다. 전체 `pnpm build`는 기존 `BasemapProvider.ts`의 타입 오류로 중단됐다.
- 다음에 할 일: 없음.
- 결정 필요: 없음.

### 2026-12-14 16:56 · Codex · E-36 시멘틱 질문의 서비스 추천
- 한 일: 활성 카탈로그의 검증된 도메인과 질문 목적을 현재 권한 메뉴에 대조해 자산 분석과 일조 분석을 추천한다. 감수한 카드의 안내와 기존 열기 버튼 경로를 연결했다. 로컬 8012에 중복 실행된 동일 Assistant를 확인해 한 인스턴스로 재기동했다.
- 바꾼 파일: `tools/knowledge_answer.py`, `tools/schema_knowledge.py`, 기존 지식 답변 시험, `README.md`, 안내 HTML 3개, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): Python 90개와 지도 Node 12개 통과. 실제 AST 스키마와 시험용 메뉴 목록을 대조해 세 도메인의 추천을 확인했다. Chromium 테스트에서 예상 메뉴의 열기 버튼과 클릭 시에만 호출되는 동작을 확인했다. HTML 3개와 로컬 링크 대상 37개 재검사. 현재 8012 단일 리스너와 AST 수집 60개가 `ready`인 것을 확인했다.
- 다음에 할 일: 다른 도메인에 확대할 때는 실제 서비스와 대응하는 감수 자료, 질문 목적을 확인한다.
- 결정 필요: 없음.

### 2026-12-14 16:33 · Codex · E-35 아키텍처와 학습 HTML 최신화
- 한 일: 세 HTML을 PostgreSQL 직접 수집, 로컬 환경 파일 설정, 권한에 따른 추천·관리자 재수집, AST 확인 범위에 맞췄다. 사용자 후속 질문에 따라 기존 지식 카드의 서비스 열기와 시멘틱 도메인에서 확장할 서비스 추천을 함께 설명했다.
- 바꾼 파일: `docs/map-assistant-architecture.html`, `docs/llm-agent-concepts.html`, `docs/on-prem-data-agent-guide.html`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): 로컬 서버 헬스에서 AST 테이블 60개 수집 확인. Chromium에서 문서 3개, 로컬 링크 대상 37개, 1440·768·390·320px, 키보드, 추천 예시 전환과 인쇄 확인.
- 다음에 할 일: 시멘틱 답변에 서비스 추천을 연결할 때 도메인·목적별 규칙과 현재 메뉴 권한을 대조한다.
- 결정 필요: 없음.

### 2026-12-14 16:24 · Codex · E-35 스키마 수집 복구와 관리 화면 재수집
- 한 일: AST 연결의 실제 수집과 관리자 응답을 확인했다. 관리 화면의 PostgreSQL 버튼이 승인 관리자 세션에서 재수집하도록 연결하고, 실패 문구에 현재 소스를 반영했다. 로컬 Assistant를 재기동했다.
- 바꾼 파일: `tools/live_schema.py`, `tools/serve_map_assistant.py`, 기존 서버 시험, 지도 앱의 관리 화면과 번역, `README.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): Python 시험 88개, 변경 UI ESLint와 변경 내용 검사 통과. 실제 AST 연결의 관리 API 검증에서 테이블 60개·도메인 11개·추천 22개를 확인했다. 로컬 8012 헬스 응답은 수집 `ready`와 60개를 반환했고, 지도 Vite가 새 재수집 코드를 서빙했다.
- 다음에 할 일: 열린 관리 탭에서 새 응답을 확인한다. 실제 브라우저 세션 접근 호스트는 이번 작업에서 연결되지 않았다.
- 결정 필요: 없음.

### 2026-12-14 16:03 · Codex · E-35 서버의 .env.local 설정 지원
- 한 일: 서버 시작 시 프로젝트 루트의 `.env.local`에서 DB·인증·스키마·통계 설정을 읽도록 했다. 명령줄 인자와 프로세스 환경변수의 우선순위를 유지하고, 접속 값이 비어 있는 로컬 파일을 준비했다.
- 바꾼 파일: `tools/serve_map_assistant.py`, 기존 서버·지식 시험, `.env.example`, `README.md`, `docs/plans.md`.
- 검증(실행한 것만): Python 시험 88개 통과, `.env.local`의 Git 제외 확인, 명령줄 도움말과 변경 내용 검사.
- 다음에 할 일: 개발 DB와 인증 접속 정보가 정해지면 로컬 파일에 입력하고 서버를 다시 실행해 실제 연결을 확인한다.
- 결정 필요: 없음.

### 2026-12-14 15:10 · Codex · E-35 PostgreSQL 연결과 관리 화면의 소스별 ERD·시멘틱
- 한 일: 옵트인 Psycopg 수집기가 승인된 스키마의 테이블·뷰·컬럼·코멘트와 키를 읽어 검색과 관리 화면에 동일한 스냅샷을 제공한다. DB 연결별 시멘틱 초안, 검증된 지표와 추천 질문을 표시한다. 수집 오류 시 마지막 카탈로그를 관리자에게 표시하고 새 스키마 질의·추천을 중지한다.
- 바꾼 파일: `tools/postgres_schema.py`, `tools/live_schema.py`, 스코프·시멘틱·검색·서버·inspector 모듈과 기존 서버 시험, 선택 드라이버 명세, 지도 앱 관리 화면·챗·로컬 프록시, 실행·학습 문서.
- 검증(실행한 것만): Python 85개, 지도 Node 12개, 변경 UI ESLint 및 Vite 번들 통과. PGlite와 Psycopg로 두 소스, DDL 비교, DB 조회 권한, 스키마 변경과 장애 상태를 확인했다. Chromium에서 관리 화면의 ERD·시멘틱·미리보기 전환과 채팅의 추천·입력 반영을 확인했다. 전체 지도 `pnpm build`는 기존 `BasemapProvider.ts`의 타입 오류로 중단됐다.
- 다음에 할 일: 플랫폼 개발 DB 읽기 전용 연결과 통계 API가 실제로 가리키는 소스를 설정한 뒤, 기존 DDL과 자산 화면 결과를 대조한다.
- 결정 필요: 실제 개발 DB의 읽기 전용 연결 및 승인 테이블 범위.

### 2026-12-14 14:50 · Codex · E-35 PostgreSQL 연결형 구축 순서와 학습 가이드
- 한 일: 현재 DDL 기반 흐름을 일반적인 구축 순서와 대조했다. 연결 상태에 따라 달라지는 추천 예시, 구현 단계별 읽을 코드와 검증 기준을 독립 HTML로 정리했다. 기존 두 HTML의 이동 링크와 공원 도메인 정의 링크를 갱신했다.
- 바꾼 파일: `docs/on-prem-data-agent-guide.html`, `docs/llm-agent-concepts.html`, `docs/map-assistant-architecture.html`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): 개발 DDL과 11개 도메인·89개 데이터셋 대조, 인허가 질문과 메카 권한 범위에 따른 추천 확인, Python 단위 시험 84개 통과. Chromium에서 너비 5종, 로컬 링크 16개, 추천 전환, 키보드 탐색, 인쇄, 자바스크립트 없는 읽기를 확인했다.
- 다음에 할 일: PostgreSQL 카탈로그 직접 수집을 기존 DDL 카탈로그와 같은 구조로 연결하고 동일 스키마를 대조한다.
- 결정 필요: 개발 DB와 읽기 전용 역할, PostgreSQL Python 드라이버. Python 드라이버는 통합과 테스트가 쉬우며 의존성 추가가 필요하다. CLI 방식은 Python 의존성을 줄이지만 실행 파일 설치·버전·출력 형식을 관리해야 하며 현재 `psql`이 PATH에 없다.

### 2026-12-14 · Claude · E-34 DDL에서 얻는 테이블 행·고유 키 정의
- 한 일: DDL 기본 키·유니크 제약으로 테이블별·도메인별 "행과 고유 키" 정의를 시작 시 계산(`schema_definitions.py`), 공원 외 도메인과 테이블 지정 정의 질문(중복·집계 기준·고유 식별)에 답하도록 라우터·답변 경로 확장, 도메인별 중복 행 추천 질문 추가.
- 바꾼 파일: `tools/schema_definitions.py`(신규), `tools/schema_knowledge.py`, `tools/knowledge_answer.py`, `tools/assistant_inspector.py`, `docs/plans.md`
- 검증(실행한 것만): `unittest discover` 84 OK; 카드·레지스트리 검사 통과; 도메인 매칭 28·부정 12·테이블 지정·오선택 0; 모의 모델로 정의 답변·식별자 거부 확인
- 다음에 할 일: 서버 재시작 후 실제 Qwen으로 확인, 테이블별 별칭(가로등 등) 여부 결정
- 결정 필요: 없음
### 2026-12-14 · Claude · E-33 스키마 테이블·컬럼 단위 검색
- 한 일: `SchemaIndex`로 질문이 가리키는 테이블 선택(제목 그대로 → 드문 컬럼 라벨), 선택된 테이블의 전체 컬럼 라벨을 근거로 답변. 테이블 제목이 도메인 별칭보다 우선, 별칭 없이 제목만 나와도 도메인 라우팅. 실제 E5로 퍼지 검색을 측정했으나 오선택 때문에 채택하지 않음(계획서에 기록). E-33 계획서 작성.
- 바꾼 파일: `tools/schema_retrieval.py`(신규), `tools/schema_knowledge.py`, `tools/knowledge_answer.py`, `docs/plans.md`
- 검증(실행한 것만): `unittest discover` 84 OK; 카드·레지스트리 검사 통과; 테이블 지정 질문 평가(ko/en/ar)·도메인 질문 33건 오선택 0·모의 모델 경로 확인(임시 스크립트)
- 다음에 할 일: 서버 재시작 후 실제 Qwen으로 테이블 지정 질문 확인, 필요하면 DDL 기반 지표 정의
- 결정 필요: 표현이 다른 질문(가로등 등) 라우팅을 위해 테이블별 별칭을 둘지
### 2026-12-14 · Claude · 새 도메인 답변이 프런트 검증에서 거부되던 문제 수정
- 원인: E-32.3에서 도메인 제목에 `ar`를 넣은 뒤 `/plan` 응답의 `sources[].title`에 `ar`가 섞여 프런트 `parsePlanReply`(제목 키가 정확히 ko·en)가 응답을 버리고 "요청을 정확히 해석하지 못했습니다"를 표시함. 공원 질문도 같은 영향.
- 한 일: 근거 제목을 ko·en만 내보내도록 `source_title`로 제한(응답 계약 유지). 수량 안내 문구는 `ar` 제목을 별도로 사용.
- 바꾼 파일: `tools/schema_knowledge.py`, `tools/knowledge_answer.py`
- 검증(실행한 것만): `unittest discover` 84 OK; 모의 모델로 토지 이용·시설 수량·공원 항목/정의 응답의 sources 제목 키가 ko·en뿐임을 확인. 프런트 파서 자체는 실행하지 않고 키 조건만 대조.
- 다음에 할 일: 서버 재시작 후 실계정으로 확인
- 결정 필요: 없음

### 2026-12-14 · Claude · E-32.5 관리 화면 범위 구분 ERD와 도메인별 추천 질문
- 한 일: `/inspect`에 테이블별 도메인·도메인 목록·질문별 도메인 추가, 나머지 10개 도메인의 항목 질문 생성(라우터 판정 통과분만). 프런트 관리 화면에서 질문을 도메인별로 묶고 ERD에 범위 안/밖 구분·범위만 보기 추가. 시설·NCBM 별칭 보강.
- 바꾼 파일: `tools/assistant_inspector.py`, `knowledge/semantics/domains/{asset-facility,ncbm-statistics}.json`, `knowledge/semantics/translations/aliases.tsv`, `docs/plans.md`; front-map `AssistantErd.tsx`, `AssistantManagement.tsx`, `assistantErdLayout.ts`, `assistantManagementMessages.ts`, `AssistantChat.css`
- 검증(실행한 것만): 서버 `unittest discover` 84 OK, 카드·레지스트리 검사 통과; 프런트 `node --test` 12 pass, eslint 깨끗, `tsc -b`(기존 BasemapProvider 오류 외 없음); Edge+모의 응답으로 ko/ar 화면(테이블 143·범위 89, 체크박스 토글 시 89개·관계 8개, 질문 13개, 페이지 오류 0)
- 다음에 할 일: 실계정으로 새 탭 흐름 확인, 로컬 Qwen으로 새 도메인·아랍어 답변 품질 확인
- 결정 필요: 채팅 첫 화면 추천(assistantSuggestions.ts 하드코딩)도 시맨틱 레이어에서 만들지(공개 엔드포인트 필요)
### 2026-12-14 · Claude · E-32.4 라우터를 도메인 별칭 기반으로 전환
- 한 일: `SchemaKnowledge.match`로 도메인·종류 선택(공원 우선, 나머지는 최장 별칭). 새 도메인 항목 질문은 해당 도메인 근거 하나로 답하고 수량 질문은 모델 없이 조회 불가 안내. 아랍어 질문은 `ar` 근거 사용. 기존 시험의 학교 질문 기대값 수정.
- 바꾼 파일: `tools/schema_knowledge.py`, `tools/knowledge_answer.py`, `tools/semantic_layer.py`(도메인 제목 보관), `tools/test_knowledge_answer.py`(기대값 1건), `docs/plans.md`
- 검증(실행한 것만): `unittest discover` → 84 OK; 도메인 질문 28건 매칭·부정 12건 라우트 확인(임시 스크립트); 모의 모델로 수량/항목/식별자 거부 경로 확인; 카드·레지스트리 검사 통과
- 다음에 할 일: E-32.5 관리 화면(범위 구분 ERD, 도메인별 추천 질문)
- 결정 필요: 실제 로컬 Qwen으로 새 도메인·아랍어 답변 품질 확인 시점
### 2026-12-14 · Claude · E-32.3 설명 번역 채우기
- 한 일: 범위 안 89개 테이블·3,343개 컬럼의 한·영·아랍어 설명을 도메인 파일 11개에 채움. DDL 코멘트 236종 번역, 이름 단어 사전, 테이블 제목, 도메인 별칭 작성. `semantic_layer.localized`에 `ar`·`by` 허용. asset-park에 `ar` 추가, "개발 스키마" 문구 제거.
- 바꾼 파일: `tools/semantic_draft.py`(신규), `tools/semantic_layer.py`, `knowledge/semantics/translations/*`(신규), `knowledge/semantics/domains/*.json`(10개 신규, asset-park 수정), `docs/plans.md`
- 검증(실행한 것만): `semantic_layer.py` → 11개 도메인 verified; `unittest discover` → 84 OK; `build_knowledge_cards.py --check`, `check_registry.py` 통과
- 다음에 할 일: E-32.4 라우터를 도메인 별칭 기반으로 전환, 회귀 평가
- 결정 필요: 도메인 별칭 초안 확인, name-rule 번역 품질 수준 허용 여부

### 2026-12-14 · Claude · E-32.2 보강 층 일반화와 공원 이관
- 한 일: 도메인별 보강 파일 형식(`knowledge/semantics/domains/<도메인>.json`)과 로더·drift 검증(`tools/semantic_layer.py`)을 만들고, `parks.json`·`park-count.json`을 `asset-park.json`으로 이관했다. 관리 화면 조인을 하드코딩(`JOINS`)에서 도메인 파일로 옮겼다. `collect_erd`가 유니크 제약(`uniqueKeys`)도 수집하고 `build_catalog`는 `strict=False`로 일부 테이블 누락을 허용한다.
- 바꾼 파일: `knowledge/semantics/domains/asset-park.json`(신규), `tools/semantic_layer.py`(신규), `tools/schema_catalog.py`, `tools/schema_scope.py`, `tools/schema_knowledge.py`(`load()`만 교체, 공개 인터페이스 유지), `tools/assistant_inspector.py`, 삭제 `knowledge/schema/parks.json`·`knowledge/semantics/park-count.json`(git 이력에 있음, 삭제는 미커밋), `README.md`·`knowledge/README.md`·`tools/README.md`·`docs/` 링크와 안내
- 검증(실행한 것만): 이관 전후 데이터셋·지표 dict 완전 일치 → True / `unittest discover` → 84개 통과 / `build_knowledge_cards --check` → 통과 / `check_registry` → 통과 / drift 시나리오 12종(스크래치 복사본) → 없는 컬럼·조인 컬럼·조인 테이블·고유 키 불일치는 `drift`, 범위 밖 테이블·운영 테이블 조인·미등록 도메인은 `ScopeError`, DDL 경로 없음은 `unavailable`, 체크아웃에 DDL 없음은 `curated` / 관리 화면 inspector → 조인 2개·SQL 미리보기·119컬럼·유니크 키 이전과 동일.
- 검증하지 못한 것: 로컬 Qwen을 띄운 실제 `/plan` HTTP 응답(공원 질문 회귀). 시험은 모의 모델 기준이다.
- 다음에 할 일: E-32.3 설명 번역 생성(코멘트·이름 규칙 → 한·영·아랍어). 이때 `localized`가 `ko`·`en`만 허용하는 부분을 `ar`까지 확장해야 한다. 이후 새 도메인 파일 10개를 채운다.
- 결정 필요: 새 도메인 10개의 `aliases`(한·영·아랍어 검색어), 지표(`metrics`) 범위. 지표는 공원 외에 정의 근거(매퍼 등)가 있는 것만 넣고 나머지는 항목 설명만 둘지.

### 2026-12-14 · Claude · E-32.1 시맨틱 범위 허용 목록과 DDL 카탈로그
- 한 일: 사용자 승인(A/B/C 분류, B의 ncbm 포함, E-32.3은 코멘트 기반 번역, 답변에 dev DDL 한계 문구 제외)을 계획서에 기록. DT 관련 테이블 89개(11개 도메인)의 허용 목록과 DDL 카탈로그 생성기를 만들었다.
- 바꾼 파일: `knowledge/schema/scope.json`(신규), `tools/schema_scope.py`(신규), `tools/schema_catalog.py`(`collect_erd`에 테이블·컬럼 코멘트 수집), `tools/assistant_inspector.py`(ERD 응답에서 코멘트 제외), `docs/plans.md`
- 검증(실행한 것만): `schema_scope.py` → 89개 테이블·FK 6개 / 거부 시험 3종(`ksa_member` 혼입, 도메인 중복, DDL에 없는 테이블) → 모두 거부 / `unittest discover` → 84개 통과 / `/inspect` 응답 290KB 유지.
- 다음에 할 일: E-32.2 보강 층 스키마 일반화(도메인 JSON, 로더, drift 검증, 공원 이관). 범위 안 FK가 6개뿐이라 조인 선언 형식이 핵심.
- 결정 필요: 도메인 11개 분류와 한·영·아랍어 도메인 이름(`scope.json`) 확인. `ksa_library_save`(사용자 저장 지오메트리)는 B로 포함했는데 사용자 생성 데이터라 설명만 하고 값은 다루지 않는다.

### 2026-12-14 · Claude · E-31 관리 화면: 새 탭, 전체 ERD, 시맨틱 레이어 추천 질문
- 한 일: 관리 버튼이 채팅 모달 대신 새 탭(`?assistantManagement=1&locale=`)을 연다. `/inspect`가 DDL 전체 ERD(`erd`: 143개 테이블·FK 71개 + 통계 SQL 조인 2개를 `kind: query`로 구분)와 `suggestedQuestions`(시맨틱 정의의 지표·집계 기준·고유 키·데이터 항목 + 호출자 허용 도시, 한·영·아랍어)를 추가로 준다. 추천 질문은 서버가 기존 답변 경로(`schema.topic`, `requested_city`)로 라우팅을 확인한 것만 내보낸다. 프론트는 SVG ERD(PK/FK 표시, 확대·이동, 검색, 선택 시 연결 강조)를 직접 그린다. 새 의존성 없음.
- 바꾼 파일: `tools/schema_catalog.py`(`collect_erd`·`read_erd`), `tools/assistant_inspector.py`, 프론트 `AssistantChat/{AssistantChat,AssistantManagement,AssistantErd}.tsx`, `assistantErdLayout.ts`, `assistantManagementTab.ts`, `assistantManagementMessages.ts`, `AssistantChat.css`, `src/main.tsx`, `src/assistant-management/*`(새 페이지)
- 검증(실행한 것만): 서버 `unittest discover` → 84개 통과 / `read_erd` → 테이블 143·FK 71 / 레이아웃 스크립트 → 143개 배치·겹침 0·관계선 73/73 / `eslint` 변경 파일 → 오류 없음 / `node --test` assistant 테스트 → 12개 통과 / Edge(Playwright)로 새 탭 페이지에 `/inspect` 응답을 모의해 렌더링 → 페이지 오류 0, 테이블 143·관계선 73, 검색·강조 동작 확인.
- 검증하지 못한 것: 실제 플랫폼 관리자 로그인으로 관리 버튼 → 새 탭 흐름, 비관리자 접근 차단(서버 401/403 로직은 기존 그대로). `pnpm build`는 기존 `BasemapProvider.ts`의 `enablePickFeatures` 타입 오류로 `tsc -b` 단계에서 실패한다(이번 변경과 무관, develop에도 있음).
- 다음에 할 일: 관리자 계정으로 실제 새 탭 흐름 확인. 서버 시험에 `erd`·`suggestedQuestions` 케이스 추가(승인 후).
- 결정 필요: 채팅 첫 화면 추천 질문도 시맨틱 레이어에서 만들지(관리자 전용 `/inspect`와 별개로 공개 엔드포인트 필요). `/inspect` 응답이 약 290KB로 커져 SQL 미리보기 요청마다 ERD를 다시 받는다 — 필요하면 `erd`를 별도 엔드포인트로 분리.

### 2026-12-14 11:08 · Codex · E-29·E-30 추천 질문과 AI Assistant 관리 화면
- 한 일: 첫 채팅에 수정 가능한 추천 문구를 표시하고 공원 필터는 현재 세션의 자산 메뉴로 판단했다. 관리자 화면에서 개발 DDL의 공원 항목 및 유일 키, 매퍼 조인, 공원 통계 시멘틱 정의, 매퍼 SQL을 표시한다. SQL 미리보기는 공원 건수 질문에서 도시를 검증해 바인딩 값과 집계 SQL을 제공한다.
- 바꾼 파일: 지도 앱 `AssistantChat/` 모듈과 `vite.config.ts`, `tools/assistant_inspector.py`, `tools/schema_catalog.py`, `tools/schema_knowledge.py`, `tools/serve_map_assistant.py`, 기존 서버 시험과 실행 안내.
- 검증(실행한 것만): Python 84개, 지도 Node 12개, 변경한 Assistant 모듈 ESLint, Vite 번들 성공. 로컬 Qwen은 한·영·아랍어 추천 9개에 해당 카드를 인용해 답했다. Chromium에서 320px·아랍어 RTL, 권한별 질문, 관리 화면 이동, SQL 생성·거절, 기존 채팅 유지 확인. 전체 `pnpm build`는 기존 `BasemapProvider.ts`의 `enablePickFeatures` 타입 오류로 중단됐다.
- 다음에 할 일: 기존 E-26.5의 실제 플랫폼 로그인·자산 통계 값 대조.
- 결정 필요: 없음.

### 2026-12-14 10:52 · Codex · E-26 DDL·코멘트 수집과 공원 통계 조회 연결
- 한 일: 개발 스키마에서 공원 테이블의 컬럼·제약·코멘트를 자동 수집하고 감수 설명의 필드와 복합 키를 대조했다. E-26.5는 인증 출처에 설정된 자산 통계 API에서 도시·메뉴 조회 권한을 확인한 뒤 분류별 `cnt`의 합을 반환한다. 계획 공원이 포함된 통계 행 건수와 조회 시각을 모델 호출 없이 표시한다.
- 바꾼 파일: `tools/schema_catalog.py`, `tools/schema_knowledge.py`, `tools/park_statistics.py`, `tools/knowledge_answer.py`, `tools/serve_map_assistant.py`, 기존 서버·지식 시험, `knowledge/semantics/park-count.json`, README와 E-26·아키텍처 안내, `SESSION.md`.
- 검증(실행한 것만): 개발 DDL 컬럼 119개·코멘트 1개 확인, 서버 단위 시험 83개·지도 앱 시험 12개 통과, 카드 검사와 P4 잠금 해시 확인. 모의 플랫폼 HTTP에서 성공, 0건, 자료 없음, 도시·메뉴 거절, 응답 오류, 리디렉션 차단을 검증했다. 실제 로컬 Qwen 공원 설명을 확인했고, 일조 설명의 한·영 결과는 기존 경로와 동일했다(영어 질문은 양쪽에서 식별자 검사로 답변 보류).
- 다음에 할 일: 실제 플랫폼 자산 통계 URL을 설정해 자산 분석 화면의 통계 건수와 대조한다. 이번 작업 중 로컬 플랫폼 서비스의 통상 포트에는 리스너가 없었다.
- 결정 필요: 배포된 API의 주소와 일반 구성원에게 쓰는 자산 분석 메뉴 경로. 고유 공원 수를 제공할 경우 그 집계 정의.

### 2026-12-14 10:34 · Codex · E-26 공원 스키마 근거를 플랫폼 DB로 정정
- 한 일: 사용자 정정에 따라 공원 JSON의 출처와 테이블을 `KSA-MSA/ksa-platform-db/schema/dev/platform.sql`의 `ncdt.asset_park`로 바꿨다. 플랫폼 개발 DDL과 기존 자산 분석 통계 매퍼의 역할을 구분해 기록했다.
- 바꾼 파일: `knowledge/schema/parks.json`, `knowledge/semantics/park-count.json`, `knowledge/README.md`, `tools/test_knowledge_answer.py`, `docs/schema-rag-semantic-layer-plan.md`, `docs/map-assistant-architecture.html`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): 개발 DDL의 6개 컬럼과 도시 코드·공원 식별값 복합 유일 제약을 대조했다. 저장소의 운영 스키마 파일에서 같은 공원 테이블 선언을 찾지 못했다. 서버 단위 시험 77개와 아키텍처 상대 링크 검사를 통과했다.
- 다음에 할 일: 플랫폼 DDL·코멘트 수집을 자동화할 때 개발·운영 스냅샷과 공개 설명 범위를 구분한다.
- 결정 필요: 실제 조회를 붙일 때 데이터 정본과 운영 데이터 제공 범위 확인.

### 2026-12-14 10:25 · Codex · E-28 지도 플랫폼과 DB 연결 구성도 추가
- 한 일: 지도 앱을 출발점으로 로컬 Python·Qwen·검색 자료와 기존 인증·지도·자산 서비스·DB를 한 그림에 배치했다. 서버의 세션 확인과 E-26의 스키마·집계 설명이 로컬 JSON에서 검색되는 경로를 함께 표시했다.
- 바꾼 파일: `docs/map-assistant-architecture.html`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): HTML 구조·ARIA 참조와 로컬 링크 33개 확인. Chromium에서 1440·768·390·320px의 구성도 표시, 목차 이동, 가로 넘침 및 페이지 오류 여부를 확인했다.
- 다음에 할 일: E-26.5 실제 집계 조회 검토.
- 결정 필요: 없음.

### 2026-12-14 10:21 · Codex · E-28 지도 에이전트 소개와 학습 HTML 작성
- 한 일: 입문자용 프로젝트 소개에 로컬 실행 구조, `/plan` 요청 흐름, E-25 카드 답변, E-26 데이터 설명과 수량 조회 범위를 담았다. 별도의 학습 가이드에 로컬 추론, HTTP·JSON, 도구 호출, RAG, 데이터 정의, 평가의 순서와 소스를 연결했다.
- 바꾼 파일: `docs/map-assistant-architecture.html`, `docs/llm-agent-concepts.html`, `docs/plans.md`, `README.md`, `SESSION.md`.
- 검증(실행한 것만): HTML 태그·ID·ARIA 참조와 로컬 링크 55개 확인. Chromium에서 두 문서를 1440·390·320px로 열어 가로 넘침, 키보드 예시 펼치기, 문서 이동, 인쇄 스타일과 페이지 오류를 확인했다.
- 다음에 할 일: E-26.5의 실제 집계 조회를 검토한다.
- 결정 필요: 없음.

### 2026-12-14 09:42 · Codex · E-26 공원 스키마 RAG와 집계 용어 설명 구현
- 한 일: 사용자 요청에 따라 실습 없이 구현과 학습을 병행할 계획서를 작성했다. 공원 데이터 항목과 집계 정의의 검색을 `/plan`에 연결했다. 실제 공원 수 질문은 집계 도구를 호출하지 않고 현재 조회 범위를 안내한다.
- 바꾼 파일: `knowledge/schema/parks.json`, `knowledge/semantics/park-count.json`, `tools/schema_knowledge.py`, `tools/knowledge_answer.py`, `tools/serve_map_assistant.py`, `tools/test_knowledge_answer.py`, `README.md`, `knowledge/README.md`, `tools/README.md`, E-26 계획서와 관련 로컬 안내, `SESSION.md`.
- 검증(실행한 것만): Python 시험 77개와 지도 앱 Node 시험 12개 통과. 로컬 Qwen의 루프백 HTTP로 한·영 항목 설명, 집계 정의, 수량 보류, 기존 일조 사용법 응답 5건의 경로와 출처 확인. 지식 카드 20장, P4 잠금 해시, 문서 링크 146개 확인.
- 다음에 할 일: E-26.5 실제 집계 조회 연결 여부를 검토한다.
- 결정 필요: 고유 공원 수의 업무 기준, 계획 공원 포함 여부, 통계 API를 호출할 사용자별 조회 범위.

### 2026-12-14 09:21 · Codex · E-25 지식 RAG를 로컬 PoC 완료로 정리
- 한 일: 사용자 요청에 따라 지식 카드, 근거 답변, 채팅 출처와 분석 열기, 기존 브라우저 확인까지를 E-25 완료 범위로 기록했다. E-25.5 미공개 질문 평가 자료에는 보류 상태를 붙이고 열린 과제에서 제외했다.
- 바꾼 파일: `README.md`, `SESSION.md`, `docs/plans.md`, `docs/knowledge-rag-plan.md`, `docs/e25-5-locked-test-guide.md`, `docs/codex-request-e25-5-locked-test-tools.md`, `docs/map-assistant-architecture.html`, `docs/llm-agent-concepts.html`.
- 검증(실행한 것만): 로컬 링크 92개와 계획·README 앵커 확인, `build_knowledge_cards.py --check` 카드 20장 일치, `git diff --check` 통과.
- 다음에 할 일: E-26 스키마 RAG와 시맨틱 레이어.
- 결정 필요: 없음.

### 2026-12-14 09:13 · Codex · E-27 현재 지도 AI Assistant 중심으로 폴더 정리
- 한 일: README와 입문 안내를 현재 `/plan` 명령·지식 답변 흐름에 맞췄다. 데이터·도구 안내를 추가하고 완료된 조사 문서 3개와 개별 플래너 실험 2개를 하위 폴더로 옮겼다. 찾을 수 없는 E-26 상세 문서 링크는 계획서 요약으로 연결했다.
- 바꾼 파일: `README.md`, `AGENTS.md`, `SESSION.md`, `data/README.md`, `tools/README.md`, `tools/experiments/`의 실험 2개, `docs/plans.md`, 입문 안내와 HTML 2개, `docs/history/`의 문서 3개. Git 제외 문서 7개의 작업 전 사본은 `.ai-poc/e27-before-cleanup-20261214/`에 있다.
- 검증(실행한 것만): 서버 단위 시험 72개, 카드 20장, 레지스트리 기능 33개·소스 38개, P4 잠금 해시 확인. 로컬 링크와 README·계획서 앵커 150개 확인, 추적 파일 155개 해시 일치. 두 실험은 도움말 또는 모의 모델·합성 입력으로 새 경로를 확인했다.
- 다음에 할 일: E-26에서 시설 데이터 한 묶음의 메타데이터와 업무 정의 범위를 정한다.
- 결정 필요: E-26 착수 시 시설 데이터 정본과 감수 담당자, 공개 설명 범위를 확정한다.

### 2026-12-14 09:00 · Codex · 비전문가용 추천 질문과 데이터 조회 조사
- 한 일: 지도 플래너, 감수된 지식 카드, 현재 세션의 지도 카탈로그, 추천 질문에 필요한 화면 조건을 대조했다. 시설 데이터의 범위 설명에는 스키마 메타데이터를, 시설 수 집계에는 업무 정의와 기존 자산 통계 API 검토를 제안했다.
- 바꾼 파일: `SESSION.md`.
- 검증(실행한 것만): 소스 정적 확인으로 감수 카드 20장, 답변 출처와 분석 메뉴 열기 경로, 자산 통계 API와 매퍼의 조인 후 `COUNT(*)`를 확인했다. `Test-Path`에서 E-26 상세 계획서 파일은 현재 작업 폴더에 없었다.
- 다음에 할 일: 현재 카탈로그에서 이용할 수 있는 기능을 기준으로 감수된 예시 질문을 추천하는 흐름과 시설 메타데이터 파일럿을 검토한다.
- 결정 필요: E-26 착수 시 시설 데이터 정본, 시설 수의 집계 기준과 통계 API의 조회 권한을 확인한다.

### 2026-12-11 16:58 · Codex · 스키마 RAG·시맨틱 레이어 계획서 간소화
- 한 일: 시설 데이터와 중복 기록 예시로 스키마 RAG, 시맨틱 레이어, 실제 조회의 차이를 설명했다. E-26.1~E-26.5의 작업 이유와 학습 개념을 한 표로 압축하고 첫 작업을 E-26.1~E-26.3으로 정리했다.
- 바꾼 파일: `docs/schema-rag-semantic-layer-plan.md`, `SESSION.md`.
- 검증(실행한 것만): Python 검사로 계획서 31줄, 순서대로 정리된 5단계, 표 2개와 기존 문서의 계획서 링크 3개를 확인했다.
- 다음에 할 일: 승인 후 시설 데이터 한 묶음의 공개 설명 범위를 검토한다.
- 결정 필요: 첫 데이터 묶음, 사용할 자료, 내용을 확인할 담당자.

### 2026-12-11 · Claude · 서비스 닫기(E-22) 독립 검증 — 통과, 한계 2건과 기준선 비교 1건 남음
- 검증 대상: 서버 `4907e8b`, 지도 앱 `4c5d8fe`(사용자가 검증 전에 커밋함).
- 서버: 단위 시험 72개 통과, 카드 검사 20장, 레지스트리 33개·소스 38개, P4 잠금 일치, 개발용 질문·회귀 파일 해시 일치, 동결 파일·카드·`knowledge_*`·`serve_map_assistant.py` 변경 없음.
- 실제 모델(Qwen3.5-4B, 실제 카탈로그, today=2026-12-11)로 직접 재실행: 닫기 문장 9종(한·영·아랍어, 이름 있음·없음) 모두 `service.close`(Shadow Analysis), 서비스가 닫힌 상태의 "경사도 분석 꺼줘"·"일조 분석 꺼줘/닫아줘"는 `no_action`(**열지 않음**), 다른 서비스가 열려 있을 때 `no_action`, 닫고+열기 2단계(한·영) 모두 close→open, "메디나 빌딩 꺼줘"=`layer.hide`, "그림자 꺼줘"=`map.setShadows false`(서비스가 열려 있어도 동일), "일조 분석 켜줘"=`service.open`, "일조 분석은 어떻게 닫아?"=지식 경로 `no_answer(no_source)`(닫는 방법 카드 없음).
- 지도 앱: Node 시험 12개 통과(닫기 6+지식 6), `tsc` 오류는 develop의 기존 3건(`enablePickFeatures`)뿐, ESLint `uiStore.ts` 4건은 변경 전 파일에서도 동일(새 오류 0). 실행기는 실행 시점에 카탈로그 키·열린 패널 일치를 재확인한 뒤에만 `closeServicePanel()`을 호출하고 600ms 안에서 닫힘을 확인한다.
- **미확정 1건(기준선 비교):** 회귀 61문장 변화 0건은 Codex 보고를 독립 확인하지 못했다. 작업 전 커밋을 worktree로 꺼내 모델 폴더를 연결하는 방법이 권한 분류기에서 거부되어 시도하지 않았다(임시 worktree는 삭제). 새 코드의 61문장 응답에는 `service.close`가 없고, 58건은 정상, 3건(pr-009 "메카로 바꿔줘", pr-018 "시설 전체 보여줘", pr-022 "메디나 공원 보여줘")은 `invalid_reply`로 나온다 — 옛 코드에서도 같은지는 미확인.
- **한계 1:** 이름 있는 닫기는 카탈로그 이름 정확 일치와 일조 별칭만 코드로 처리한다. 경사도 서비스가 열려 있을 때 "경사도 분석 닫아줘"는 `no_action`이었다(한국어 별칭이 카탈로그에 없는 서비스). "분석 창 닫아줘/닫아줘/close it"은 모든 서비스에서 동작.
- **한계 2:** 서비스가 열려 있을 때 "이거 꺼줘"는 서비스를 닫는다(`CURRENT_SERVICE_NAMES`에 포함). 서비스가 없으면 `no_action`.
- 남은 일: 사용자 브라우저 확인 4항목(Codex 보고서 표), 아랍어 닫기 문구·레지스트리 별칭 원어민 검수.

### 2026-12-11 16:27 · Codex · 온프레미스 에이전트 문서 갱신과 스키마 RAG 계획
- 한 일: 초기 v3·hybrid 실험에서 E-24 플래너 단일화, E-25 지식 RAG, 서비스 패널 닫기로 발전한 경로를 두 HTML에 반영했다. `/plan`의 명령·질문·API 안내, 지도 카탈로그와 지식 카드, 실행 검증을 그림·예시·코드 위치와 함께 정리했다. E-26으로 메타데이터 답변 L0와 승인된 읽기 전용 수치 조회 L1을 제안하고 각 단계에 이유·학습 개념·완료 기준을 적었다.
- 바꾼 파일: `docs/map-assistant-architecture.html`, `docs/llm-agent-concepts.html`, `docs/schema-rag-semantic-layer-plan.md`, `docs/plans.md`, `SESSION.md`. `docs/`의 네 문서는 기존 Git 제외 규칙 아래에 있다. 서버·지도 앱 코드는 수정하지 않았다.
- 검증(실행한 것만): Python HTML 파서로 태그 구조, 로컬 링크 48개, ARIA 참조 35개, JSON 예시 4개와 레지스트리·카드 개수를 확인했다. Node DOM 모의 객체로 예시 전환 4개를 확인했다. 헤드리스 Chrome은 DevTools 연결 종료, Edge는 DevTools 포트 미생성으로 실제 브라우저 레이아웃 검증을 완료하지 못했다.
- 다음에 할 일: 사용자 승인 후 E-26.1부터 후보 도메인·DDL 출처·감수 범위를 정한다. L0 답변 통합과 L1 조회는 별도 검토한다.
- 결정 필요: 초기 시설·건물 도메인 범위, 승인된 DDL 정본과 감수 담당자, E-26.1~E-26.3 오프라인 구현 범위.

### 2026-12-11 15:59 · Codex · E-22 서비스 패널 닫기와 플래너 회귀 검증
- 한 일: `service.close`와 선택 상태 `openServiceKey`를 추가했다. 현재 카탈로그에 열린 서비스가 있으면 해당 키만 닫기 인자로 노출한다. 이름이 정확하거나 현재 패널을 가리키는 단일 명령은 코드로 처리한다. 실제 모델이 일조 별칭의 종료 요청을 보류해, 현재 패널과 카탈로그가 일치하는 단일 별칭 명령에는 닫기 한 단계만 모델 스키마에서 허용했다. 닫기만 요청했을 때의 서비스 열기와 다른 패널 닫기는 후처리에서 제거한다. 지도 앱에서는 실행 시점 세션·카탈로그·열린 패널을 확인하고 기존 패널 X 동작을 호출한 뒤 최대 600ms 동안 패널이 닫혔는지 확인한다.
- 서버 변경 파일: `registry/features.json`, `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `docs/plans.md`, `SESSION.md`.
- 지도 앱 변경 파일: `map-sdk/src/components/shell/AssistantChat/assistantPlan.ts`, `assistantPlanApp.ts`, `assistantPlanDeps.ts`, `assistantResponse.ts`, `map-sdk/src/components/shell/useOpenServiceMenu.tsx`, `map-sdk/src/state/uiStore.ts`, `map-sdk/src/services/mapAssistant.ts`, `map-sdk/src/i18n/messages.ts`, `tests/map-assistant-service-close.test.mjs`. 새 Node 시험은 기존 `.gitignore`의 `/tests/**/*.test.mjs` 규칙으로 추적되지 않는다.
- 서버 검증: `python -m unittest discover -s tools -p "test_*.py"` 72개 통과. 카드 검사 20장, 레지스트리 검사 기능 33개·소스 38개, `validate_p4_set.py verify` 통과. 동결 파일·카드·시험 입력 등 보호 대상 40개 SHA-256(LF 기준)이 변경 전 Git 버전과 일치했고, 개발 질문과 회귀 파일은 지정 해시와 일치했다.
- 앱 검증: 닫기 Node 시험 6개와 기존 지식 응답 6개로 12개 통과. `tsc` 작업 전후 출력이 같았다(`CesiumManager.ts:252`, `BasemapProvider.ts:24`, `LayerFactory.ts:68`의 `enablePickFeatures` 3건). ESLint의 `uiStore.ts` 기존 `no-explicit-any` 4건은 변경 전 소스를 별도로 검사해 대조했다. 두 검사 모두 새 오류 0건이다.
- 실제 모델 검증: Qwen3.5-4B, 실제 카탈로그 fixture, seed 42, `today=2026-12-11`, 가짜 인증 루프백을 사용했다. 새 기능 16/16 일치. 개발 회귀 61건과 이전 요청 7·8 및 레이어·시설 기록에서 구성한 스모크 45건은 HTTP 상태와 JSON 차이 0건이었다. 이전 서버는 닫기 키를 생략한 요청을, 새 서버는 명시적 null을 사용했다. 비교 도구에서 별도로 불러온 구버전 `PlanError`가 503으로 변환돼 표시된 pr-009·018·022는 공통 오류 타입으로 맞춰 재검사했고 3/3 일치했다. 검증용 모델 프로세스는 종료했다.
- 남은 한계·확인: 카탈로그 이름과 기존 일조 별칭 및 현재 패널 참조를 지원한다. 식별할 수 있는 서비스 키가 없는 패널에는 닫기 도구를 활성화하지 않는다. 로그인한 브라우저에서 아래 흐름을 확인한다. 아랍어 닫기 미리보기·완료 문구와 레지스트리 제목·별칭은 원어민 검수 필요.

| 실제 모델 스모크 ID | 일치 여부 |
| --- | --- |
| C01 | 일치 |
| C02 | 일치 |
| C03 | 일치 |
| C04 | 일치 |
| C05 | 일치 |
| C06 | 일치 |
| C07 | 일치 |
| C08 | 일치 |
| C09 | 일치 |
| C10 | 일치 |
| C11 | 일치 |
| C12 | 일치 |
| C13 | 일치 |
| C14 | 일치 |
| C15 | 일치 |
| C16 | 일치 |

**사용자 브라우저 확인**

서버를 새 코드로 재시작하고 지도 앱의 로컬 SDK 개발 화면에서 로그인한 뒤 Assistant를 연다.

| 입력 또는 조작 | 확인할 동작 |
| --- | --- |
| 일조 분석을 연 뒤 “일조 분석 꺼줘” | 미리보기 없이 일조 패널이 닫힌다. |
| 패널이 닫힌 상태에서 “경사도 분석 꺼줘” | 패널이 열린 상태로 바뀌지 않는다. |
| 메디나 빌딩 레이어가 보이는 상태에서 “메디나 빌딩 꺼줘” | 메디나 빌딩 레이어가 꺼진다. |
| 일조 분석을 연 뒤 “일조 분석 닫고 경사도 분석 열어줘” | 닫기·열기 두 단계의 미리보기가 나오고, 확인하면 그 순서로 실행한다. |

### 2026-12-11 · Claude · "일조 분석 꺼줘"가 서비스를 닫지 못하는 문제 진단과 요청문
- 사용자 보고: "일조 분석 켜줘"는 Shadow Analysis를 열지만 "꺼줘"는 서비스가 종료되지 않는다.
- 재현(실제 모델·카탈로그): 일조 패널이 열린 상태에서 꺼줘·닫아줘·종료해줘·분석 창 닫아줘·Close·Turn off·`أغلق` 모두 `no_action`. **패널이 닫힌 상태의 "경사도 분석 꺼줘"는 `service.open: Slope Analysis`로 오히려 연다.**
- 원인: 레지스트리에 `service.open`뿐이고 닫는 도구가 없다. 앱에는 `closeServicePanel()`(패널 X 버튼과 같은 동작)이 이미 있고, 열린 서비스의 카탈로그 키는 `panel.serviceControls.menuKey`로 알 수 있다. 지식 답변 분기(`route`)는 영향 없음("닫아줘"는 plan 경로, "어떻게 닫아?"는 지식 경로).
- 요청문 `docs/codex-request-service-close.md`: `service.close` 도구 추가(레지스트리), 선택 필드 `state.openServiceKey`(서버 `parse_body` 허용), 열린 서비스가 있을 때만 도구 노출, 코드 가드(닫기 표현이 있는데 `service.open`이 나오면 제거, 다른 키 닫기 제거, 정확한 이름은 코드 처리), 지도 앱 실행기(실행 시점 카탈로그·열린 패널 재확인 후 `closeServicePanel()`), 세 언어 문구, 실제 모델 표와 **회귀 61문장 변화 0건**(프롬프트를 바꾸므로 필수).
- 순서 판단: 이 변경은 계획 경로 프롬프트와 서버 코드 해시를 바꾸므로 **E-25.5 잠금 전에 끝내는 것이 맞다**(잠금 매니페스트가 서버 코드 해시를 기록하고, 평가 대상이 최종 버전이어야 한다).
- 변경 파일: `docs/codex-request-service-close.md`, `SESSION.md`. 코드 변경 없음.

### 2026-12-11 · Claude · E-25.5 준비(잠긴 시험 작성 안내, 합격 기준 제안, 도구 요청문)
- 사용자가 브라우저에서 확인을 마쳤고 문제가 없다고 알렸다(E-25.4 사용자 확인 완료).
- E-25.5의 핵심인 잠긴 시험은 문장 작성자가 카드·개발용 질문을 몰라야 하므로 Claude·Codex가 쓰지 않는다. `docs/e25-5-locked-test-guide.md`에 작성 안내, 30칸 양식(한국어 10·영어 10·아랍어 10, 유형별 구성), 제출 후 절차(정답 카드 표시 → 검증 → 잠금 → 한 번 실행 → 보고), 합격 기준 제안을 썼다.
- 합격 기준 제안(사용자 확정 대기): 필수 G1 내부 식별자 0건, G2 API 100% 고정 안내, G3 범위 밖에서 지도 동작·지어낸 답 0건, G4 명령이 질문 경로로 가지 않음. 품질 G5(카드에 없는 사실·확대 해석 0건/1~2건/3건 이상), M1 상위 3 포함 ≥90%, M2 정답 인용 답변 ≥75%, M3 P95 ≤6초, M4 분기 오판 ≤2건. 판정은 통과/조건부/미달 3단계.
- Codex 요청문 `docs/codex-request-e25-5-locked-test-tools.md`: `knowledge_test_lock.py`(validate·lock·verify, 누출 유사도 0.60 점검, 해시·카드 스냅샷 기록), `knowledge_test_run.py`(검증 통과 시에만, **1회용**: 실행 기록이 있으면 거부, 재실행은 오염 표시), 자동 지표 계산, 시험. 시험 문장은 만들지 않는다.
- 사용자에게 필요한 것: ① 작성자 결정(사용자+동료, 아랍어 작성자 유무) ② 양식 작성 ③ 합격 기준 확정. 
- 변경 파일: `docs/e25-5-locked-test-guide.md`, `docs/codex-request-e25-5-locked-test-tools.md`, `SESSION.md`. 코드 변경 없음.

### 2026-12-11 · Claude · E-25.4(지도 앱 지식 답변 표시) 독립 검증
- 한 일: 서버 커밋 `5c97901`과 지도 앱 커밋 `eb5c6b6`을 검증했다. 서버 시험 66개, 카드 검사, 레지스트리, P4 잠금, 동결·입력 파일 해시 모두 통과. 지도 앱 `tsc` 오류는 `develop`의 기존 3건(`enablePickFeatures`)과 정확히 같고 새 오류 0건, 변경 4개 파일 ESLint 0건, 새 Node 시험 6개 통과(`tests/map-assistant-knowledge.test.mjs`, `.gitignore`의 `/tests/**/*.test.mjs` 규칙으로 Git이 추적하지 않음).
- 코드 점검: `parsePlanReply`는 `steps`가 비어 있는지를 새 분기보다 먼저 검사하고, `answer`·`no_answer`를 필드 수·길이(600자)·출처 1~3개·`reason` 값까지 엄격히 검증한다. 답은 React 텍스트로만 렌더링(`dangerouslySetInnerHTML` 없음). [열기]는 `plannerAction`→`executePlan`을 재사용해 세션·카탈로그·권한을 실행 시점에 다시 확인한다. 서버는 `--knowledge` 플래그를 없애고 지식 카드가 없으면 시작 오류를 낸다.
- 독립 통합 확인: 서버 기본 경로(`create_plan`, 플래그 없음)에서 실제 모델·카탈로그로 만든 응답 10건(설명 4·API 1·범위 밖 1·명령 2·되묻기 1·거절 1)이 지도 앱의 실제 `parsePlanReply`를 10/10 통과. `answer`의 `open` 키는 카탈로그의 실제 서비스로 연결됨(Cut and Fill Analysis, Viewshed Analysis 등).
- 요청 외 변경 1건: 입력창이 요청 처리 중에도 비활성화되지 않는다(`disabled` 조건이 `pendingLocale` 제외, `placeChoice` 추가). 포커스를 빼앗지 않으려는 의도로 보이며 중복 전송은 `activeRequest` 가드가 막는다. 처리 중 Enter는 조용히 무시되고 입력은 유지된다.
- 남은 일: 사용자의 브라우저 확인(Codex 목록 8항목), 아랍어 문구 원어민 검수(출처·열기 라벨, API·범위 밖·자료 없음), kd-015 식별자 오탐과 kd-004·013 보류(E-25.3c 후보), E-25.5 잠긴 시험(작성자 미정).

### 2026-12-11 15:11 · Codex · E-25.4 지도 앱 지식 답변 표시와 서버 플래그 제거
- 한 일: 앱은 새 응답의 필드·빈 목록·길이·사유를 엄격히 검증하고 답을 평문으로 표시한다. 출처 제목은 한국어 응답에 한국어, 영어·아랍어 응답에 영어를 표시한다. 메시지별 [열기]는 한 단계 `service.open`을 기존 실행기에 넘겨 세션과 현재 허용된 카탈로그를 확인하고 패널 준비를 기다린다. 답이 들어올 때 입력창 포커스를 옮기지 않으며, 진행 중에도 다음 문장을 작성할 수 있다. 서버는 별도 플래그 없이 감수 카드 색인을 초기화하며 감수 카드가 없으면 시작 오류를 낸다.
- 지도 앱 변경 파일: `map-sdk/src/components/shell/AssistantChat/assistantPlan.ts`, `assistantResponse.ts`, `AssistantChat.tsx`, `AssistantChat.css`, `map-sdk/src/i18n/messages.ts`, `tests/map-assistant-knowledge.test.mjs`. 새 시험은 기존 `.gitignore`의 `/tests/**/*.test.mjs` 규칙에 해당해 Git에서 추적되지 않는다.
- 서버 변경 파일: `tools/serve_map_assistant.py`, `tools/test_serve_map_assistant.py`, `tools/test_knowledge_answer.py`, `tools/knowledge_answer_eval.py`(비교용 순수 플래너 호출 유지), `README.md`, `docs/plans.md`, `SESSION.md`.
- 앱 검증: `node --test tests/map-assistant-knowledge.test.mjs` 6개 통과. `npx --no-install tsc -p map-sdk/tsconfig.json --noEmit --pretty false` 출력은 작업 전후 동일했다. 기존 TS2353은 `CesiumManager.ts(252,13)`·`BasemapProvider.ts(24,9)`·`LayerFactory.ts(68,17)`의 `enablePickFeatures` 3건이다. 변경한 TypeScript·TSX·시험 파일 ESLint 오류 0건.
- 서버 검증: `python -m unittest discover -s tools -p "test_*.py"` 66개 통과. `build_knowledge_cards.py --check` 20장, `check_registry.py --check-sources` 기능 32개·소스 36개, `validate_p4_set.py verify` P4 잠금 일치. 동결 코드·카드·레지스트리·파일 입력 등 45개 SHA-256과 개발 질문·명령 회귀 LF 해시가 작업 전후 일치했다.
- 통합 확인: 실제 Qwen·CPU E5·실카탈로그를 가짜 인증 루프백에 붙였다. 응답 본문을 메모리에서 Node의 실제 앱 파서로 전달했다. 설명 `answer`(일조 출처와 서비스 키 확인), API `no_answer(api)`, 범위 밖 입력 `no_answer(no_source)`, 보충 사례 kd-018 `no_answer(out_of_scope)`가 모두 HTTP 200 및 파싱 통과했다. 검증용 프로세스는 종료됐다.
- 한계와 남은 확인: 로그인한 브라우저에서 실제 화면·포커스·패널 동작을 확인한다. 아랍어 원어민 검수 필요 항목은 출처·열기 라벨과 API·범위 밖·자료 없음 안내다. 서울 날씨 입력은 현재 서버에서 `no_source`라 자료 없음 안내를 표시하며, `out_of_scope`가 반환된 경우에만 범위 밖 전용 문구가 표시된다.

**사용자 브라우저 확인**

서버 저장소에서 `.\.ai-poc\llm-venv\Scripts\python.exe tools\serve_map_assistant.py --auth-url <지도 앱의 user-context 주소>`를 실행한다. 서버에 `(planner + knowledge)`가 표시되면 지도 앱 저장소의 PowerShell에서 `$env:VITE_USE_LOCAL_SDK='true'`를 설정하고 `pnpm dev`로 실행한다. 로그인 후 Assistant를 연다.

| 입력 또는 조작 | 확인할 화면과 동작 |
| --- | --- |
| 일조 분석이 뭐야? | 답과 `출처: 일조 분석`. 카탈로그 표시 이름과 함께 [열기]가 보인다(한국어 표시 이름이 일조 분석이면 [일조 분석 열기]). |
| 토공량 분석에서 기준고는 어떻게 정해? | 기준고 안내와 토공량 분석 출처가 보인다. |
| What does the viewshed analysis show? | 영어 답과 `Source: …`가 보인다. |
| 레이어 목록은 어떤 API로 불러와? | `API 정보는 이 도우미가 안내하지 않습니다.`가 보인다. |
| 오늘 서울 날씨 알려줘 | 지도 동작이나 실행 버튼 없이 안내만 보인다. 이번 실제 서버 응답에서는 `이 질문에 답할 자료를 찾지 못했습니다.`가 나온다. |
| 메디나 빌딩 보여줘 | 이전처럼 메디나 빌딩 레이어가 켜진다. |
| 일조 분석 열고 격자 5로 설정해줘 | 복합 계획 미리보기가 나오며 Enter로 실행한다. |
| 일조 답변 수신 후 키보드로 [열기] 조작 | 답 수신 직후 바로 다음 문장을 입력할 수 있다. Tab 또는 Shift+Tab으로 [열기]에 닿고 Enter나 Space로 일조 패널을 연다. |

### 2026-12-11 · Claude · 측정 카드 수정 확인과 E-25.4 요청문 작성
- 사용자가 `map-measure.md` `사용 순서`에 거리/면적 구분을 반영했다. 영어 문장 첫 글자가 빠져 있던 오타(`pen the measurement menu`)를 `Open`으로 한 글자만 고쳤다(사용자 문장 외 변경 없음). 머리글·`reviewed` 값 보존, `--check` 통과, 시험 66개 통과.
- 재확인(실제 카드·실제 모델): kd-024는 해결(거리에 영역 안내가 사라지고 "점을 하나씩 클릭"). kd-006은 영역 안내 없음, 화면 이름은 `[거리]`로 안내(실제 `[평면 거리]`와 다름, 경미). **kd-015는 식별자 검사 오탐으로 여전히 거절** → E-25.3c 후보로 남김.
- 요청문 `docs/codex-request-e25-4-app.md`: 지도 앱이 `answer`·`no_answer`를 파싱·표시(출처 줄, [열기] 버튼은 기존 `executePlan` 경로 재사용, 실행 시점 카탈로그에서 키 재확인, 입력 포커스 유지, 세 언어 고정 문구), 서버 `--knowledge` 플래그 제거(지식 답변 기본 동작), Node·Python 시험, 실제 서버 응답을 앱 파서에 넣는 통합 확인, 사용자 브라우저 확인 목록.
- 알아 둘 점: 지도 앱의 예전 assistant 시험은 사용자가 삭제했고 `.gitignore`의 `/tests/**/*.test.mjs`가 새 시험을 무시한다(요청문에 보고하도록 명시). 앱의 `tsc`에는 `develop`에서 온 기존 오류 3건이 있어 새 오류 0건으로 판정한다.
- 변경 파일: `knowledge/cards/map-measure.md`(영문 오타 1글자), `docs/codex-request-e25-4-app.md`, `SESSION.md`. 커밋 전.

### 2026-12-11 · Claude · E-25.3b(답변 품질 개선) 독립 검증
- 한 일: Codex 커밋 `b7b589d` 검증. 시험 66개, 카드 검사, 레지스트리, P4 잠금, 동결 해시, 개발용 질문·회귀 문장 해시 모두 통과. 카드 본문이 바뀐 것은 사용자가 보강한 `map-measure`, `sunlight-analysis`뿐이고 Codex는 카드를 수정하지 않았다.
- 재현(저장소의 실제 카드 20장, 임시 사본 없음): 지식 경로 27문장의 결정·원인·인용이 보고서와 같고 답 12개가 원문까지 12/12 일치. 20장×한·영 프롬프트 40건에서 백틱·도구 id·camelCase 0건, 숫자 범위(일조 1~20, 토공 -500~9000) 유지, 일조 신규 한계 문장이 프롬프트에 포함됨. 답·출처 내부 식별자 0건. 지연 P50 1.36초·최대 1.57초, 프롬프트 토큰 최대 1,384. 섹션 예산은 언어별로 재설정됐고 상한 초과 시 자르지 않고 `CardBudgetError`로 막는 구조다.
- 기준: 9 충족(0건), 10 충족(잘림 0, 최대 1,646토큰), 3·4·5·6·7 충족, 8 충족하나 15/16→12/16으로 하락(기준선 정확히 12), 2는 **미달(소폭)**.
- 기준 2 판정(답 원문 12개): 정확 10개. 문제 2개 — kd-024(아랍어, 거리 측정에 "점이나 영역"을 선택하라고 안내, 원인은 측정 카드 영어 `사용 순서`의 "points or an area"), kd-006(맞는 방향이나 화면 이름이 `[평면 거리]`인데 `[거리]`라고 안내, 경미). 이전의 문제 6개 중 kd-004·kd-013은 거절로 바뀌었고 kd-015는 식별자 검사에 걸려 거절됐으며 kd-006은 영역 안내가 사라졌다.
- 새로 생긴 손실: 거절이 늘었다. kd-004·kd-013은 카드에 "계획 건물은 알 수 없다"는 한계 문장이 들어갔는데도 모델이 `answerable=false`로 보류해 사용자에게는 "자료에 없음"으로 보인다(카드가 알려 주는 정보를 못 전달). kd-015(배경 지도 변경)는 답의 일반 영어 단어(basemap 등)가 입력 이름과 겹쳐 `internal_identifier`로 거절되는 오탐으로 보인다. kd-003은 검색 한계(E-25.2부터).
- 다음에 할 일: ① 사용자가 측정 카드 영어·한국어 `사용 순서`에 거리/면적 구분을 추가 ② (선택) E-25.3c 소규모: 식별자 검사를 카드 본문에 쓰인 일반 단어는 제외, 한계 문장이 있는 질문에는 "이 분석으로는 알 수 없다"로 답하게 하는 지시 ③ E-25.4(지도 앱) 착수.
- 결정 필요: E-25.3c를 E-25.4 전에 할지.

### 2026-12-11 09:58 · Codex · E-25.3b 지식 답변 프롬프트 정리와 단일 평가
- 한 일: 생성 사실에서 도구 id·입력 라벨·공통 서비스 열기를 제거하고 제목·설명·범위·단위·사전 조건을 보존했다. 한국어와 영어 섹션에 별도 예산을 두고 상한을 넘으면 카드와 섹션으로 진단한다. 답 및 출처 제목에 내부 식별자가 있으면 `no_answer(no_source)`이며 사용자에게 보이는 카드 이름은 허용한다.
- 바꾼 파일: `tools/knowledge_answer.py`, `tools/test_knowledge_answer.py`, `tools/knowledge_answer_eval.py`, `data/knowledge/dev-reports/e25-3b-answers.md`, `docs/plans.md`, `SESSION.md`.
- 검증: `python -m unittest discover -s tools -p "test_*.py"` 66개 통과. 카드 `--check` 20장, 레지스트리 `--check-sources` 기능 32개·소스 36개, `validate_p4_set.py verify` 잠금 일치. 소스 확인에 소유자가 다른 두 저장소의 `safe.directory`를 검사 프로세스에만 지정했다. 카드·잠금·동결 코드·입력·이전 보고서 등 41개 파일의 작업 전후 SHA-256이 일치하고 개발 질문·회귀 파일의 LF 해시도 일치했다. 평가에서 시작한 llama-server는 종료됐다.
- 평가: `python tools/knowledge_answer_eval.py --follow-up` 1회. 실제 감수 카드 20장, 스냅샷 SHA-256 `f3b25fbfc053ef2001b8b15f3ebfe46120ed5cef9b88174a3cb46e53ff0b3f30`. E5 양성 최솟값 0.8696825(kd-013) − 0.01 = 기존 하한 0.8596825. 자동 기준은 범위 밖 5/5, 분기 오판 0/30, 명령 변화 0/61, API 6/6, 정답 인용 12/16, 식별자 0건, 240개 본문 섹션 잘림 0건으로 충족했다. 개발 프롬프트 최대 1,384토큰, 세 카드 크기 시험 최대 1,646토큰, 출력 잘림 0건, 루프백 답변 P50 1.311초·P95 1.533초였다.
- 한계: 기준 2는 1차 대조에서 미달이다. kd-006은 화면에 없는 이름으로 거리 측정 유형을 안내했고, kd-024는 거리에 영역을 고르라고 안내했다. kd-015는 식별자 검사에서 보류됐다. 숫자·인용 검증은 조작 안내의 의미나 화면 문구 정확도를 판정하지 않는다. 개발 평가를 반복하지 않았다. [평가 보고서](evaluation/knowledge-answers/dev-reports/e25-3b-answers.md)
- 다음에 할 일: Claude가 보고서의 답 원문을 카드에 대조해 기준 2를 독립 판정한다. 영어 측정 카드의 사용 순서에 유형별 조작을 구분하는 방안은 보고서에 적었다.
- 결정 필요: 기준 2 감수 결과에 따라 카드 보강 범위를 결정한다.

### 2026-12-11 · Claude · 카드 사실 확인 완료, E-25.3b 요청 전달됨
- 사용자 확인: 일조 카드의 "아직 지도에 없는 계획 건물의 영향은 이 분석으로 알 수 없다"와 측정 카드의 측정 유형 버튼 이름(`[평면 거리]` 등)이 사실과 맞다. 두 카드의 문장은 확정.
- 사용자가 E-25.3b 요청문(`docs/codex-request-e25-3b-answer-quality.md`, 1b 예산 재조정·기준 9·10 포함)을 Codex에 전달했다. Codex 작업 중에는 카드·`tools/knowledge_answer.py`를 수정하지 않는다(평가가 실제 카드 스냅샷 해시를 기록함).
- Codex 완료 후 Claude가 볼 것: ① 프롬프트에 도구 id·입력 이름·백틱 0건, 숫자 범위는 유지 ② 한·영 전 섹션 잘림 0과 카드 3장 프롬프트 토큰 ③ 정답 있는 16문장 답 원문 재판정(특히 kd-004·013·006·024·015·025) ④ `E5_FLOOR` 재계산이 규칙대로인지 ⑤ 명령 회귀 61문장 변화 0, 시험 통과, 동결 해시 ⑥ 서버 검증 보강이 정상 답을 막지 않는지(카드 제목 허용).

### 2026-12-11 · Claude · 일조·측정 카드 보강 확인과 카드 길이 상한 조정
- 사용자가 `sunlight-analysis.md`, `map-measure.md`의 `한계`에 권장 문장(한·영)을 추가했다. 머리글과 `reviewed` 값은 보존됐다. `--check`가 영어 본문 800자 초과로 실패(일조 1,048자, 측정 939자, 한국어는 상한 안).
- 원인은 사용자의 문장이 아니라 상한이었다. 800자는 "카드 1장 약 250토큰"을 가정한 임시값이었고(요청 9), 실제 프롬프트는 카드 3장 최대 1,257토큰·목표 2,800 이하라 여유가 크다. `tools/build_knowledge_cards.py`의 `LIMITS`를 ko 600→700, en 800→1,200으로 올렸다(한 줄). 시험 62개 통과, `--check` 20장 일치, 감수 질문 0개. 영어 최대 1,048/1,200, 한국어 최대 498/700.
- 발견: 서버의 섹션별 프롬프트 예산(`SECTION_BUDGETS`, `한계`는 160자)과 줄 단위 자르기 때문에 사용자가 추가한 문장은 **지금은 모델에 전달되지 않는다.** 실카드 20장 기준 한국어 3개·영어 14개 섹션이 이미 잘리고 있다(영어 `Limitations` 대부분). E-25.3b 요청문 1b에 예산 재조정과 "사람이 쓴 섹션이 잘리지 않음" 시험을 추가했다.
- 미확인(사용자 확인 필요): 신축 예정 건물을 지도에 올려 분석할 수 있는가, 건물 레이어를 끄면 그림자에서 빠지는가. 일조 카드의 "아직 지도에 없는 계획 건물의 영향은 알 수 없다"는 문장은 이 확인 전의 가정이다. 측정 카드의 `[평면 거리]` 등 버튼 이름도 화면의 실제 이름과 대조 필요.
- 변경 파일: `tools/build_knowledge_cards.py`(상한), `docs/codex-request-e25-3b-answer-quality.md`, `SESSION.md`. 커밋 전.

### 2026-12-11 · Claude · 카드 20장 `reviewed` 반영과 형식 복구, E-25.3b 요청 준비
- 한 일: 사용자 지시(`reviewed_by` 김문성, 전부 true)에 따라 카드 20장의 머리글을 정리했다. YAML로 바뀌어 있던 4장(`analysis-chooser`, `asset-analysis`, `assistant-usage`, `map-basemap`)을 JSON으로 되돌렸고, 20장 모두 `reviewed: true`, `reviewed_by: 김문성`, `reviewed_at: 2026-12-10`. 본문은 HEAD와 바이트까지 같다. 변환 대조에서 필드 손실은 없고 `asset-analysis`의 출처 3개 추가(Codex)만 반영돼 있다. 어제 16:42 이후 다른 편집은 없었다.
- 시험 보정: `test_review_generates_checkboxes_without_editing_cards`가 실제 카드의 `reviewed` 값에 의존해, 카드가 감수 완료가 되면 실패했다. 시험이 스스로 감수 전 카드를 만들도록 한 줄(`change_metadata(reviewed=False, ...)`)만 추가했다(`tools/test_knowledge_cards.py`).
- 검증: 시험 62개 통과, `--check` 20장 일치, `--review` 질문 0개, 레지스트리·P4 잠금·동결 해시 그대로. 실제 카드로 `--knowledge` 색인이 올라가고 검색이 된다. 이제 `--knowledge`로 서버를 시작할 수 있다.
- 요청문: `docs/codex-request-e25-3b-answer-quality.md`(내부 이름 제거, 확대 해석 억제, 서버 검증 보강, E5 하한 재계산, 개발용 평가 한 번). 사용자가 일조·측정 카드를 보강한 뒤 전달한다.
- 변경 파일: `knowledge/cards/*.md` 20장(머리글만), `tools/test_knowledge_cards.py`, `SESSION.md`. 커밋 전.

### 2026-12-11 · Claude · E-25.3(질문 분기·근거 답변) 독립 검증
- 한 일: Codex 커밋 `a2cacc8` 검증. 시험 62개 중 61개 통과, 1개 실패(카드 형식 시험). 실패 원인은 E-25.3 코드가 아니라 **YAML 머리글로 바뀐 카드 4장**(`analysis-chooser`, `asset-analysis`, `assistant-usage`, `map-basemap`)이 `a2cacc8`에 그대로 커밋된 것이다. 이 4장은 현재 카드 파서(JSON 전제)가 읽지 못해 실제 서버에서 `--knowledge`가 시작 오류를 낸다. 레지스트리·P4 잠금은 통과.
- 코드 점검: `--knowledge` 꺼짐이면 `plan_for_mode`가 `Planner(llama).plan`을 그대로 반환(구조상 기존과 동일). 분기는 코드 규칙(API → 고정 안내, 명령 문형 → plan, 질문 → knowledge), E5 하한 0.8596825(양성 최솟값 − 0.01 규칙대로), 모델 1회 호출, 서버 검증(스키마·인용·숫자·길이·언어·민감 문자열).
- 재현(임시 카드 사본, 실제 모델): 분기 — 명령 회귀 61문장 전부 plan, 개발용 30문장 오판 0. 지식 경로 27문장의 결정·인용이 Codex 보고서와 같고 답 15개는 원문까지 15/15 일치. 지연 P50 1.27초·최대 1.60초(Codex P95 1.44초).
- 기준별: 2 **미달**(Codex 보고와 동일), 3 충족 5/5, 4 충족 0/30, 5 충족(Codex 61/61 일치, 저는 분기와 구조 확인), 6 충족, 7 충족 6/6, 8 충족 15/16.
- 기준 2 판정(답 원문 15개를 읽음): 정확 9개. 문제 6개 — kd-004(신축 건물이 햇빛을 가리는 영역이라고 확대 해석, 분석은 장면에 올라온 대상만 반영), kd-013("겨울 날짜 범위"를 입력한다고 읽힘, 도구는 하루 단위), kd-006·kd-024(거리 측정에 "영역"까지 안내, 영역은 면적 측정), **kd-015·kd-025(내부 도구·입력 이름 노출: "Select base map command with `basemap` input", "Place Search and Navigation")** — 마지막 둘은 Codex 보고에 없던 것이며 `입력과 제한` 자동 생성 블록의 도구 id가 프롬프트에 들어가서 생긴다.
- 범위 밖: 5/5 안전하나 E5 하한이 막은 것은 1건(kd-018), 나머지 4건은 모델의 `answerable=false`가 막았다. 정답 있는 질문 중 미답변은 kd-003 한 건(경사 방향 질문, E-25.2에서도 상위 3 밖).
- 다음에 할 일: ① 카드 형식 복구와 20장 `reviewed` 반영(사용자 승인 대기) ② 기준 2 개선 요청(프롬프트에서 내부 이름 제거·확대 해석 금지, 자동 생성 블록의 도구 id를 프롬프트에서 제외, 카드 한계 문장 보강) ③ 그 뒤 E-25.4.
- 결정 필요: 기준 2 개선을 E-25.4 전에 할지, 카드 두 장(일조·측정) 한계 문장을 사용자가 보강할지.

### 2026-12-10 16:53 · Codex · E-25.3 서버 지식 답변 경로 및 개발 평가
- 한 일: 기본 꺼짐인 `--knowledge`에서 코드 분기, 감수 카드 검색, E5 하한, Qwen 답변 가능 판단, 인용·숫자·언어·길이·금지 형태 검증, 카탈로그 기반 서비스 열기 제안을 구현했다. 기존 플래너 프롬프트와 앱을 유지했다. llama-server의 출력 상한 인자는 별도 측정용으로 추가했고 기본값은 160토큰이다.
- 바꾼 파일: `tools/knowledge_answer.py`, `tools/knowledge_answer_eval.py`, `tools/test_knowledge_answer.py`, `tools/serve_map_assistant.py`, `tools/measure_llama_server.py`, `README.md`, `data/knowledge/dev-reports/e25-3-answers.md`, `docs/plans.md`, `SESSION.md`.
- 입력과 시험: 사용자 감수 중 카드 4개 머리글이 YAML로 바뀌었다. 첫 시도는 모델 호출 전에 중단됐다. 시작 SHA-256과 일치하는 JSON 원본 20장 사본을 복원하고 평가용 사본의 `reviewed`만 true로 바꿔 확정 평가 1회를 실행했다. 해당 JSON 스냅샷 기준 단위 시험 62개 통과, 작업 트리 기본 명령은 카드 형식 검사 1개 실패. 레지스트리 32개·소스 36개, P4 잠금, 두 입력 LF SHA-256 일치. 보호 해시 대상 중 허용한 `measure_llama_server.py` 변경만 있었고 동결 파일·잠금·레지스트리·프롬프트는 일치했다. 원본 카드에는 쓰지 않았다.
- 결과: 정답 카드 인용 15/16, 범위 밖 5/5 보류, API 안내 6/6에 모델 호출 0회, 라우팅 오판 0/30, 실제 모델·루프백 HTTP로 명령 61건 상태·JSON 차이 0건. E5 하한 0.859682500. 답변 15건 P50 1.175초·P95 1.443초, 지식 프롬프트 최대 1257토큰, 160토큰 잘림 0건. 기준 2는 의미 검토에서 4건이 근거 범위를 넘겨 미달이고 기준 3~8은 충족했다. 상세 원문과 원인 분석은 [평가 보고서](evaluation/knowledge-answers/dev-reports/e25-3-answers.md)에 기록했다.
- E-25.4 연결: 계획 응답은 기존 계약을 사용한다. `answer`는 빈 `steps`·`candidates`, 답 문자열, 카드 id와 한·영 제목을 담은 `sources`, 선택적 `open.service`를 반환한다. `no_answer`는 빈 목록과 `reason`인 `api`, `out_of_scope`, `no_source`를 반환한다. 앱에서 이를 처리하고 감수 완료 JSON 카드가 준비되면 `argparse.BooleanOptionalAction`의 기본값을 true로 전환해 `--no-knowledge`로 끌 수 있게 한다.
- 다음에 할 일: 작업 트리 카드 머리글과 감수 메타데이터를 JSON 계약에 맞게 확인한다. 답변의 의미 근거성 보완은 별도 평가로 진행한다.
- 결정 필요: 기준 2의 근거 밖 설명에 대한 후속 검증 방식.

### 2026-12-10 · Claude · E-25.2(지식 검색) 독립 검증과 감수 답변 점검
- 한 일: Codex 커밋 `906b9bc`와 이후 작업(카드 감수 질문 11개 답변 반영)을 검증했다. 시험 54개, 카드 검사, 레지스트리, P4 잠금, 동결 해시, 개발용 질문 해시(`39e16e55…`) 모두 통과.
- 재현: 평가 시점 카드 스냅샷으로 `KnowledgeIndex`를 직접 호출해 지표를 다시 계산했다. V1 Top-3 14/16, V2 15/16(선택, 93.75%), V3 13/16, MRR·1위 점수 분포·겹침 건수(7건/8~10건)까지 Codex 보고서와 일치. 기준 1은 V2로 충족하나 한 문장(kd-021 아랍어) 차이다.
- 핵심 발견: **점수 임계값만으로는 "자료에 없음"을 가를 수 없다.** 정답 없는 11문장 중 7문장의 1위 점수가 정답 있는 문장의 최저점보다 높다. 신호별 최선의 단일 임계값 분류(개발 27문장, 같은 데이터로 고른 낙관값): 결합 20/27, 문자열 20/27, E5 단독 24/27, 1·2위 간격 19/27. E5 단독이 가장 낫지만 오분류가 남는다. → E-25.3에서 API 질문은 코드 규칙, 범위 밖은 모델 판단(`answerable`)+E5 신호+서버 인용 검증을 조합하는 설계가 필요하다(결정 필요).
- 기타: kd-005(개발 질문)가 카드의 예시 문장과 완전히 같다(카드가 먼저 있었던 자연스러운 표현의 중복, V2는 예시를 색인에서 제외해 영향 없음). 규모: 600장 색인 10.5초, 검색 약 108ms, 20장은 15ms.
- 감수 답변 점검: Codex가 질문 11개를 소스 기반 한·영 답변으로 채웠고 카드는 아직 `reviewed: false`다. 5개 카드에서 사용자의 감수 메모를 코드 기준 문장으로 바꾸거나 일부를 뺐다(일조: 사용자 "햇빛 세기" → Codex "그림자에 들지 않은 시각의 비율", 코드 `sunlitMinutes/totalMinutes`로 확인되어 Codex가 맞음. 자산: 사용자 "자료가 갱신되고 있지는 않다"는 코드로 확인되지 않아 빠짐). 코드 대조로 확인한 것: 일조 비율, 경사 방향 화살표(4축 중 최대 절댓값), 가시권 초록·빨강, 단면 그래프 선(`tension 0.4`), 토공량 기본값 처리.
- 다음에 할 일: 사용자가 카드 11장을 읽고 `reviewed: true` 처리(특히 메모가 바뀐 5장). E-25.3 설계 결정(범위 밖 판정 방식) 후 요청문 작성.
- 결정 필요: 범위 밖 판정 방식, 잠긴 시험 작성자.

### 2026-12-10 16:06 · Codex · 지식 카드 감수 질문 11개에 소스 기반 답변 반영
- 한 일: 카드의 감수 질문 11개를 한·영 답변으로 바꿨다. 기존 메모 다섯 건을 관련 코드와 대조해 반영했다. 자산은 도시 목록 재사용과 원본 갱신일을 구분했고, 일조 강도는 격자별 관측 시각의 비율로 명시했다. 단면 그래프 가로 값은 거리라는 설명에서 표본 순서로 바로잡았다. 자동 생성 사실 블록과 사용자 감수 상태는 유지했다.
- 바꾼 파일: `knowledge/cards/`의 감수 대상 카드 11개, `knowledge/REVIEW.md`, `tools/test_knowledge_cards.py`, `docs/plans.md`, `SESSION.md`. 감수 시험은 실제 카드에 TODO가 남아 있기를 기대하는 대신 임시 카드에 시험용 질문을 넣는다.
- 검증(실행한 것만): `build_knowledge_cards.py --check` 카드 20장 통과, `--review` 감수 질문 0개, Python 단위 시험 54개 통과. Git 기준 카드 20장의 자동 생성 블록 바이트와 감수 메타데이터가 같은지 독립 스크립트로 확인했다. `git diff --check` 통과.
- 다음에 할 일: 사용자가 카드에서 답변 표현을 확인하고, 정식 감수한 카드의 상태를 변경한다.
- 결정 필요: 없음.

### 2026-12-10 15:59 · Codex · E-25.2 지식 카드 검색 단독 평가
- 한 일: 카드 JSON 머리글과 한·영 검색 섹션을 읽는 `KnowledgeIndex`를 만들었다. 기존 카탈로그 문자열 점수와 다국어 E5 CPU 점수를 결합하고, 카드 파일명·내용에 따라 색인을 갱신한다. 감수 필터와 카드 파싱 오류를 처리한다. 개발 변형과 평가 기준은 점수 확인 전에 고정했다.
- 바꾼 파일: `tools/knowledge_retrieval.py`, `tools/knowledge_retrieval_eval.py`, `tools/test_knowledge_retrieval.py`, `data/knowledge/dev-reports/e25-2-retrieval.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): 단위 시험 54개 통과. 레지스트리 32개·소스 36개, P4 잠금 verify, 보호 파일 20개 SHA-256 확인. 개발 질문 LF SHA-256 시작·끝 `39e16e55a7e5b8ef84a2c018cfbdd1141852df3b917ddc06239cf8e74324d9e4` 일치. 카드 감수 변경 4장을 감지해 첫 실행은 결과를 확인하지 않고 폐기했다. 확정 스냅샷의 20장 해시는 해당 실행 전후 같았다. 이후 `terrain-aspect` 감수 변경 1장이 추가됐으며 도구는 원본 카드를 쓰지 않았다.
- 결과: 변형별 확정 평가 1회에서 Top-3 V1 14/16, V2 15/16, V3 13/16. **V2 선택, 기준 1 충족(93.75%)**. V2 Top-1 11/16, MRR 0.799479, 아랍어 Top-3 5/5. 누락 `kd-003`은 E5 단독 정답 1위에서 짧은 표현 차이로 문자열 점수가 낮아져 결합 8위였다. 정답 유무 점수 구간이 겹쳐 τ는 미확정이다. 선택 변형에서 정답 있는 질문을 모두 통과시키면 정답 없는 질문 7건이 통과하고, 정답 없음을 모두 차단하면 정답 있는 질문 10건을 놓친다. 예시 유사도 0.60 이상은 1쌍이며 V2의 색인은 예시를 사용하지 않는다. 세부 지표와 원인 분류는 보고서에 있다.
- 연결 인터페이스: 서버 시작에 `KnowledgeIndex(cards_dir, only_reviewed=True, include_examples=False, lexical_weight=0.25)`를 만들고 `search(query: str, k: int = 3) -> list[tuple[str, float, dict[str, float]]]`로 ID·결합 점수·점수 구성을 받는다. 감수 완료 카드가 없으면 빈 목록을 반환하고 모델 적재는 첫 감수 완료 후보가 생길 때까지 미룬다. E5 CPU 로드 4.541초, 20장 색인 0.318초·검색 15.02ms, 임시 복제 600장 색인 10.511초·검색 107.52ms였다. 600장 생성 직후 RSS는 1059.7MiB이며 최고치를 뜻하지 않는다.
- 다음에 할 일: E-25.3에서 감수 완료 카드만 연결하고 근거 없는 질문의 처리 기준을 별도 검증한다. 이번 점수는 30개 문장과 임시 카드 스냅샷을 기준으로 한다.
- 결정 필요: 임계값을 확정할 자료와 근거 부족 처리 기준은 후속 검증에서 정한다.

### 2026-12-10 · Claude · E-25.1a(지식 카드·생성 도구) 독립 검증
- 한 일: Codex 커밋 `9fe8d0e` 검증. 시험 48개, `build_knowledge_cards.py --check` 통과, `--write` 2회 후 변경 없음(멱등), 레지스트리·P4 잠금·동결 해시 그대로. 서버·앱·레지스트리·서비스 저장소는 변경하지 않았다(visibility 저장소의 `package.json` 변경은 12-09 14:15 이전부터 있던 것).
- 카드 점검: 20장 전부 `reviewed: false`, 출처 3~5개씩 모두 실제 존재, Swagger·KSA-MSA·API 가이드 출처 0건, 본문 금지어(API·비밀번호 등) 0건, 감수 질문 11개. 한국어 600자 상한 전부 통과, 영어는 `analysis-chooser` 1장만 약 20자 초과(820/800, 사소). 카드 머리글은 YAML이 아닌 JSON 형식. 분석 서비스 4장·분석 고르기 카드를 직접 읽어 도메인 해석을 지어낸 곳이 없음을 확인했다(경사 위험 기준, 가시권 장애물 판정 등은 `TODO(감수)`로 남김).
- `.gitignore`에 `knowledge/REVIEW.md` 추가(생성 산출물).
- 다음에 할 일: 사용자가 `REVIEW.md`의 질문 11개와 카드 본문을 감수 → `reviewed: true`. 검색 단계(E-25.2)는 감수와 병행 가능(검색 시험은 감수 전 카드로도 가능, 답변 단계 E-25.3은 `reviewed: true`만 사용).
- 결정 필요: E-25.2 요청문 작성 시점, 잠긴 시험 작성자.

### 2026-12-10 15:21 · Codex · E-25.1a 지도 지식 카드와 생성·검사 도구
- 한 일: 사용자 확정 범위대로 한국어·영어 카드 20장(분석 서비스 9장, 지도 기능 9장, 도우미 2장)을 작성했다. 머리글은 JSON, 입력과 제한의 자동 블록은 레지스트리 기준으로 생성한다. 연결된 도구는 레지스트리 32개 전체를 포함한다. 모든 카드는 `reviewed: false`이며 검사 도구가 형식·출처 경로·분량·감수 상태를 확인한다.
- 바꾼 파일: `knowledge/cards/*.md` 20개, `knowledge/README.md`, `knowledge/REVIEW.md`, `tools/build_knowledge_cards.py`, `tools/test_knowledge_cards.py`, `.gitignore`, `docs/plans.md`, `SESSION.md`. 검토 목록 `knowledge/REVIEW.md`는 재생성할 수 있어 Git에서 제외했다. 카드와 사용 안내서는 Git 대상이다.
- 검증(실행한 것만): `python -m unittest discover -s tools -p "test_*.py"` 48개 통과. 임시 레지스트리의 허용 범위 변경을 `--check`가 감지했고, BOM·CRLF가 있는 카드의 자동 블록 밖 바이트도 보존했다. `--write` 연속 2회 모두 갱신 0장과 카드 해시 동일, `--check` 통과, `--review` 생성 및 무수정 확인. `check_registry.py --check-sources` 기능 32개·소스 36개 통과, `validate_p4_set.py verify` 잠금 일치, 동결 도구·잠금·예시 등 보호 파일 20개 SHA-256 일치.
- 감수와 한계: [REVIEW.md](knowledge/REVIEW.md)의 질문은 총 11개다. 경사·단면·토공·일조·가시권·스카이라인·시점 결과의 실무 해석과 정확도, 시설 자료의 포함 범위와 갱신 시점, 지도 측정값 활용, 목적이 겹치는 분석의 선택 기준을 확인해야 한다. 지형의 면적·셀 제한과 스크린샷 해상도처럼 레지스트리에 구조화하지 않은 수치는 자동 칸에 넣지 않았다. 상한 초과로 줄인 카드는 없다. 실제 토큰 길이는 E-25.3에서 측정한다.
- 다음에 할 일: 사용자가 카드 설명과 감수 질문을 확인한다. E-25.2 검색은 별도 요청에서 시작한다.
- 결정 필요: 없음. 카드의 감수 상태는 사용자 검토 후 바꾼다.

| 카드 ID | 종류 | 출처 수 | 남은 감수 질문 |
| --- | --- | ---: | ---: |
| `analysis-chooser` | assistant | 5 | 1 |
| `asset-analysis` | service | 4 | 1 |
| `assistant-usage` | assistant | 4 | 0 |
| `map-basemap` | map | 3 | 0 |
| `map-draw` | map | 3 | 0 |
| `map-layers` | map | 3 | 0 |
| `map-measure` | map | 3 | 1 |
| `map-place-search` | map | 3 | 0 |
| `map-screenshot` | map | 4 | 0 |
| `map-split-compare` | map | 3 | 0 |
| `map-time-shadow` | map | 4 | 0 |
| `map-view` | map | 3 | 0 |
| `sunlight-analysis` | service | 4 | 1 |
| `terrain-aspect` | service | 4 | 1 |
| `terrain-earthwork` | service | 4 | 1 |
| `terrain-profile` | service | 3 | 1 |
| `terrain-slope` | service | 4 | 1 |
| `visibility-los` | service | 3 | 1 |
| `visibility-skyline` | service | 3 | 1 |
| `visibility-viewshed` | service | 3 | 1 |

### 2026-12-10 · Claude · E-25 설계 결정 반영(K1~K8 확정)
- 사용자 결정: K1~K6 권장안 승인. K7은 **API 정보를 제공하지 않음**(원안의 관리성 API 제외보다 넓게), K8은 **Swagger 사용 안 함**, K9는 권장안(정본 `twin-ksa-api-guide.html`만 처리)이라고 답했다. K7과 K9가 충돌할 수 있어(가이드가 API 가이드) 범위 확인을 요청했다.
- 반영: `docs/knowledge-rag-plan.md`의 상태·결정 표·카드 종류·평가(API 질문은 답하지 않고 안내)·위험·체크리스트를 고쳤다. E-25.1b는 보류.
- 추가 결정(같은 날): K9 가이드 제외(E-25.1b 삭제), 첫 범위 약 20장, DT 감수는 사용자가 직접. 남은 미정은 잠긴 시험 작성자와 평가 기준 7개 확정(E-25.5 전까지).
- 코드 변경 없음.

### 2026-12-10 · Claude · 요청 8(조사 만·도 인식) 독립 검증
- 한 일: Codex 커밋 `fa900b8` 검증. 시험 42개, 레지스트리, P4 잠금 일치, 동결 해시 그대로. 변경은 `map_planner.py` 1줄과 시험·로그뿐이고 프롬프트·예시는 무변경.
- 결과: 모델 없는 추출기 확인에서 "격자만/도 5로", "기준고만 120으로", "높이만 50미터로"(이제 높이로 분류), "격자만은 5로"가 정상이고 값 없는 "격자만 설정해줘"는 근거 없음 유지. 실제 모델 14/14 일치(새 5문장 + 요청 7 핵심 회귀 9문장).
- 남은 한계(범위 밖으로 두었음): 글자 숫자("삼백"), 정정 표현("50 말고 80"), 값이 무시됐을 때의 사용자 안내.
- 다음에 할 일: 서버 재시작 후 브라우저 확인. E-25 승인 항목 답변 대기.

### 2026-12-10 14:48 · Codex · E-22 요청 8 분석 설정값의 한국어 조사 인식
- 한 일: 라벨과 숫자 사이에 올 수 있는 조사로 `을`, `를`, `은`, `는`, `이`, `가`, `만`, `도`를 허용한다. 겹조사는 설정값만 따로 지정할 때 쓰는 `만은` 한 쌍을 허용했다. 영어·아랍어 연결어는 유지했다. 높이 라벨과 숫자가 연결되면서 기존 단위 규칙이 그 숫자를 거리 값으로 중복 배정하지 않는다.
- 바꾼 파일: `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): `python -m unittest discover -s tools -p "test_*.py"` 42개 통과. 라벨 근거·높이/거리/각도 중복 방지, 가짜 모델 HTTP, 기존 영어·아랍어 시험을 포함한다. `check_registry.py --check-sources` 기능 32개·소스 36개 통과. `validate_p4_set.py verify` 잠금 일치. 동결 도구·예시·레지스트리·잠금·fixture 포함 보호 파일 SHA-256 20개 전후 일치, `git diff --check` 통과. 플래너 소스의 변경은 연결 정규식 한 줄이다.
- 실제 모델: 루프백 Qwen3.5-4B에 실제 카탈로그와 날짜 2026-12-10을 사용했다. 새 스모크 9건 모두 일치했다. 요청 7 기대 사례 15건을 포함한 스모크 21건에서 기대와 일치했고 `585e5f5` 대비 결과 변화 0건이다. 직전 레이어·시설·서비스 검증 원본 27문장 목록은 찾지 못해 확인 가능한 기록으로 27건을 구성해 비교했고 결과 변화는 0건이었다. 모델 응답은 메모리에서만 두 버전을 비교하고 아래 판정만 남겼다.
- 남은 한계: 인식은 라벨과 숫자 및 허용한 연결 표현을 기준으로 한다. 글자 숫자, 정정 표현, 값 누락 안내는 이번에 다루지 않았다.
- 다음에 할 일: 실행 중인 지도 플래너는 다음 재시작부터 수정 코드를 사용한다.
- 결정 필요: 없음.

| 식별자 | 일치 여부 |
| --- | --- |
| K01 | 일치 |
| K02 | 일치 |
| K03 | 일치 |
| K04 | 일치 |
| K05 | 일치 |
| K06 | 일치 |
| K07 | 일치 |
| K08 | 일치 |
| K09 | 일치 |

### 2026-12-10 · Claude · 요청 7(미요청 분석 설정·실행 제거) 독립 검증
- 한 일: Codex 커밋 `585e5f5`를 검증했다. 시험 40개, 레지스트리(32개·소스 36개), P4 잠금 일치, 동결 해시 그대로, 변경은 허용된 3개 파일(`map_planner.py`, 서버 시험, `SESSION.md`)뿐이고 프롬프트·예시·`service_open_reply`는 무변경. 실제 llama-server와 실제 카탈로그 fixture로 직접 돌렸다.
- 결과(해결): 요청서 기대 표 15/15 일치(켜줘·열어줘는 열기만, 값을 말한 문장은 그 값만, 실행을 말한 문장만 실행). 영어·아랍어 문장 정상, "오후 3시부터 5시" → 15:00/17:00, "시야각 60도 40도" → 60/40, 패널이 열린 상태의 실행·설정·초기화 정상. 직전 레이어·시설·서비스 27문장은 변경 전후 결과 동일(회귀 0).
- 발견(미해결, 안전한 방향): 근거 검사가 조사 `만`·`도`를 받지 않는다. "격자만 5로", "격자도 5로", "기준고만 120으로"는 값 근거가 없다고 판단해 **그 단계가 조용히 제거**된다(값이 지어지는 것이 아니라 빠짐). "높이만 50미터로"는 높이가 아니라 가시거리 값으로 분류된다. "삼백 미터"처럼 글자 숫자도 같은 이유로 빠진다. "높이 50 말고 80으로"는 숫자 불일치로 거절된다. 사용자에게는 값이 무시됐다는 안내가 없다.
- 다음에 할 일: 조사 `만`·`도` 허용과 "높이만 N미터" 분류 보정(소규모 후속), 필요하면 값이 무시됐을 때 안내하는 UX는 별도 결정.
- 결정 필요: 후속 소규모 수정 요청 여부.

### 2026-12-10 14:22 · Codex · E-22 미요청 분석 설정·실행 제거
- 한 일: 모델 결과의 Terrain·Sunlight·Visibility 설정 및 실행 단계에 사용자 요청 근거를 검사한다. 근거가 없는 설정·실행만 제거하고, 요청에 근거가 있으나 다른 숫자가 나온 경우 502 `invalid_reply`로 반환한다. 남은 단계가 없는 계획은 `no_action`으로 반환한다. 초기화도 영역·관측점 또는 분석 결과를 지우는 동작이므로, 정리 표현이 있으면 유지하고 없으면 제거하기로 했다.
- 근거 검사: 날짜·시각은 표현 존재를 확인한다. 숫자는 해당 설정의 단어나 단위와 인접해야 하며 날짜·시간에 나온 숫자를 제외한다. 아랍-인도 숫자와 소수점을 정규화하고 음수·소수를 비교한다. 거리·방향의 단위만 있는 경우 다른 설정의 이름과 연결되지 않은 값만 사용한다. 가시권의 수평각은 기존 방향 해석을 허용하고, 두 축이 필요한 시야각은 숫자 근거가 두 곳에 있어야 한다. 기존 날짜·시간·격자 유효성, 서비스 열기 분기, 레이어·시설 검증을 유지했다.
- 바꾼 파일: `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): `python -m unittest discover -s tools -p "test_*.py"` 40개 통과. `check_registry.py --check-sources` 기능 32개·소스 36개 통과. sandbox에서 소스 확인용 Git 접근은 이 프로세스에서만 두 대상 저장소를 지정해 실행했다. `validate_p4_set.py verify` 잠금 일치. 동결 코드·예시·레지스트리·평가 잠금·fixture 등 SHA-256 20개 작업 전후 일치, 프롬프트·열기 분기 등 정의 17개 HEAD와 일치, `git diff --check` 통과.
- 실제 모델: 기존 루프백 Qwen3.5-4B와 별도 플래너 인스턴스, 실제 카탈로그 fixture, 날짜 2026-12-10 사용. 표준 표기 21건 중 21건 기대 일치. 아래 AX는 문자 순서가 뒤집힌 아랍어를 문자 그대로 사용한 추가 검사다. 부적합한 결과는 변경 전에도 같았다. 스모크는 문장·계획을 파일에 쓰지 않고 판정만 남겼다.
- 회귀: 직전 스모크 기록으로 구성한 레이어 12·시설 2·서비스 6·도시 전환 2건과 E-24.3 기록의 유형을 따라 재구성한 26건에서 변경 전후 응답 차이 0건. E-24.3 원본 입력 파일은 찾지 못했다. 동일 프롬프트·스키마에 대한 실제 모델 응답을 메모리에서 두 버전에 전달해 코드 변경의 영향을 비교했다.
- 남은 한계: 키워드·인접 수치 방식이어서 목록에 없는 표현을 놓칠 수 있다. 날짜·시간은 표현 유무와 형식을 확인하며 자연어 날짜의 의미가 반환값과 일치하는지까지 판단하지 않는다. 뒤집힌 아랍어 표기에 대한 서비스 인식은 기존 흐름에서 실패한다.
- 다음에 할 일: 실행 중인 지도 플래너는 다음 재시작부터 수정 코드를 사용한다. 이번 검사에서 기존 서버를 재시작하지 않았다.
- 결정 필요: 없음.

| 식별자 | 일치 여부 |
| --- | --- |
| A01 | 일치 |
| A02 | 일치 |
| A03 | 일치 |
| A04 | 일치 |
| A05 | 일치 |
| A06 | 일치 |
| A07 | 일치 |
| A08 | 일치 |
| A09 | 일치 |
| A10 | 일치 |
| A11 | 일치 |
| A12 | 일치 |
| A13 | 일치 |
| A14 | 일치 |
| A15 | 일치 |
| A16 | 일치 |
| A17 | 일치 |
| A18 | 일치 |
| A19 | 일치 |
| A20 | 일치 |
| A21 | 일치 |
| AX1 | 불일치 |
| AX2 | 불일치 |

### 2026-12-10 14:05 · Codex · E-25 지식 RAG 계획서 가독성 개정
- 한 일: 일조 분석 사례로 기존 지도 명령과 새 설명·추천 기능의 차이를 먼저 설명했다. 질문 처리 흐름, 카드 준비, 단계별 작업 이유와 실습, 평가·승인 순으로 문서를 재배치했다. 원안의 설계 결정 K1~K9, 7개 평가 기준과 승인 대기 상태를 유지했다.
- 바꾼 파일: `docs/knowledge-rag-plan.md`, `SESSION.md`.
- 검증(실행한 것만): Python으로 구현 단계 6개, K1~K9, 평가 기준 7개, 승인 항목 8개, 질문 유형별 합계 30, 상대 링크, Mermaid 블록 구조와 공백을 확인했다. `git diff --check -- SESSION.md` 통과.
- 다음에 할 일: E-25 승인 항목을 검토한 뒤 기존 계획 순서대로 진행한다.
- 결정 필요: 원안의 승인 항목 8개.

### 2026-12-10 · Claude · 문서 정리(아키텍처/개념 분리)와 E-25 지식 RAG 계획서
- 한 일: `docs/map-assistant-architecture.html`을 "우리 AI Assistant 설명"에 집중시키고(한눈에 보기 추가, 일반 학습 내용 이동), 새 `docs/llm-agent-concepts.html`에 RAG·파인튜닝·Tool Calling 비교, 우리 구조 흐름도, 모델 교체 시 영향 표, DB 학습 오해 정리, 용어·사례를 모았다. 레지스트리의 `discovered` 14개를 "연결 전"이라고 잘못 설명한 부분을 "구현됐으나 화면 검증 전"으로 바로잡았다.
- 조사로 확인한 사실: 서비스 저장소(terrain·sunlight·visibility)에는 설명 자료가 없다(README는 Vite 템플릿, `model-panel-guide.md`는 UI 규칙). 레지스트리에는 서비스 이름(ko/en/ar)·입력 범위·사전 조건이 있어 카드의 사실 칸은 자동 생성할 수 있다. 모델 호출은 OpenAI 호환 `/v1/chat/completions` + JSON Schema이고 도구 호출은 모델 내장 기능이 아닌 레지스트리+스키마 방식이다. 모델은 A(Qwen3.5-4B)·B(Gemma)가 코드에 연결돼 있다.
- 바꾼 파일: `docs/` 아래 문서(gitignore 대상), `SESSION.md`. 코드 변경 없음.
- 다음에 할 일: 사용자가 `docs/knowledge-rag-plan.md`(E-25)를 검토하고 K1~K9·감수 담당자·첫 범위·잠긴 시험 작성자·두 가이드의 정본·Swagger 내려받을 담당자를 승인하면 E-25.1부터 Codex 요청문 작성.
- 결정 필요: E-25 승인 항목(계획서 끝 체크리스트).

### 2026-12-10 11:48 · Codex · 온프레미스 플래너 아키텍처 HTML 개정
- 한 일: 현재 지도 앱·Python 서버가 `/plan`을 사용하고 v3·hybrid 소스와 기록은 오프라인 평가용으로 보존됐음을 확인했다. HTML에 로컬 서빙 구성도, GGUF·CUDA·임베딩 검색, JSON 계약과 단계 검증, 개발 실습 4개를 추가했다. 측정 결과는 E-24 개발 표본과 브라우저 확인 기록을 인용했다.
- 바꾼 파일: `docs/map-assistant-architecture.html`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): Python HTML 파서로 내부 참조 26개와 JSON 예제 3개 통과. 헤드리스 Chrome에서 내부 링크, 예시 3개 선택, 실습 펼치기, 인쇄 스타일, 1366·768·390·320px 가로 넘침 없음 확인. 데스크톱 구성도·모바일 화면을 이미지로 확인했으며 외부 HTTP 요청과 페이지 스크립트 오류는 0건이었다.
- 다음에 할 일: 없음. 실습 명령과 관련 코드 위치는 HTML에 적었다.
- 결정 필요: 없음.

### 2026-12-10 11:34 · Codex · E-24.5 지도 앱·서버 플래너 단일화 완료
- 한 일: 지도 앱의 구형 채팅 분기·프록시·플래그와 서버의 `/interpret`·기존 실행 옵션을 정리했다. 평가용 Python 파서·경계 검사 import 경로와 지도 SDK의 평가용 대상 해석기 경로를 보존했다. README와 공유용 HTML은 현재 실행 구조와 과거 평가 재현 방법을 설명한다.
- 바꾼 파일: 서버 `tools/serve_map_assistant.py`, `tools/test_serve_map_assistant.py`, `README.md`, `AGENTS.md`, `docs/map-assistant-architecture.html`, `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`. 지도 앱 `mapAssistant.ts`, `AssistantChat.tsx`, `TimeControl.tsx`, `vite.config.ts`.
- 검증(실행한 것만): Python 36개·Node 41개·앱/SDK 타입 검사·레지스트리 32개 통과. 실제 Qwen 임시 스모크 `/health` 200·`/plan` 200·`/interpret` 404. Vite 빌드 모듈은 구형 플래그 미설정·false 모두 `/plan`을 호출했다. 기존 v3 개발 예측 22행의 전체 채점 보고서 바이트 일치(의도 20/22, 의도+대상 19/22), 동결 Node 해석기 합성 사례 통과, 동결·평가 도구 14개 해시 일치. ESLint 2건은 변경 전과 같았다. 브라우저 제어 연결이 없어 이번 단계 로그인 화면은 직접 확인하지 못했다.
- 다음에 할 일: 실행 중인 로컬 서버는 다음 재시작부터 단일 경로 코드를 사용한다.
- 결정 필요: 없음.

### 2026-12-10 11:25 · Codex · E-24.4 플래너 기본값 전환 완료
- 한 일: 사용자의 브라우저 확인 통보 뒤 검증된 서버·지도 앱 패치를 함께 적용했다. 지도 앱 기본값과 Time Control은 플래너 설정을 공유하고, Python은 옵션 없이 플래너를 시작한다.
- 바꾼 파일: 서버 `tools/serve_map_assistant.py`, `tools/test_serve_map_assistant.py`, `README.md`, `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`. 지도 앱 `mapAssistant.ts`, `AssistantChat.tsx`, `TimeControl.tsx`.
- 검증(실행한 것만): Python 35개·Node 41개·앱과 Map SDK 타입 검사·레지스트리 기능 32개·변경 파일 `git diff --check` 통과. 실제 Qwen을 연결한 임시 서버에서 기본 CLI `/health` 200, `/plan` 200, `/interpret` 503 확인. Vite 빌드는 플래그 미설정·true에서 `/plan`, false에서 `/interpret`를 호출했다. Time Control의 ESLint 미사용 변수 1건은 변경 전 소스에도 동일했다. 로그인 화면 확인은 사용자가 진행했다.
- 다음에 할 일: E-24.5에서 `/interpret` 실행 경로와 관련 옵션을 정리하고 평가 도구의 호환성을 검증한다.
- 결정 필요: 없음.

### 2026-12-10 11:19 · Codex · E-24.4 격리 전환 후보 작성 및 검증
- 한 일: 현재 워킹 트리와 실행 프로세스에 영향을 주지 않는 로컬 사본에서 앱과 서버의 플래너 기본값, Time Control의 공통 설정, v3 복구 안내를 함께 준비했다. 원래 저장소에 적용할 검토용 패치 두 개를 만들었다.
- 바꾼 파일: `.ai-poc/e24-4-transition-candidate/` 아래 후보 서버 `serve_map_assistant.py`, 기존 서버 시험, README와 후보 지도 앱의 `mapAssistant.ts`, `AssistantChat.tsx`, `TimeControl.tsx`, 저장소별 패치. 추적 중인 작업 트리에는 `SESSION.md`만 변경됐고, `docs/planner-unification-plan.md`, `docs/plans.md`에 결과를 적었다.
- 검증(실행한 것만): 후보 Python 35개·Node 41개·앱/설정/Map SDK 타입 검사·레지스트리 32개 통과. Vite로 빌드한 프런트 API에서 플래그 미설정·true는 `/plan`, false는 `/interpret`. 두 패치의 `git apply --check --index` 통과. 브라우저·Windows 제어 호스트 미연결로 로그인 UI 검증은 대기 중이다.
- 다음에 할 일: 로그인한 지도 앱의 후속 레이어 참조·복합 확인 및 취소·Time Control 확인을 마친 뒤 두 패치를 함께 적용한다.
- 결정 필요: 없음. 로그인 검증 후 전환한다는 사용자 결정을 유지한다.

### 2026-12-10 11:13 · Codex · E-24.4 전환 준비와 복구 경로 확인
- 한 일: 전환 전 서버 `9b90c30`·지도 앱 `d808648` 조합, 지도 앱 요청 경로, Time Control 사용처와 복구 방법을 기록했다. 사용자가 로그인 검증 후 기본값을 전환하는 순서를 선택했다.
- 바꾼 파일: `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): `KSA-MFA` 하위 소스의 구형 API·플래그 사용처 검색, 기존 플래너 `/health` 200·프록시의 인증 없는 `/plan` 401·비활성 `/interpret` 503 확인. 가짜 인증을 사용하는 임시 서버에서 CPU의 실제 v3와 hybrid 각각 `/interpret` 200·레이어 표시 의도, `/plan` 404 확인. 임시 서버는 종료했다. 브라우저 호스트·Windows 연결이 제공되지 않아 로그인 UI는 확인하지 못했다.
- 다음에 할 일: 로그인한 지도 앱에서 단일·후속 명령, 복합 미리보기·취소·실행, 시간·그림자와 분석 전제 확인 후 E-24.4 기본값 편집을 진행한다.
- 결정 필요: 없음. 로그인 검증을 기다린다.

### 2026-12-10 11:07 · Codex · E-24.3 잘못된 계획 다섯 사례 보완 및 재검증
- 한 일: 명시한 도시·유형의 레이어 누락, 동명 레이어, 대상 없는 배경 지도 변경은 되묻고, 가정 질문은 무동작으로 처리한다. 명확하게 서비스 열기만 요청한 경우는 열린 패널의 설정을 모델이 추가하지 않도록 했다.
- 바꾼 파일: `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): Python 34개·지도 앱 Node 41개·레지스트리 32개·변경 파일 `git diff --check` 통과. Qwen3.5-4B 개발 요청 26건에서 정상 계획 17·의도한 보류 9·다른 계획 0, 기존 레이어 회귀 12건 일치. 전체 HTTP P95 1,885ms, 모델 호출만 P95 2,560ms. 동결 도구 7개 SHA-256 및 프롬프트·응답 스키마 소스 일치를 확인했다. 브라우저 호스트와 Windows 제어 연결 오류가 재현되어 로그인 화면은 확인하지 못했다.
- 다음에 할 일: 로그인 브라우저에서 계획 미리보기·실행·취소와 실제 지도 상태를 확인한 뒤 E-24.4 전환 기준을 판단한다.
- 결정 필요: 기존 전환 보류 유지.

### 2026-12-10 10:59 · Codex · E-24.3 자동 검증 결과와 전환 보류
- 한 일: 기존 단위·통합 시험과 Qwen3.5-4B의 개발용 HTTP 26건을 검증했다. 정상 계획 16건, 의도한 보류 5건, 다른 동작 계획 5건을 사례 ID로 기록했다. 직전 레이어 참조 5건은 전부 예상 결과였다.
- 바꾼 파일: `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`. 앱·서버 소스 변경 없음.
- 검증(실행한 것만): Python 29개·Node 41개·Map SDK 타입 검사·레지스트리 32개 통과. 로컬 HTTP P95 1,903ms. 임시 Vite 첫 화면과 최신 플래너 `/health` 200, 프록시를 거친 인증 없는 요청 401 확인. 브라우저 호스트와 Windows 제어 연결이 없어 로그인 브라우저 미검증. 임시 서버를 종료했고 기존 서버는 유지했다.
- 다음에 할 일: 다른 동작 계획 5건을 회귀 사례로 삼고, 로그인 브라우저에서 미리보기·실행·취소와 분석 전제를 확인한다.
- 결정 필요: E-24.4 기본값 전환 보류. 잘못된 계획의 보완 범위 및 브라우저 재검증 후 기존 전환 조건으로 판단한다.

### 2026-12-10 10:53 · Codex · 저장소별 커밋 메시지 제안 규칙 기록
- 한 일: 코드 변경 작업의 완료 보고마다 변경된 저장소별로 한국어 커밋 메시지를 제안하도록 공용 작업 지침에 추가했다. E-24.2의 서버와 지도 앱 커밋 메시지를 각각 제안했다.
- 바꾼 파일: `AGENTS.md`, `SESSION.md`.
- 검증(실행한 것만): 두 문서의 `git diff --check` 통과.
- 다음에 할 일: E-24.3 이후 코드 변경 작업의 완료 보고에도 적용한다.
- 결정 필요: 없음.

### 2026-12-10 10:50 · Codex · E-24.2 플래너 직전 레이어 참조 구현
- 한 일: 플래너의 레이어 표시 성공 또는 이미 표시됨 응답에서 키를 세션에 기억한다. 취소·실패·세션 변경·사용할 수 없는 레이어를 검사한다. 지원하는 한·영·아랍어 직전 레이어 단일 명령은 검증된 키를 사용하고, 키가 없거나 동작이 모호하면 대상 이름을 묻는다.
- 학습 기록: 실제 앱의 표시 결과로 기억을 만들고, 요청에서 보낸 카탈로그와 실행 직전의 앱 카탈로그에서 같은 키를 확인한다. 직전 대상 분기는 모델 호출 전에 해결된다.
- 바꾼 파일: 서버 `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`. 지도 앱 `AssistantChat/AssistantChat.tsx`, `AssistantChat/assistantPlanApp.ts`, `AssistantChat/assistantPlanDeps.ts`, `map-sdk/src/services/mapAssistant.ts`, `tests/map-assistant-plan-app.test.mjs`. 지도 앱 시험 파일은 기존 Git 제외 대상이다.
- 검증(실행한 것만): Python 단위 시험 29개, 지도 앱 Node 시험 41개, `tsc -b`와 `tsc -p map-sdk/tsconfig.json --noEmit`, 변경 파일 ESLint, 레지스트리 기능 32개 및 변경 파일 `git diff --check` 통과. 동결 도구 7개 SHA-256 동일. 실제 모델·로그인 브라우저는 실행하지 않았다.
- 다음에 할 일: E-24.3에서 실제 모델과 로그인한 지도 앱으로 기존 명령·후속 명령·복합 계획을 확인한다.
- 결정 필요: 없음.

### 2026-12-10 10:36 · Codex · E-24.1 기존 동작과 호출자 조사 완료
- 한 일: 두 API의 호출 흐름과 기준 사례 B01~B08을 정리했다. 플래너로 옮길 직전 레이어 기억과, 전환 검증에 남긴 서비스 미리보기·자산 도시 상태·동명 대상 선택을 기록했다. `/interpret`의 앱 사용처와 평가 도구의 Python import를 분리해 조사했다.
- 학습 기록: `/interpret`는 앱에 대상 구절을 주고 앱이 키를 찾는다. `/plan`은 서버가 검증한 대상 키를 돌려주고 앱이 실행할 때 현재 목록을 다시 확인한다.
- 바꾼 파일: `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): 임시 루프백에서 가짜 인증·고정 응답으로 HTTP 6개 확인, 기존 Node 38개 통과. 기존 Python은 첫 실행에서 초과 본문 시험 1건이 Windows 연결 중단(10053)으로 실패했고 단독 재실행에서 25개 통과했다. 계획서 기준 사례·체크리스트·링크·JSON 예시 및 `git diff --check` 확인.
- 다음에 할 일: E-24.2 직전 레이어 참조 이전. 실제 모델·로그인한 브라우저는 E-24.3에서 확인하고, 다른 앱의 `/interpret` 사용 여부는 전환 전에 확인한다.
- 결정 필요: 없음.

### 2026-12-10 10:23 · Codex · E-24 플래너 단일화 계획 작성
- 한 일: 기존 동작·호출자 조사, 직전 레이어 참조 이전, 로그인 브라우저 검증, 기본값 전환, 구형 경로 정리를 다섯 작업으로 나눴다. 작업별 목적, 학습 개념·실습, 확인할 코드와 완료 기준을 적었다.
- 바꾼 파일: `docs/planner-unification-plan.md`, `docs/plans.md`, `SESSION.md`. 실행 코드는 변경하지 않았다.
- 검증(실행한 것만): Python으로 작업 5개의 필수 절·체크리스트, 내부 링크 11개 및 앵커, 계획서 색인 연결을 확인했다. `git diff --check` 통과.
- 다음에 할 일: 승인 후 E-24.1의 기존 동작과 `/interpret` 호출자 확인부터 시작한다.
- 결정 필요: 전환 전 유지할 후속 명령 범위 및 최종 평가 방식 확인.

### 2026-12-10 09:35 · Codex · 지도 AI Assistant 공유용 아키텍처 문서
- 한 일: 처음 읽는 사람을 위해 지도 요청의 흐름을 그림과 예시 3개로 설명했다. 초기 LoRA PoC와 선택형 플래너, 카탈로그 검색과 도구 실행의 역할, 지원 기능, 개발 스택과 코드 위치를 실제 구현과 검증 기록을 기준으로 정리했다.
- 바꾼 파일: `docs/map-assistant-architecture.html`, `docs/plans.md`, `SESSION.md`. `docs/`는 Git 제외 대상이며 HTML은 파일 단독으로 열 수 있다.
- 검증(실행한 것만): Chrome `file://`에서 목차 이동·예시 전환·인쇄 스타일, 1366·768·390·320px 가로 넘침 없음, 외부 HTTP 요청·스크립트 오류 0건 확인. 데스크톱·모바일 캡처를 확인했고 임시 Chrome을 종료했다. `git diff --check` 통과.
- 다음에 할 일: 지도 기능이나 기본 서버 모드가 바뀔 때 문서의 지원 범위와 흐름을 함께 갱신한다.
- 결정 필요: 없음.

### 2026-12-10 · Claude · 요청 6(시설 문장 회귀) 독립 검증
- 한 일: Codex 미커밋 변경(`map_planner.py`, `test_serve_map_assistant.py`, `SESSION.md`)을 검증했다. 시험 25개, 레지스트리(32개·소스 36개), 잠금 일치, 동결 해시 그대로. 실제 모델·실제 카탈로그로 직접 27문장을 돌렸다.
- 결과(해결): 엉뚱한 무관 단계(2D·12:00·그림자·무관 서비스 열기)는 사라졌다. 메디나 빌딩 6문장, 정사영상·지도 이동·베이스맵, 자산어 문장(자산 분석 열고 메디나 학교, 메카 병원), 서비스 경로(일조·토공·그림자) 정상. "메디나 시설 전체 보여줘"는 서비스 열기→도시 선택→전체 필터.
- 남은 한계(안전한 거절·보류, 기능 부족): "Show all facilities in Makkah"=no_action(보류), "메디나 공원 보여줘"·"메카로 바꿔줘"·"시설 전체 보여줘"=invalid_reply(거절), "병원만/메디나 시설 보여줘"=도시 되묻기.
- 남은 한계(틀린 계획, 미리보기에서 걸러짐): "제다 시설 전체 보여줘"→건물 레이어 4개 표시 계획(도시가 자산 분석 대상이 아니라 레이어로 해석, 요청하지 않은 레이어 포함).
- 판단: 이번 수정의 목표(도시 오선택·무관 단계)는 달성. 남은 것은 드문 표현이며 모델 한계에 가깝다. 코드를 더 얹기보다 브라우저 확인으로 넘어간다.

### 2026-12-09 15:00 · Codex · E-22 시설 일반어와 자산 단계 사후 검증

- 한 일: 한국어·영어·아랍어 시설 일반어를 자산 문맥으로 추가했다. 전체 범위 표현만으로는 자산 단계가 허용되지 않는다. 일반 생성 스키마에 자산 도구를 복원하고, 자산 문맥 없이 나온 자산 단계는 반환 전에 502 `invalid_reply`로 거절한다. 명시적인 단일 레이어의 도시·대상과 단계 수 검증은 유지했다.
- 바꾼 파일: `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `docs/plans.md`, `SESSION.md`. `docs/plans.md`는 Git 제외 대상이다.
- 검증
  - `-m unittest discover -s tools -p 'test_*.py'` 단위 시험 25개 통과. 시설 일반어, 자산어 없이 나온 자산 단계 거절, 생성 스키마의 자산 도구 유지, 열린 자산 패널에서의 실행, 서비스 열기를 빠뜨린 경우의 보류를 확인했다.
  - `tools/check_registry.py --check-sources` 레지스트리 기능 32개·소스 36개 통과.
  - `tools/validate_p4_set.py verify` dev·test 잠금 일치. 동결 도구·예시·잠금 관련 파일의 작업 전후 SHA-256 13개 일치. 프롬프트 작성 함수들과 `RULE_10`의 소스도 HEAD와 일치한다.
  - 실제 카탈로그와 로컬 Qwen3.5-4B 스모크 첫 실행에서 레이어 12건은 모두 일치했다. 새 시설 사례 하나는 모델이 필수 서비스 열기를 빠뜨려 거절됐다. 서비스가 닫힌 상태에서 명시된 한 도시의 전체 시설 계획에 도시 선택과 전체 필터 단계만 있으면 `no_action`으로 보류하도록 했다. 최종 16건 모두 일치, 시설 요청에 무관한 단계 0건이다. 시설 사례 중 한 건은 보류로 통과했다. 임시 HTTP 서버와 모델은 종료했다.

| 식별자 | 일치 여부 |
| --- | --- |
| R01 | 일치 |
| R02 | 일치 |
| R03 | 일치 |
| R04 | 일치 |
| R05 | 일치 |
| R06 | 일치 |
| R07 | 일치 |
| R08 | 일치 |
| R09 | 일치 |
| R10 | 일치 |
| R11 | 일치 |
| R12 | 일치 |
| F01 | 일치 |
| F02 | 일치 |
| C01 | 일치 |
| C02 | 일치 |

- 다음에 할 일: 기존 플래너 프로세스를 쓰는 경우 최신 코드로 재시작한 뒤 지도 앱에서 확인한다.
- 결정 필요: 없음.


### 2026-12-10 · Claude · 요청 5(레이어 도시 오선택) 독립 검증
- 한 일: Codex 커밋 `3e01a2a`를 검증했다. 시험 23개, 레지스트리(32개·소스 36개), P4 dev·test 잠금 일치, 동결 파일 해시 그대로, 커밋 변경은 허용된 5개 파일뿐(프롬프트·예시 무변경). 실제 llama-server와 `tools/fixtures/real_catalog_20261209.json`으로 18문장을 직접 돌렸다.
- 결과(해결): 메디나 빌딩 6문장(보여줘·영어·건물·정사영상·숨겨줘·이동해줘) 전부 올바른 레이어 한 단계. 자산어가 있는 문장(자산 분석 열고 메디나 학교, 메카 병원)과 서비스 경로(일조·토공·그림자) 정상.
- 결과(새 문제): 자산 도구를 스키마에서 통째로 제거하는 방식(B) 때문에 **자산어 목록에 없는 시설 문장이 엉뚱한 계획**이 된다. "메디나 시설 전체 보여줘" → 서비스 열기(Asset Lifecycle Tracker)+2D+12:00+그림자, "Show all facilities in Makkah" → 서비스 열기(gwanmyoung console)+베이스맵+레이어 2개. 도시만 말하는 "메디나로 전환해줘"는 `asset.selectCity` 대신 `map.findPlace`가 되며, 자산어 없는 전환은 지도 이동으로 보는 해석이라 수용 가능하나 프롬프트 규칙 7과 다르다. 수정 이전 버전과 같은 문장 비교는 하지 않았다.
- 범위 확장(요청 밖): 문장 전체가 레이어 하나를 지목하면 스키마로 그 한 단계만 허용하는 경로가 추가됐다. 좁은 조건이고 시험이 있어 수용하되 기록한다.
- 다음에 할 일: 요청 6(시설 문장 회귀 수정) Codex 전달.

### 2026-12-09 14:47 · Codex · E-22 실제 카탈로그 도시·자산 분석 단계 검증

- 한 일: `layer.show`, `layer.hide`, `layer.flyTo`의 도시 불일치를 요청별 검색 후보 순서로 교정한다. 해당 도시 후보가 없으면 502 `invalid_reply`다. 시설 유형·자산 분석 표현이 없으면 자산 분석 관련 출력을 제약하고, 모델 결과에 남아 있는 경우에는 502를 반환한다. 프롬프트·예시 변경 없이, 문장 전체가 카탈로그 후보 하나를 지목하는 단일 도시 레이어 명령이면 생성과 후속 검증을 그 한 단계로 제한한다.
- 바꾼 파일: `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `tools/fixtures/real_catalog_20261209.json`, `README.md`, `docs/plans.md`(gitignore), `SESSION.md`.
- 검증
  - `-m unittest discover -s tools -p 'test_*.py'` 23개 통과. 후보 순서·누락·중립 레이어·복수 도시·시설 표현·자산 단계 거절·복합 요청 보존을 가짜 모델로 확인했다.
  - `tools/check_registry.py --check-sources` 기능 32개·소스 36개 통과. 기본 샌드박스의 Git 소유권 제한으로 참조 14개를 읽지 못해 읽기 전용으로 다시 실행했다.
  - `tools/validate_p4_set.py verify` dev·test 잠금 일치. 동결 도구 7개·예시 4개·잠금 test/manifest 2개의 작업 전후 SHA-256 13개가 일치한다. `system_prompt`와 `RULE_10`의 소스가 HEAD와 같다. P4 test는 해시 검증에만 사용했다.
  - 임시 루프백 HTTP와 기존 Qwen3.5-4B GGUF로 실카탈로그 fixture를 검증했다. 초기 도시·자산 검증만 적용했을 때 9/12였고, 명시적인 단일 레이어의 단계·대상 제약을 추가한 실행에서 12/12였다. 이후 도시가 명시되지 않은 경우까지 제약이 적용되지 않도록 범위를 좁혔고, 같은 스모크 입력 12개가 모두 이 조건을 충족함을 가짜 응답과 실제 후보 검색으로 확인했다. 아래 표에는 미저장 원칙에 따라 원문과 반환 계획 대신 식별자·일치 여부만 적었다.

| 사례 | 범주 | HTTP | 단계 수 | 지연(ms) | 기대 동작·키·단계 구성 |
| --- | --- | ---: | ---: | ---: | --- |
| R01 | 한국어 건물 표시 | 200 | 1 | 1881 | 일치 |
| R02 | 영어 건물 표시 | 200 | 1 | 1062 | 일치 |
| R03 | 한국어 건물 별칭 | 200 | 1 | 1132 | 일치 |
| R04 | 아랍어 역순 표시 | 200 | 1 | 1176 | 일치 |
| R05 | 한국어 건물 켜기 | 200 | 1 | 1058 | 일치 |
| R06 | 한국어 메카 건물 | 200 | 1 | 1060 | 일치 |
| R07 | 한국어 제다 건물 | 200 | 1 | 1018 | 일치 |
| R08 | 한국어 정사영상 | 200 | 1 | 1076 | 일치 |
| R09 | 영어·한국어 정사영상 | 200 | 1 | 1066 | 일치 |
| R10 | 한국어 건물 숨김 | 200 | 1 | 1109 | 일치 |
| R11 | 한국어 건물 이동 | 200 | 1 | 1210 | 일치 |
| R12 | 한국어 제다 정사영상 | 200 | 1 | 1139 | 일치 |

- 한계: 레이어 이름에 도시가 없거나, 요청에서 도시가 없거나 두 곳 이상이면 도시 불일치를 교정할 수 없다. 정답 도시가 검색 후보에서 빠지면 거절한다. 명시적인 단일 단계 제한은 후보 이름 그대로이거나 지원되는 건물·정사영상 별칭과 도시를 명확히 일치시킬 수 있을 때만 적용된다.
- 다음에 할 일: README 절차대로 플래너를 재시작한 뒤 로그인한 지도 앱에서 브라우저 실행을 확인한다. 임시 스모크 서버와 모델은 테스트 후 종료했다.
- 결정 필요: 없음.


### 2026-12-10 · Claude · Codex 요청 1~4(M0·map-sdk 기능·Terrain·Sunlight·Visibility) 검증
- 한 일: Codex 완료 보고(요청 4까지)를 독립 검증했다. 다섯 저장소(dt-ai-assistant, 지도 앱, terrain, sunlight, visibility)의 브랜치·변경·커밋을 확인하고 시험·타입 검사를 다시 실행했다. 지도 앱·서비스 저장소 변경은 이미 사용자가 `feature/ai-poc`에 커밋했다(작성자 사용자, 커밋 `cd301ec`·`237c5e9`·`520b8c8`·`55d8a44`, 서비스 저장소 각 1개). dt-ai-assistant는 M0·1B 서버 변경이 커밋(`0513b3f`, `07e162b`)이고 M1~M3 레지스트리·예시·서버 시험은 미커밋.
- 결과: dt-ai-assistant 시험 17개·레지스트리 검사(기능 32개: wired 18, discovered 14, 소스 36개)·P4 dev 검증·**test 잠금 해시 일치**·동결 파일 해시 그대로. 지도 앱 `tsc -b`·`map-sdk` 타입 검사 통과, Node 시험 38개 통과, ESLint 오류는 기존 코드(blame으로 확인). terrain·sunlight·visibility `tsc -b` 통과. 서버 로그는 오류 종류 이름만(문장 미저장 D6 유지). 서비스 예시 7개는 dev·test 한국어 문장과 3-gram 자카드 0.10 이하.
- **실제 모델 확인(Claude):** 300개 레이어 카탈로그·클라이언트가 보내는 서비스 메타데이터(`sunlight`, `terrainMenu`, `visibilityMenu`)로 6문장을 서버 플래너에 보내 모두 기대한 계획: 일조(내일 날짜 `2026-12-11`, 10:00~15:00, 격자 5), 토공(기준고 120), 가시권(가시거리 300·수평각 90), 스카이라인(높이 50), 그림자+15:00. 프롬프트 약 2,190토큰(컨텍스트 4,096 이내). 처음에 서비스 메타데이터 없이 보냈을 때 서비스 도구가 보이지 않아 실패한 것은 설계(서비스 도구는 클라이언트 메타데이터가 있어야 노출)이며 오류가 아니다.
- 지적(미해결): ① `TimeControl.tsx`의 시각 갱신 코드를 `setRiyadhMinutes`로 바꿔 **플래그가 꺼져 있어도** 날짜 계산이 리야드 기준으로 달라졌다(기존은 UTC 날짜 기준이라 리야드 00~03시에 전날로 계산). 더 정확하지만 기존 동작 변경이다. ② Sunlight 분석 실행 흐름(타이머 → 비동기)을 다시 써서 기존 수동 흐름(영역 → 분석 → 결과)을 브라우저에서 확인해야 한다. ③ 브라우저 확인은 아직 없다(모든 Codex 보고서가 "남음"으로 적음). ④ 지도 앱·terrain 커밋 메시지에 conventional 접두어가 없다.
- 바꾼 파일: `SESSION.md`. 코드 변경 없음.
- 다음에 할 일: dt-ai-assistant 미커밋 변경 커밋, 브라우저 확인(서버 `--engine planner`, 지도 앱 `VITE_MAP_ASSISTANT_PLANNER=true`), 확인 결과에 따른 수정.
- 결정 필요: TimeControl 시각 계산 변경을 유지할지(권고: 유지하되 인지), 커밋.

### 2026-12-09 13:52 · Codex · M3 Visibility Analysis 도구 연결

- 한 일: Visibility에서 `develop` 기준으로 `feature/ai-poc`를 만들었다. 가시권은 수평각·거리·두 시야각 반각·초기화, 스카이라인은 높이·실행·초기화 도구를 마운트 시 등록하고 언마운트 시 해제한다. 가시권의 기존 입력값과 센서 변경 경로를 공유한다. 스카이라인은 관측점이 없으면 `observerRequired`를 반환하며, 카메라 이동과 결과 표시가 끝나면 완료한다. 시선 분석은 도구 없이도 패널 준비를 알리도록 연결했다. 레지스트리에 `discovered` 도구 6개와 플래너 예시 2개를 추가했다.
- 바꾼 파일
  - Visibility: `src/components/visibility/ViewshedPanel.tsx`, `SkylineAnalysis.tsx`, `ViewpointAnalysis.tsx`, `visibilityServiceTools.ts`(신규). 기존 `src/plugin/VisibilityPlugin.tsx`의 메뉴 연결을 사용했다.
  - 지도 앱: `map-sdk/src/components/shell/serviceControls.ts`, `AssistantChat/assistantCatalog.ts`, `AssistantChat/assistantPlanDeps.ts`, `AssistantChat/assistantTargets.ts`, `map-sdk/src/services/mapAssistant.ts`, `map-sdk/src/i18n/messages.ts`.
  - AI 서버: `registry/features.json`, `tools/map_planner.py`, `tools/planner_prompts/examples_service.json`, `tools/test_serve_map_assistant.py`, `docs/plans.md`, `SESSION.md`.
- 검증
  - Visibility `pnpm build` 통과. 변경 파일 ESLint를 브랜치 기준과 대조해 신규 진단 0건, 기존 13건 확인. 임시 Vite preview에서 `remoteEntry.js` HTTP 200, 지도 앱 출처의 CORS, `./VisibilityPlugin` 노출 확인.
  - 지도 앱 `npx tsc -b`, `npx tsc -p map-sdk/tsconfig.json --noEmit`, `node --test tests/map-assistant-*.test.mjs` 38개와 변경 파일 ESLint 통과.
  - Node에서 실제 메뉴 컴포넌트와 `applyServiceTool`을 모의 Cesium·권한 스토어로 연결했다. 가시권의 관측점 선택 전 90°·300m·60°/30°를 저장하고, 선택을 시작한 뒤 거리를 350m로 바꿔 클릭하자 새 센서가 90°·350m·60°/30°를 받았다. 이미 생성된 센서의 설정 갱신, 범위 밖 입력 거부, 초기화, 관측점 누락, 스카이라인 완료 대기·취소·예외, 세션 변경 차단과 등록 해제, 시선 메뉴 준비와 도구 호출 차단을 확인했다.
  - Python `-m unittest discover -s tools -p 'test_*.py'` 17개, `tools/check_registry.py --check-sources` 32기능·36소스, `tools/validate_p4_set.py validate --split dev` 24그룹 통과. 새 예시 두 개의 한국어 dev 대비 최대 문자 3-gram 자카드는 각각 0.0606과 0.0000. 평가용 test와의 유사도는 검사하지 않았다.
  - 가짜 인증을 넣은 임시 루프백 HTTP 서버와 기존 로컬 Qwen3.5-4B로 합성 요청 5건 확인. 가시권 열기→300m→90° 1,402ms, 반각 60°/30° 설정 1,074ms, 스카이라인 120.5m→실행 1,096ms, 활성 스카이라인 초기화 939ms, 시선 분석 열기 969ms였다. HTTP 응답은 모두 200, 프롬프트 최대 2,437토큰. 임시 HTTP 서버와 preview는 종료했다.
- 다음에 할 일: 아래 절차로 로그인한 지도 앱에서 실제 센서와 스카이라인 렌더링을 확인한다. 기존 8012 서버를 재시작해 최신 플래너를 로드해야 한다.
- 결정 필요: 브라우저 확인 전까지 도구 6개의 레지스트리 상태는 `discovered`다.

#### Visibility 브라우저 확인 절차

1. AI 서버를 재시작한다. `dt-ai-assistant` 루트에서 기존 인증 주소를 사용해 `.\.ai-poc\llm-venv\Scripts\python.exe tools/serve_map_assistant.py --engine planner --auth-url '<기존 인증 주소>'`를 실행한다. 지도 앱 저장소에서는 PowerShell로 `$env:VITE_USE_LOCAL_SDK='true'; $env:VITE_MAP_ASSISTANT_PLANNER='true'; pnpm dev`를 실행하고 권한 있는 계정으로 로그인한다.
2. 메뉴에서 이전 Visibility 빌드를 불러오면 Visibility 저장소에서 `pnpm build`를 실행한 뒤 `pnpm exec vite preview --host localhost --port 5004 --strictPort`를 실행한다. 지도 앱을 새로고침하고 해당 메뉴를 열기 전에 브라우저 콘솔에서 로컬 플러그인을 로드한다.

   ```js
   const { pluginLoaderService } = await import('/map-sdk/src/plugin/PluginLoaderService.ts');
   await pluginLoaderService.ensureLoaded({
     pluginId: 'visibility',
     remoteName: 'visibility',
     remoteUrl: 'http://localhost:5004/remoteEntry.js',
     remoteModule: './VisibilityPlugin',
   });
   ```

3. **Time Control → AI Assistant**에서 “가시권 분석 열고 가시거리 300미터, 수평각 90도로 맞춰줘”를 보내고 미리보기에서 실행한다. 관측점이 없는 상태에서도 두 입력값이 바뀌는지 확인한다. “수평 시야각 60도, 수직 시야각 30도로 바꿔 줘”를 보낸 뒤 가시권 패널에서 관측점 선택을 누르고 지도 점을 직접 클릭한다. 센서가 설정값으로 생성되는지 확인하고 초기화한다.
4. 스카이라인 메뉴를 연다. “분석 실행해줘”를 먼저 보내 관측점 안내가 뜨는지 확인한다. 관측점을 직접 클릭한 뒤 “관측 높이를 120.5미터로 설정하고 분석 실행해줘”를 보내고 미리보기에서 실행한다. 결과가 표시되고 완료 응답이 오는지 확인한 뒤 “스카이라인 분석을 초기화해줘”를 보낸다.
5. “시선 분석을 열어줘”로 패널 열기를 확인한다. 시선 지점은 화면에서 직접 선택한다.

### 2026-12-09 13:43 · Codex · M2 Sunlight Analysis 도구 연결

- 한 일: Sunlight 저장소에서 `develop` 기준으로 `feature/ai-poc` 브랜치를 만들었다. 기존 SunlightPlugin 메뉴 컴포넌트에 optional 서비스 도구 등록과 해제를 연결했다. 날짜 선택기는 기존 화면과 값 하나를 공유하고, 시간은 `HH:mm`, 격자는 양축에 같은 1~20 정수를 받는다. 영역 누락 시 `areaRequired`를 반환하고, 실행 중 취소는 기존 분석기의 `cancel()`로 전달한다. 초기화는 영역·격자·결과를 지운다. 지도 앱에서 권한 있는 메뉴와 활성된 패널을 식별하고 한국어·영어·아랍어 미리보기 및 완료 문구를 추가했다.
- 바꾼 파일
  - Sunlight: `src/components/SunlightAnalysis/SunlightAnalysis.tsx`, `src/components/SunlightAnalysis/sunlightServiceTools.ts`(신규), `src/i18n/sunlightI18n.ts`.
  - 지도 앱: `map-sdk/src/components/shell/AssistantChat/assistantCatalog.ts`, `assistantPlanDeps.ts`, `assistantTargets.ts`, `map-sdk/src/services/mapAssistant.ts`, `map-sdk/src/i18n/messages.ts`.
  - AI 서버: `registry/features.json`, `tools/map_planner.py`, `tools/planner_prompts/examples_service.json`, `tools/test_serve_map_assistant.py`, `docs/plans.md`, `SESSION.md`.
- 검증
  - Sunlight `pnpm build` 통과. 변경 파일 ESLint를 브랜치 기준과 대조해 신규 진단 0건, `sunlightI18n.ts`의 기존 조건부 훅 오류 1건 확인. 임시 Vite preview에서 `remoteEntry.js` HTTP 200, 지도 앱 출처의 CORS, `./SunlightPlugin` 노출 확인.
  - 지도 앱 `npx tsc -b`, `npx tsc -p map-sdk/tsconfig.json --noEmit`, `node --test tests/map-assistant-*.test.mjs` 38개와 변경 파일 ESLint 통과. Node에서 모의 Cesium·권한 스토어를 사용해 실제 컴포넌트 등록과 `applyServiceTool`을 연결하여 입력 검증, 영역 누락, 완료까지 대기, 취소·예외 시 로딩 종료, 초기화, 세션 변경 차단 및 등록 해제를 확인했다.
  - Python `-m unittest discover -s tools -p 'test_*.py'` 16개 통과. `tools/check_registry.py --check-sources` 26기능·32소스, `tools/validate_p4_set.py validate --split dev` 24그룹 통과. 새 예시 두 개의 한국어 dev 대비 최대 문자 3-gram 자카드는 0.0968과 0.0000. 평가용 test와의 유사도는 검사하지 않았다.
  - 가짜 인증을 넣은 임시 루프백 HTTP 서버와 기존 로컬 Qwen3.5-4B로 합성 요청 4건이 모두 200. `today=2026-12-31`에서 메뉴 열기→`2027-01-01`→`10:00–15:00`→5×5는 1,919ms, 활성 패널에서 실행 계획은 912ms, 초기화는 897ms, 명시적 윤일 설정은 996ms였다. 프롬프트 최대 2,427토큰. 스모크용 서버와 preview는 종료했다.
- 다음에 할 일: 아래 절차로 실제 로그인 브라우저에서 일조 분석을 확인한다. 기존 로컬 8012 서버를 재시작해 수정된 플래너를 로드해야 한다. 이후 순서는 Visibility다.
- 결정 필요: 브라우저 확인 전까지 도구 5개의 레지스트리 상태는 `discovered`다.

#### Sunlight 브라우저 확인 절차

1. AI 서버를 재시작한다. `dt-ai-assistant` 루트에서 아래처럼 실행하고, 인증 주소는 지금 사용하는 값으로 넣는다.

   ```powershell
   .\.ai-poc\llm-venv\Scripts\python.exe tools/serve_map_assistant.py --engine planner --auth-url '<기존 인증 주소>'
   ```

2. 지도 앱 저장소에서 PowerShell로 `$env:VITE_USE_LOCAL_SDK='true'; $env:VITE_MAP_ASSISTANT_PLANNER='true'; pnpm dev`를 실행한다. 일조 분석 메뉴에 접근할 권한이 있는 계정으로 로그인한다.
3. 메뉴에서 이전 Sunlight 빌드를 불러오면 Sunlight 저장소에서 `pnpm build` 후 `pnpm exec vite preview --host localhost --port 5003 --strictPort`를 실행한다. 지도 앱을 새로고침하고 일조 분석 메뉴를 열기 전에 브라우저 콘솔에서 로컬 플러그인을 로드한다.

   ```js
   const { pluginLoaderService } = await import('/map-sdk/src/plugin/PluginLoaderService.ts');
   await pluginLoaderService.ensureLoaded({
     pluginId: 'sunlight',
     remoteName: 'sunlight',
     remoteUrl: 'http://localhost:5003/remoteEntry.js',
     remoteModule: './SunlightPlugin',
   });
   ```

4. **Time Control → AI Assistant**에서 “일조 분석 열고 내일 10시부터 15시, 격자 5로 설정해줘”를 보내고 네 단계 미리보기에서 실행을 누른다. 날짜가 다음 날, 시간이 10:00–15:00, W와 H가 각각 5로 표시되는지 확인한다.
5. 영역을 고르기 전에 “분석 실행해줘”를 보내면 지도에서 영역을 지정해 달라는 안내가 나오는지 확인한다. 일조 패널의 영역 선택 버튼을 누르고 지도에서 3점 이상을 찍은 뒤 우클릭으로 확정한다. 다시 실행을 요청해 결과 표시와 챗봇 완료 응답을 확인한다. 마지막으로 “일조 분석 영역과 결과를 지워 줘”를 보내 두 항목이 함께 지워지는지 확인한다.

### 2026-12-09 · Claude · map-sdk 기능 단계 Codex 요청문(요청 1B) 작성
- 사용자가 순서를 M0 → map-sdk 기능 → Terrain → Sunlight → Visibility로 고쳤고(`docs/plans.md` "map-sdk 내장 기능의 연결 순서"), 그 단계의 Codex 요청문을 `docs/codex-requests-m0-m3.md`에 "요청 1B"로 추가했다.
- 구조: 셸 내부 도구 레지스트리 `mapControls.ts`(셸 컴포넌트가 마운트 시 등록, 응답은 `ServiceToolReply`에 `options` 추가), 도구는 기존 버튼과 같은 함수 호출. 1단계 `map.zoom`·`map.view`·`map.goToPlace`(후보 여러 개면 선택), 2단계 `layer.setOpacity`·`time.setTime`·`time.setShadow`·`map.split`(연결 가능할 때), 3단계 `map.openTool`(측정·그리기·스크린샷 패널 열기, 지도 입력은 사람). 코드 근거: `cameraManager.zoomIn/zoomOut`·`sceneManager.switchView`·`searchManager.search/showLocation`·`layerManager.setOpacity`·`TimeControl`의 `shadowEnabled`/`currentMinutes`.
- 알림: 작업 중 `registry/`, `tools/validate_p4_set.py`, `tools/map_planner.py` 등이 디스크에서 바뀌어 있었다(Codex가 요청 1을 시작한 것으로 보임). 건드리지 않았다.
- 바꾼 파일: `docs/codex-requests-m0-m3.md`, `SESSION.md`. 코드 변경 없음.
- 다음에 할 일: 요청 1 완료 후 요청 1B 전달, 완료 보고 시 검증.
- 결정 필요: 없음.

### 2026-12-09 12:50 · Codex · M1 Terrain Analysis 도구 연결

- 한 일: Terrain `develop`에서 `feature/ai-poc`를 만들었다. 네 메뉴에서 공통 채널을 등록하고 언마운트 시 해제한다. 기준고 설정은 토공량에서만 허용하며 `-500~9000m`를 검증한다. 경사·사면향·토공량은 영역, 단면은 확정된 두 점이 있어야 실행한다. 기존 실행·초기화 함수를 공유하고 취소 시 주소 조회를 중단하며 단면 지형 샘플의 늦은 결과를 버린다.
- 바꾼 파일:
  - Terrain: `src/components/SlopeAnalysis/SlopeAnalysis.tsx`, `src/components/SlopeDirectionAnalysis/SlopeDirectionAnalysis.tsx`, `src/components/EarthworkQuantity/EarthworkQuantity.tsx`, `src/components/SectionAnalysis/SectionAnalysis.tsx`, `src/utils/terrainServiceTools.ts`, `src/utils/baladyAddress.ts`, `src/i18n/terrainI18n.ts`. `TerrainPlugin.tsx`의 기존 컴포넌트 매핑은 그대로 사용했다.
  - 지도 앱: `map-sdk/src/components/shell/serviceControls.ts`, `AssistantChat/assistantTargets.ts`, `AssistantChat/assistantCatalog.ts`, `AssistantChat/assistantPlanDeps.ts`, `map-sdk/src/services/mapAssistant.ts`, `map-sdk/src/i18n/messages.ts`.
  - AI 서버: `registry/features.json`, `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `tools/planner_prompts/examples_service.json`, `README.md`, `docs/plans.md`, `SESSION.md`.
- 검증:
  - Terrain `pnpm build` 통과. 변경 소스 7개 ESLint 진단은 기준과 동일한 13건. 지도 앱 타입 검사 두 종류와 Node 시험 38개, 변경 지도 파일 ESLint를 통과했다.
  - Node 모의 등록으로 `applyServiceTool('terrain.run', …)`의 `needsInput`, 완료 대기, 취소, 등록 해제와 세션 검사 확인. 기준고 음수·소수, 범위 초과, 다른 메뉴에서 기준고 호출 거부, 분석 초기화도 확인했다.
  - Python 단위 시험 15개와 `check_registry.py --check-sources` 기능 21개·소스 29개 확인, P4 dev 24그룹 검증 통과. 새 예시와 한국어 dev의 최대 자카드는 각각 0.0732, 0.0213, 0.0000. 실제 평가용 test는 열람 금지에 따라 검사하지 않았다.
  - 실제 모델과 합성 카탈로그에서 서비스 열기→기준고 120 및 열린 분석 실행 확인. 열린 Terrain의 단독 초기화 요청은 현재 결과만 지우는 계획으로 확인했다. 로컬 Vite preview가 Terrain의 `remoteEntry.js`를 지도 앱 출처에 CORS로 제공하고, 지도 앱의 SDK 플러그인 로더 모듈이 응답하는 것도 확인했다.
- 다음에 할 일: 아래 절차로 실제 브라우저에서 확인한다. 그다음 Sunlight를 진행한다.
- 결정 필요: 브라우저 미확인으로 레지스트리 상태는 `discovered`다. 로컬 planner의 Terrain 문맥에서 제공하고 실제 실행은 열린 패널의 등록 여부와 권한을 확인한다.

#### Terrain 브라우저 확인 절차

1. AI 서버에서 기존 로컬 추론 서버를 종료한 뒤, 이전과 같은 인증 주소를 사용하여 `tools/serve_map_assistant.py --engine planner --auth-url <기존 인증 주소>`를 프로젝트의 Python으로 실행한다. 지도 앱은 PowerShell에서 `$env:VITE_USE_LOCAL_SDK='true'`, `$env:VITE_MAP_ASSISTANT_PLANNER='true'`로 `pnpm dev`를 실행한다.
2. 수정한 Terrain 빌드를 사용할 수 있게 한다. 테스트 환경의 Terrain 메뉴가 이 빌드를 가리키지 않으면 Terrain 저장소에서 `pnpm build` 후 `pnpm exec vite preview --host localhost --port 5001 --strictPort`를 실행한다. 지도 앱을 새로고침하고 Terrain 메뉴를 열기 전에 브라우저 개발자 도구 콘솔에서 SDK의 로컬 빌드를 다음과 같이 등록한다. 지도 및 Terrain 메뉴 권한은 기존 앱에서 확인한다.

   ```js
   const { pluginLoaderService } = await import('/map-sdk/src/plugin/PluginLoaderService.ts');
   await pluginLoaderService.ensureLoaded({
     pluginId: 'terrain',
     remoteName: 'terrain',
     remoteUrl: 'http://localhost:5001/remoteEntry.js',
     remoteModule: './TerrainPlugin',
   });
   ```

3. **Time Control → AI Assistant**에서 “토공량 분석 열고 기준고 120으로 설정해줘”를 보내고 미리보기에서 실행한다. 토공량 패널이 열리고 기준고가 120인지 확인한다. 메뉴 자체의 서비스 미리보기가 열리면 먼저 화면의 서비스 진입 버튼을 누른다.
4. 영역 없이 “분석 실행해줘”를 보내면 영역 입력 안내가 나오는지 확인한다. 지도에서 직접 영역을 지정하고 같은 명령을 보내 결과가 표시된 뒤 완료 응답이 오는지 확인한다. “분석을 초기화해 줘”로 현재 선택과 결과를 비운다. 단면은 화면에서 두 점을 먼저 확정한다.

### 2026-12-09 12:36 · Codex · 플래너 완료 응답과 한국어 이동 명령 보완

- 한 일: 플래너의 단일 성공 응답에 동작과 대상이 담긴 문구를 표시한다. 복합 계획은 성공한 작업을 나열하고, 중단 시 성공한 작업과 중단 이유를 표시한다. `이동해줘`와 `이동해 줘`는 후보 검색·모델 호출 전에 같은 표현으로 통일한다.
- 바꾼 파일: `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `README.md`, `SESSION.md`, 지도 앱의 `AssistantChat.tsx`, `assistantResponse.ts`, `map-sdk/src/i18n/messages.ts`, `tests/map-assistant-response.test.mjs`.
- 검증: Python 단위 시험 14개, 지도 앱 Node 시험 38개, 두 타입 검사와 변경 UI 파일 ESLint 통과. 실제 로컬 모델의 합성 카탈로그로 “메카 빌딩으로 이동해줘”와 “메카 빌딩으로 이동해 줘”가 동일한 `layer.flyTo`·`L002` 계획을 반환했다. Vite에서 새 응답 모듈을 제공하는 것을 확인했다. 플래너 재시작 후 PID 9132, `/health`의 `ready`, 지도 앱을 통한 인증 없는 `/plan`의 HTTP 401을 확인했다.
- 다음에 할 일: 로그인한 지도 앱에서 이동 명령과 완료 문구를 확인한다.
- 결정 필요: 없음.

### 2026-12-09 12:24 · Codex · 로컬 지도 앱의 플래너 옵션 적용

- 한 일: 추론 서버는 planner로 실행 중이었지만 지도 앱에 플래너 옵션이 전달되지 않아 기존 `/interpret` 요청이 503을 받았다. `localhost:5000`의 지도 앱을 `VITE_USE_LOCAL_SDK=true`, `VITE_MAP_ASSISTANT_PLANNER=true`로 재시작했다(PID 52380).
- 바꾼 파일: `SESSION.md`에 실행 기록을 추가했다.
- 검증: 지도 앱 페이지 HTTP 200, 제공된 AssistantChat 모듈에서 두 플래그 활성화, 추론 서버 `/health`의 `ready`, 지도 앱 프록시를 통한 인증 없는 `/plan` 요청의 HTTP 401을 확인했다.
- 다음에 할 일: 브라우저 페이지를 새로고침해 로그인된 Time Control 대화창에서 지도 명령을 확인한다.
- 결정 필요: 없음.

### 2026-12-09 12:21 · Codex · 로컬 AI Assistant planner 실행

- 한 일: `127.0.0.1:8012`를 사용하던 AI Assistant 프로세스(PID 2728)를 확인하고 종료했다. 기존 인증 주소를 재사용해 같은 포트에 `--engine planner`로 실행했다.
- 바꾼 파일: `SESSION.md`에 실행 기록을 추가했다.
- 검증: 새 리스너 PID 55684, `GET /health`의 `ready`, 인증 없는 `POST /plan`의 HTTP 401, `POST /interpret`의 HTTP 503을 확인했다.
- 다음에 할 일: 플래너 옵션이 켜진 지도 앱의 Time Control에서 실제 명령을 확인한다.
- 결정 필요: 없음.

### 2026-12-09 · Codex · map-sdk 내장 지도 기능 11개 연결

- 한 일: 확대·축소, 2D·3D 보기, 장소 검색·이동, 영상 레이어 불투명도, 분할 비교, 시각·그림자, 측정·그리기·스크린샷 패널을 연결했다. 장소 선택과 카메라 도착을 기다린 뒤 다음 단계를 실행한다. 도구 인자 형식은 레지스트리로 생성하고, 장소 별칭과 불투명도의 명시적인 수치를 입력 문장과 확인했다.
- 바꾼 파일:
  - 서버 저장소: `registry/features.json`, `tools/map_planner.py`, `tools/test_serve_map_assistant.py`, `README.md`, `docs/plans.md`, `SESSION.md`.
  - 지도 앱: `map-sdk/src/components/shell/AssistantChat/`의 `AssistantChat.tsx`, `assistantMapTools.ts`, `assistantToolbar.ts`, `assistantPlan.ts`, `assistantPlanApp.ts`, `assistantPlanDeps.ts`; `map-sdk/src/components/shell/`의 `RightNavCtrl/RightNavCtrl.tsx`, `BottomPanel/TimeControl.tsx`, `BottomPanel/TimeControl.utils.ts`; `map-sdk/src/managers/CameraManager.ts`, `map-sdk/src/managers/SearchManager.ts`, `map-sdk/src/services/common.ts`, `map-sdk/src/i18n/messages.ts`, `tests/map-assistant-plan-app.test.mjs`. Node 시험 파일은 기존 gitignore 대상이다.
- 검증(실행한 것만):
  - 로컬 Python 단위 시험 13개, Node 어시스턴트 시험 36개, `tsc -b`·`tsc -p map-sdk/tsconfig.json --noEmit` 통과. 변경 TypeScript 파일의 ESLint 오류 6개는 기존 코드와 동일했다.
  - 레지스트리 기능 18개·소스 23개 및 P4 dev 24그룹 통과. 모의 Viewer/툴바/검색으로 지도 도구 전달·미등록 레이어 거부·장소 후보 선택과 도착 후 완료 확인.
  - 실제 llama-server를 가짜 인증과 임의 루프백 포트에서 띄워 합성 요청 11개 실행. 최종 11/11 HTTP 200 및 계획 일치(927~1,842ms). 중간 실행에서 타임아웃 2건을 확인했다. 최종 llama-server 프로세스 종료를 확인했다.
- 다음에 할 일: 로그인된 브라우저에서 Time Control의 계획 미리보기, 실제 지도 조작, 위치 검색 후보 선택을 확인한다. 이후 Terrain → Sunlight → Visibility 순서로 진행한다.
- 결정 필요: 없음. 서버 기본 엔진은 v3이며 지도 플래너 플래그로 실행한다.

### 2026-12-09 11:41 · Codex · M0 서버 플래너와 지도 앱 단계 실행 연결

- 한 일: `--engine planner`에서 로컬 Qwen3.5-4B를 자식 프로세스로 운영하는 `POST /plan`, 요청 날짜·후보 키·레지스트리 인자 검사, 지도 앱 플래그·계획 미리보기·확인·단계 실행·도시 후보 선택과 공통 서비스 도구 채널을 연결했다. 예시 9개를 유지하고 예시의 Asset Analysis 서비스 키를 실제 요청에 맞춰 넣었다.
- 바꾼 파일:
  - 서버 저장소: `tools/serve_map_assistant.py`, `tools/measure_llama_server.py`, `tools/map_planner.py`, `tools/check_registry.py`, `tools/validate_p4_set.py`, `tools/test_serve_map_assistant.py`, `registry/registry.py`, `registry/features.json`, `registry/SCHEMA.md`, `README.md`, `docs/plans.md`, `SESSION.md`.
  - 지도 앱: `vite.config.ts`, `map-sdk/src/services/mapAssistant.ts`, `map-sdk/src/state/uiStore.ts`, `map-sdk/src/i18n/messages.ts`, `map-sdk/src/components/shared/MfePluginRenderer.tsx`, `map-sdk/src/components/shell/`의 `serviceControls.ts`, `serviceMenu.ts`, `useOpenServiceMenu.tsx`, `BottomPanel/BottomControl.tsx`, `AssistantChat/`의 `AssistantChat.tsx`, `AssistantChat.css`, `assistantPlan.ts`, `assistantPlanApp.ts`, `assistantPlanDeps.ts`. `tests/map-assistant-plan.test.mjs`, `tests/map-assistant-plan-app.test.mjs`를 확장했다. 두 Node 시험 파일은 기존 `.gitignore`의 `/tests/**/*.test.mjs` 대상이다.
- 검증(실행한 것만):
  - `& .\.ai-poc\llm-venv\Scripts\python.exe -m unittest discover -s tools -p "test_*.py"` → 12개 통과. 기본 서버의 `/plan` 404, planner의 `/interpret` 503, 인증, 범위 밖 숫자, 후보 밖 키, 거부, 타임아웃과 정상 계획을 확인했다.
  - 설치된 `tsc -b`와 `tsc -p map-sdk/tsconfig.json --noEmit` → 둘 다 통과. `node --test tests/map-assistant-*.test.mjs` → 34개 통과. 변경 파일 ESLint는 기존과 같은 8개 오류·2개 경고가 남았음을 HEAD와 대조했다.
  - `tools/check_registry.py --check-sources` → 기능 7개·소스 19개 통과. `tools/validate_p4_set.py validate --split dev` → 24그룹 통과. 임시 합성 자료로 0개·3개 인자와 잘못된 날짜 검사, `validate --split test`·`verify`를 확인했다. 실제 평가용 test 파일은 열지 않았다.
  - 가짜 인증·임의 포트에서 실제 llama-server로 `/plan` 5개를 한 세트 실행 → 최종 5개 모두 HTTP 200(764~1,964ms). 초기에는 Asset Analysis의 앱 서비스 키를 거부해 예시 서비스 키 연결을 보완하고 다시 검증했다. 최종에는 위성영상→메디나 빌딩 요청만 마카 빌딩을 골랐다. 후보 검색 1위는 메디나 빌딩이었고 서버는 마카 키도 유효한 후보로 확인했다. [실제 모델 계획과 지연](docs/plans.md#최신-결과--m0-공통-연결-2026-12-09). 두 실행 모두 자식 프로세스 종료를 확인했다.
- 실행 방법: 서버 프로젝트의 PowerShell에서 `$py = ".\.ai-poc\llm-venv\Scripts\python.exe"`를 설정하고 `& $py tools\serve_map_assistant.py --engine planner --auth-url http://localhost:8000/dt-back-auth/api/get/user-context`를 실행한다. 지도 앱의 PowerShell에서 `$env:VITE_USE_LOCAL_SDK='true'`와 `$env:VITE_MAP_ASSISTANT_PLANNER='true'`를 지정하고 `pnpm dev`로 띄운다. 되돌릴 때는 `--engine v3`와 `$env:VITE_MAP_ASSISTANT_PLANNER='false'`로 각각 다시 실행한다.
- 다음에 할 일: 사용자가 Time Control에서 계획 미리보기·실행을 확인한다. 이후 map-sdk 내장 기능을 추가하고 Terrain → Sunlight → Visibility 순서로 진행한다.
- 결정 필요: 브라우저 확인은 남아 있다. 실제 모델에서 대상 오답이 관찰되어 기본 엔진은 v3로 유지한다.

### 2026-12-09 · Codex · map-sdk 다음 Terrain·Sunlight·Visibility 순서 확정

- 한 일: 사용자 지시에 따라 M0 공통 연결 → map-sdk 기능 추가 및 화면 확인 → Terrain → Sunlight → Visibility 순서를 확정했다. Terrain 작업의 선행 조건에도 지도 기능 확인을 넣었다.
- 바꾼 파일: `docs/plans.md`, `docs/codex-requests-m0-m3.md`, `docs/p4-usecase-services.md`, `SESSION.md`.
- 검증(실행한 것만): PowerShell과 `rg`로 세 문서가 같은 실행 순서를 가리키는지 확인했다.
- 다음에 할 일: M0 공통 연결 뒤 map-sdk 내장 기능을 추가한다.
- 결정 필요: 없음.

### 2026-12-09 · Codex · map-sdk 내장 지도 기능 우선순위 반영

- 한 일: map-sdk 내장 기능을 기본 usecase 서비스보다 먼저 다루도록 P4 계획을 갱신했다. 확대·축소, 2D·3D 전환, 장소 검색·이동을 첫 추가 범위로 정리했다. 레이어 투명도·분할 보기·시간·그림자와 측정·그리기·캡처는 뒤 단계로 적었다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만): `rg`와 소스 읽기로 레지스트리의 도구와 `assistantPlanApp.ts`의 연결을 대조했다. `RightNavCtrl.tsx`, `LocationSearch.tsx`, `LayerManager.ts`, `TimeControl.tsx`, `MeasureManager.ts`에서 내장 기능의 기존 호출 경로를 확인했다. 문서 작업으로 브라우저 검증은 실행하지 않았다.
- 다음에 할 일: M0에서 기존 지도 도구의 복합 명령을 화면으로 확인하고, 확대·축소·2D·3D 전환·장소 검색 연결의 구현 계획을 확정한다.
- 결정 필요: 세부 구현 범위는 첫 추가 단계 계획에서 확정.

### 2026-12-09 · Claude · 세 서비스 저장소 변경 승인, Codex 요청문 작성
- 사용자 결정: Terrain·Sunlight·Visibility에 `feature/ai-poc` 브랜치를 만들어 진행, 순서는 M0 → Terrain → Sunlight → Visibility, 영역·관측점은 사람이 지정(권고대로). 토큰 사정으로 구현은 Codex에 맡기기로 해 요청문 4개를 `docs/codex-requests-m0-m3.md`에 작성했다.
- 요청문 핵심: 요청 1(M0) = 서버 `/plan`·`--engine planner`, 도구 인자 0~3개 확장(레지스트리 기반 검증, `number`·`date`·`time` 타입), 지도 앱 공통 서비스 도구 채널(`serviceControls.ts`)·단계 실행기 어댑터·챗봇 연결(플래그, 미리보기·확인, i18n). 요청 2~4 = 서비스 저장소에 `registerServiceControls` 등록(도구 id: `terrain.setBaseHeight/run/clear`, `sunlight.setDate/setTimeRange/setGrid/run/clear`, `visibility.setHeading/setDistance/setFov/setHeight/run/clear`), 지도 클릭이 필요한 동작은 등록하지 않고 `needsInput`으로 응답.
- 바꾼 파일: `docs/codex-requests-m0-m3.md`(신규), `docs/plans.md`, `SESSION.md`. 코드 변경 없음.
- 다음에 할 일: 사용자가 요청 1을 Codex에 전달 → 완료 보고 시 Claude가 검증 → 요청 2~4 순서대로.
- 결정 필요: 없음.

### 2026-12-09 · Claude · 세 usecase 서비스 인벤토리, M0~M3 제안(승인 대기)
- 한 일: 읽기 전용 에이전트 3개로 Sunlight·Terrain·Visibility 마이크로프론트엔드를 조사하고 `docs/p4-usecase-services.md`에 정리했다. 결론: 세 서비스 모두 Zustand도 외부 호출 함수도 없고 상태가 컴포넌트 내부에 있으며, 서버 데이터를 바꾸는 동작은 없다. 영역·관측점 지정은 지도 클릭이 필요해 사람이 하고, 파라미터 설정·실행·초기화는 챗봇이 맡을 수 있다.
- 제안: M0 백본(서버 `/plan` + 지도 앱 계획 미리보기·확인, 기존 도구로 복합 요청) → M1 Sunlight → M2 Terrain → M3 Visibility. 도구 인자 규칙을 1개에서 0~3개로 넓혀야 하고 플래너 입력에 `today`가 필요.
- 바꾼 파일: `docs/p4-usecase-services.md`(신규), `docs/plans.md`, `SESSION.md`. 다른 저장소 수정 없음.
- 다음에 할 일: 사용자 승인(세 서비스 저장소의 `feature/ai-poc` 브랜치와 컨트롤 등록 코드) 후 M0부터. M0는 추가 승인 없이 시작 가능.
- 결정 필요: 서비스 저장소 변경 승인, 순서.

### 2026-12-09 · Claude · 방향 전환(Sunlight·Terrain·Visibility 우선), F1 빠른 dev 확인, 서버용 플래너 모듈
- 사용자 지시: 실험은 최소로, 화면으로 빠르게 확인하고 싶고 자산 분석에 치우치지 말고 기본 usecase 서비스인 **Terrain Analysis·Visibility Analysis·Sunlight Analysis를 먼저** 진행하기로 했다. 후속 선택지 중 1번(설계 조정)은 최소 실험으로만 진행한다.
- 한 일: 직전 E-23 결과를 커밋(`0ee7ff0`). 도시 이름 사전으로 계산한 `cityNames` 한 줄을 플래너 입력에 더한 F1 프롬프트를 dev v4에서 **한 번만** 확인: 종단 68/72(K1 dev 66/72), 계획 66/72, 단일 17/18·복합 23/24·막힘 16/18·보류 10/12, **잘못된 실행 2건(`v4v-028`, `v4v-029`)**(K1 dev 0건). 확정 개선이 아니므로 더 파지 않았다. 서버용 모듈 `tools/map_planner.py`(요청 카탈로그 파싱·후보 좁히기·키 검증·프롬프트 F1)와 `tools/planner_f1_dev.py`를 만들었다.
- 세 서비스 소스를 읽기 전용 에이전트로 조사 중(Sunlight·Terrain·Visibility). Visibility 결과: 서비스에 Zustand 스토어도 외부 호출 가능한 함수도 없고 전부 컴포넌트 내부 상태와 마우스 클릭 기반, 서버 호출 없음(Cesium 클라이언트 연산).
- 바꾼 파일: `tools/map_planner.py`, `tools/planner_f1_dev.py`(신규, 미커밋), `SESSION.md`.
- 다음에 할 일: 세 서비스 조사 결과로 챗봇이 할 수 있는 기능을 고르고 화면에서 가장 빠르게 확인할 경로를 제안.
- 결정 필요: 세 서비스 중 첫 데모 범위(조사 후 제안).

### 2026-12-09 · Claude · E-23 P4 결승(test) 실행·보고 — 게이트 미달
- 한 일: 사전 점검(test 잠금·동결 해시·모델·실행 파일 해시) 통과 후 K1과 hybrid(기준)를 잠긴 P4 test 72행에 각 1회 실행하고 보고서 `data/v4/reports/p4-finalists.md`를 썼다. 도구는 `id`·`text`·시작 상태만 읽었고 결과로 아무것도 고치지 않았다.
- 결과: K1 종단 59/72, 잘못된 실행 3건, 요청하지 않은 단계 4행, 단일 17/18, 복합 17/24(한국어 6/8 기준에 4/8), 막힘 행 필터 적용 0건, P95 1.07초. hybrid 종단 26/72, 잘못된 실행 15건, 복합 0/24. **게이트 기준 ①·③ 미달 → 게이트를 닫지 않음.**
- 해석: K1은 hybrid보다 크게 낫지만 도시 언급 판단이 일관되지 않아 되묻기 과다(안전한 방향)와 도시 추측(위험한 방향)이 섞인다. 개선하려면 새 test(v5)가 필요하다(test v4 소진).
- 바꾼 파일: `tools/p4_finalist_run.py`(신규), `data/v4/reports/`(신규: 보고서·예측·실행 기록), `docs/plans.md`, `SESSION.md`. 다른 저장소 수정 없음.
- 한계: 독립 문제 24개, 합성 카탈로그, K1은 사전 기준 2개를 면제받은 후보, 아랍어 참고용.
- 다음에 할 일: 사용자가 후속(설계 조정+새 test v5 / 조건부 LoRA / 범위 조정으로 통합 진행)을 정한다.
- 결정 필요: 후속 방향.

### 2026-12-09 · Claude · K1 면제 반영, E-23 사전 등록
- 한 일: 사용자가 1번(K1 면제 후 E-23 선행)을 승인했다. 면제한 두 기준과 E-23의 결승 후보(K1 하나)·기준 방식(hybrid)·입력 규칙·지표·P4 게이트 기준(5개)·확장 정의와 전환 조건의 관계를 실행 전에 `docs/plans.md`에 기록했다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: 실행 도구(`tools/p4_finalist_run.py`) 작성, 사전 점검·동결 해시 기록, test 1회 실행, 보고서.
- 결정 필요: 없음.

### 2026-12-09 · Claude · E-22a′ 결과 — 키 방식 K1 근소 미달, 사용자 결정 대기
- 한 일: 사전 등록한 K1(레이어 후보 8)·K2(5)를 287개 레이어 카탈로그에서 v4 dev·v2 dev·주입 시험으로 측정했다. 보고서 `data/v4/dev-reports/e22a-catalog-planner.md`.
- 결과: K1 잘못된 실행 0건, 단일 행 17/18, 검색 재현율 100%, P95 1.08초, 주입 키 출력 0/42. 그러나 v2 회귀 41/54(기준 43), 주입 시험 계획 변경 3/42(기준 ≤2)로 **사전 기준 2개 미달 → 통과 변형 없음**. K2는 잘못된 실행 1건. 추가 진단: 요청하지 않은 단계 덧붙임 K1 v4 2/72·v2 단일 8/54.
- 바꾼 파일: `tools/planner_catalog_experiment.py`(신규), `data/v4/dev-reports/e22a-catalog-planner.md`(신규), `docs/plans.md`, `SESSION.md`. test 미개봉, 다른 저장소 수정 없음.
- 다음에 할 일: 사용자 결정(K1 면제 후 E-23 선행 / 2차 변형 / D10 A).
- 결정 필요: 위 3택 1.

### 2026-12-09 · Claude · D13 A 확정, E-22a′ 사전 등록
- 한 일: 사용자가 D13 A(키 방식, 카탈로그를 서버에 전달해 후보를 좁히고 출력 키를 서버가 검증)로 진행하도록 승인했다. 큰 카탈로그(10배 합성 240항목)에서 K1(레이어 후보 8개)·K2(5개)의 안전·정확도·검색 재현율·주입 방어를 dev에서 재는 E-22a′의 질문·데이터·변형·지표·통과 기준을 실행 전에 `docs/plans.md`에 기록했다. 아직 실행하지 않았다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: 실험 도구(`tools/planner_catalog_experiment.py`) 작성 → 실행 → 보고.
- 결정 필요: 없음.

### 2026-12-09 · Claude · E-22a 구절 방식 측정 결과 — D13 B 미달
- 한 일: 사전 등록한 구절 방식 변형 P1·P2를 v4 dev(72행)와 v2 dev(102행)에서 실행하고 앱의 실제 이름 조회로 키로 바꿔 E-21과 같은 채점을 했다. 결과를 본 뒤 키 방식 V5의 v2 회귀 보조 측정을 사전 등록하고 실행했다.
- 결과: 구절 방식은 모든 사전 기준 미달(v4 잘못된 실행 3·2건, 단일 행 14·13/18, v2 회귀 29·24/54 대 hybrid 54/54). 키 방식 V5는 v2 회귀 43/54(보류 잘못된 실행 0/18). P95 약 1.0초.
- 원인: 4B가 문장의 이름을 그대로 복사하지 않고 번역해 앱 조회가 못 찾음. 레이어 이름 속 도시를 모호로 되묻는 오류.
- 바꾼 파일: `tools/planner_phrase_experiment.py`·`tools/planner_resolve.mjs`·`tools/planner_prompts/examples_phrase.json`(신규), `data/v4/dev-reports/e22a-phrase-planner.md`(신규), `docs/plans.md`, `SESSION.md`. test 미개봉, 다른 저장소 수정 없음.
- 다음에 할 일: 사용자가 D13 A(키 방식, 카탈로그 전달) 설계 방향을 정한다.
- 결정 필요: D13 A 채택과 카탈로그 전달 방식.

### 2026-12-09 · Claude · E-22 승인(D13~D16), E-22a 사전 등록
- 한 일: 사용자가 D13(구절 방식)·D14(미리보기·확인)·D15(`llama-server`를 서버가 운영)·D16(`POST /plan`, `surface`)을 권고대로 승인했다. E-22a(구절 방식 dev 측정)의 질문·데이터·변형(P1, P2)·해석 방법·회귀 채점·통과 기준을 실행 전에 `docs/plans.md`에 기록했다. 아직 실행하지 않았다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: 도구(구절 프롬프트·해석 스크립트) 작성 → 예시 유사도 확인 → dev v4·v2 실행 → 보고.
- 결정 필요: 없음.

### 2026-12-09 · Claude · E-22 계획서 작성(승인 대기)
- 한 일: D10 B 확정에 따라 E-22(서버 통합과 앱 연결) 계획서를 `docs/plans.md`에 작성했다. 구현은 하지 않았다.
- 근거: 지도 앱 `AssistantChat.tsx`(문장 → `/interpret` → 이름 조회 → 실행), 개발 프록시 `/ksa-msa/map-assistant/interpret`, 서버의 인증·검증·동시 1건·미저장 구조, E-20 단계 실행기, E-21 V5(키 출력·픽스처 카탈로그 기준).
- 핵심 발견: E-21은 플래너가 **카탈로그 키**를 출력하도록 평가했지만 실제 앱의 키는 사용자 카탈로그 값이다. 키를 쓰려면 카탈로그를 서버로 보내야 해서 요청이 커지고 레이어 이름이 프롬프트에 들어간다. 그래서 문장 속 이름 구절을 출력하고 앱이 `findCandidates`로 해석하는 방식(D13 B)을 권고하며, 이 방식은 dev에서 다시 측정(E-22a)해야 한다.
- 결정 요청: D13(구절 방식), D14(2단계 이상 실행 전 미리보기·확인), D15(`llama-server`를 서버가 자식 프로세스로 운영), D16(새 엔드포인트 `POST /plan`, `surface` 포함).
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: 승인되면 E-22a(구절 방식 dev 측정)부터.
- 결정 필요: D13~D16.

### 2026-12-09 · Claude · D10 확정(B), E-21 2차 결과 커밋
- 한 일: 사용자가 D10을 B(모든 요청을 4B 플래너 하나가 처리)로 확정하고 커밋을 요청했다. `docs/plans.md`에 D10 확정과 E-22 방향 초안을 기록하고 E-21 2차 결과를 커밋했다.
- 확정 내용: 모델 Qwen3.5-4B(E-21 V5 프롬프트). 엔진(`llama-server`) 도입과 v3 서버 대체는 E-22 착수 전에 별도 승인, 최종 안전 판단은 E-23 잠긴 test.
- 바꾼 파일: `docs/plans.md`(커밋 대상 아님), `SESSION.md`.
- 다음에 할 일: E-22 계획서(서버 응답 형식·앱 연결·기본값 전환 조건·되돌리기) 작성 후 승인.
- 결정 필요: E-22 계획 승인(엔진·의존성 변경 포함).

### 2026-12-09 · Claude · E-21 2차 변형 실행·판정
- 한 일: 사전 등록한 V4(규칙 7~9+예시 3)·V5(규칙 7~9+예시 9)를 dev 72행에서 실행하고 V1~V3과 합산해 사전 선택 규칙을 적용했다. 보고서 `data/v4/dev-reports/e21-planner-round2.md`.
- 결과: V5만 잘못된 실행 0건(종단 결과 64/72)이라 선택. 단일 행 17/18(hybrid 15/18), 복합 행 20/24(hybrid 0/24), P95 1090 ms. D10 B 조건(dev) 충족. V4 66/72·2건, V3 67/72·5건, V2 65/72·3건, V1 45/72·6건. 반복 응답 변화 0.
- 주의: V5의 남은 오류는 모두 되묻기·무실행 쪽(안전하지만 사용성 저하). 2차는 dev를 보고 만든 변형이라 낙관적. test 미개봉.
- 바꾼 파일: `tools/planner_experiment.py`(V4·V5 지원, 합산 보고), `tools/planner_prompts/examples_extra.json`(신규), `data/v4/dev-reports/e21-planner-round2.md`(신규), `docs/plans.md`, `SESSION.md`. 다른 저장소 수정 없음.
- 다음에 할 일: 사용자가 D10(4B 플래너 단일 엔진) 확정 여부를 정한다. 확정되면 E-22(서버 통합, 엔진·의존성 변경 별도 승인).
- 결정 필요: D10.

### 2026-12-09 · Claude · E-21 2차 변형 사전 등록
- 한 일: 사용자가 1차 결과 커밋과 2차 변형 진행을 승인했다. 1차를 커밋(`15e96fd`)하고 2차 변형(V4 규칙 7~9 추가+예시 3개, V5 규칙 7~9+예시 9개)과 선택 규칙·0건 후보가 없을 때의 처리를 실행 전에 `docs/plans.md` E-21에 기록했다. 아직 실행하지 않았다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: 도구에 V4·V5 추가 → 새 예시 유사도 확인 → 실행 → 1·2차 합산 보고서.
- 결정 필요: 없음.

### 2026-12-09 · Claude · E-21 플래너 실험 실행·보고
- 한 일: 사전 등록한 3개 변형(예시 0/3/6개)으로 Qwen3.5-4B 플래너를 dev 72행에서 실행하고 현재 hybrid를 같은 문장에 적용한 기준과 비교했다. 보고서 `data/v4/dev-reports/e21-planner.md`.
- 결과: V2 65/72(잘못된 실행 3건), V3 67/72(5건), V1 45/72(6건). hybrid는 잘못된 실행 15건(복합 11건을 1단계로 실행). 사전 선택 규칙(잘못된 실행 0건 필수)으로는 **후보 없음 → D10 B 미달**. 반복 응답 변화 0, P95 약 1초.
- 바꾼 파일: `tools/planner_experiment.py`, `tools/planner_prompts/examples.json`, `tools/hybrid_plan_baseline.mjs`(신규), `data/v4/dev-reports/e21-planner.md`(신규), `docs/plans.md`, `SESSION.md`. test 미개봉, 다른 저장소 수정 없음.
- 한계: 문제 24개, dev를 Claude가 씀, 아랍어 참고용. 규칙을 완화하지 않음.
- 다음에 할 일: 사용자가 D10과 2차 변형 승인 여부를 정한다.
- 결정 필요: D10, 2차 변형.

### 2026-12-09 · Claude · E-21 플래너 실험 사전 등록
- 한 일: 사용자 요청으로 E-21을 시작했다. 실행 전에 질문·변형(V1/V2/V3 예시 0/3/6개)·채점 정의·기준 방식(hybrid)·선택 규칙·D10 B 채택 조건을 `docs/plans.md` E-21에 기록했다. 아직 모델을 돌리지 않았다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: 플래너 실험 도구 작성 → dev 72행 실행 → 보고서 → D10 판단 요청.
- 결정 필요: 없음(D10은 결과와 함께).

### 2026-12-09 · Claude · E-20 도시 선택 채널·단계 실행기 구현, 모의 앱 적합성 검사
- 한 일: 사용자 승인(D11, 변경 범위, 지도 앱 `feature/ai-poc`)과 자산 앱 커밋(`d2fc5c5`) 뒤 E-20을 구현했다. 지도 앱에 단계 실행기·어댑터·도시 선택 채널, 자산 앱에 `selectCityByCode`와 콜백 등록. 개발용 v4 24문제 중 실행 단계가 있는 19문제를 모의 앱에서 실행해 정답과 비교하는 `tools/plan_executor_check.mjs`를 만들었다.
- 검증: 지도 앱·자산 앱 타입 검사 통과, Node 시험 29개(기존 14 + 신규 15) 통과, 적합성 검사 실패 0. 레지스트리 `asset.selectCity`를 wired로 갱신(7개 모두 wired).
- 바꾼 파일: dt-ai-assistant `tools/plan_executor_check.mjs`(신규), `registry/features.json`, `docs/plans.md`, `SESSION.md`. 지도 앱(미커밋): `assistantPlan.ts`·`assistantPlanApp.ts`(신규), `assetAnalysisControls.ts`, `useOpenServiceMenu.tsx`, `MfePluginRenderer.tsx`, 시험 2개(gitignore 대상). 자산 앱(미커밋): `assistantCitySelect.ts`(신규), `index.tsx`, `assetTypeControls.ts`.
- 한계: 브라우저 실행 확인 안 함, 챗 화면 미연결(E-22), `.env.local`(지도 앱)은 열지 않음.
- 다음에 할 일: 사용자가 두 앱의 변경을 커밋(메시지 제안 가능)하고 필요하면 브라우저에서 확인. E-21(플래너 실험, dev만): 모델 구성 D10 결정이 걸려 있음.
- 결정 필요: 두 앱 커밋, 브라우저 확인 여부, `.gitignore`의 `tests/**/*.test.mjs` 처리.

### 2026-12-09 · Claude · E-19 test 검수 반영·잠금, E-20 착수(지도 앱 실행기)
- 한 일: 사용자의 "E-19 test 검수 완료" 통보에 따라 test 72행에 `author.reviewedBy=U01`을 추가하고 `validate_p4_set.py lock`으로 `data/v4/manifest.json`을 만들었다(검증·해시 확인 통과). 검수 시트의 검수 열은 비어 있어 근거는 채팅 메시지다.
- E-20 착수(사용자 승인: 변경 범위, 지도 앱은 `feature/ai-poc`): 지도 앱에 `assistantPlan.ts`(단계 실행기, 앱 import 없음)를 추가했다. 자산 앱의 커밋 메시지는 제안만 했다(커밋은 사용자).
- 바꾼 파일: `data/v4/test-p4.jsonl`(reviewedBy 추가), `data/v4/manifest.json`, `docs/plans.md`, `SESSION.md`, 지도 앱 `map-sdk/src/components/shell/AssistantChat/assistantPlan.ts`(신규, 미커밋).
- 다음에 할 일: 실행기 시험(`tests/map-assistant-plan.test.mjs`), 도시 선택 콜백 채널과 실제 앱 어댑터, v4 dev 24문제 적합성 검사(`tools/plan_executor_check.mjs`), 자산 앱 콜백(사용자가 미커밋 변경을 커밋한 뒤).
- 결정 필요: 자산 앱 기존 변경 커밋(사용자), 수정이 필요한 test 문제가 있었는지 확인.

### 2026-12-09 · Claude · D11 확정, E-18 정정(실제 자산 분석 앱 저장소), 적용 범위 확대 반영
- 사용자 결정: D11 = 지도 앱 `feature/ai-poc`, 자산 분석 앱 `asset-analysis/partner-front-asset`에서 작업. 또한 AI assistant는 자산 분석뿐 아니라 메인 지도·usecase 서비스·management console 전체에서 쓸 수 있어야 한다는 요구를 받았다.
- **정정:** E-18에서 자산 분석 앱으로 `dt-partner-front/ksa-platform-front-asset`(develop, 배포용 사본)을 읽어 "시설 유형 콜백이 없다"고 결론 냈으나 틀렸다. 실제 작업 저장소(`asset-analysis/partner-front-asset`, feature/ai-poc)에는 콜백 연결과 도시 로딩 상태(`getCityLoadStatus`)가 이미 있다(미커밋 작업 파일). 레지스트리(`asset.setFacilityType` wired, ref=worktree)·`docs/p4-inventory.md`·plans E-18 결과를 고쳤다.
- 바꾼 파일: `registry/features.json`(+`surface` 필드, 정정), `registry/SCHEMA.md`, `tools/check_registry.py`(`worktree` ref, surface 검사), `docs/p4-inventory.md`, `docs/plans.md`(D11, E-18 정정, 적용 범위 절, E-20 변경 범위 보고), `SESSION.md`. 다른 저장소 수정 없음.
- 검증: `check_registry.py --check-sources` 통과(기능 7개: wired 6, discovered 1, 소스 16개).
- 적용 범위 방침(제안): 하나의 추론 서버·레지스트리·플래너를 공유하고 영역마다 얇은 대화창+실행기. P4는 지도+자산 분석으로 패턴을 증명하고 나머지는 P5. management console은 대부분 데이터 변경 작업이라 별도 설계(확인 UI·RBAC·개인정보) 선행.
- 다음에 할 일: 사용자가 E-20 변경 범위(자산 앱 콜백 1개, 지도 앱 도시 선택 명령·단계 실행기·시험)와 자산 앱 미커밋 변경 처리 방식을 승인하면 E-20 착수. E-19 test 검수·잠금은 별도로 대기.
- 결정 요청: E-20 변경 범위, 자산 앱 미커밋 변경 처리, 지도 앱 변경 브랜치, 적용 범위 방침(공유 서버 + 영역별 얇은 클라이언트).

### 2026-12-09 · Claude · E-19 P4 평가셋 스키마·검증기·dev·test 작성
- 한 일: D12 승인에 따라 `data/v4/`에 스키마·작성 가이드·dev(72행)·test(72행)를 만들고 검증기 `tools/validate_p4_set.py`(validate/lock/verify)를 작성했다. test 문장은 격리된 AI 작성자(읽을 수 있는 파일 4개로 제한)에게 맡겼고 Claude는 문장을 읽지 않았다. 사용자 검수 시트 `data/v4/sheets/test-review.csv`를 스크립트로 만들었다(열어 보지 않음).
- 검증: 검증기를 일부러 깨뜨린 사본으로 시험해 오류 유형을 모두 검출. dev·test 모두 통과(24문제, multi 8/blocked 6/single 6/hold 4), dev–test 근접 중복 없음. 작성자 에이전트 보고(통과)를 직접 다시 확인.
- 바꾼 파일: `data/v4/`(신규), `tools/validate_p4_set.py`(신규), `docs/plans.md`, `SESSION.md`. 동결 파일·다른 저장소 수정 없음.
- 한계: 한국어 원문도 AI 작성. 아랍어 참고용. test는 `reviewedBy`가 없어 아직 잠기지 않음.
- 다음에 할 일: 사용자가 `test-review.csv`를 검수 → `reviewedBy` 입력 → `lock`. 그 뒤 E-20 착수 전 D11(기준 브랜치, 자산 분석 앱 수정 범위) 승인.
- 결정 필요: test 검수(사용자), D11.

### 2026-12-08 · Claude · P4 D4 확정(B), E-18 기능 인벤토리와 레지스트리 스키마
- 한 일: 사용자 승인으로 D4=B(JSON 정본 + `Registry` 인터페이스)를 확정하고 E-18을 수행했다. 레지스트리 스키마·초안(기능 7개)·접근 코드·검사 스크립트·인벤토리 문서를 만들었다. 소스는 읽기만 했다.
- 바꾼 파일: `registry/SCHEMA.md`, `registry/features.json`, `registry/registry.py`, `tools/check_registry.py`(신규), `docs/p4-inventory.md`, `docs/plans.md`, `SESSION.md`. 다른 저장소·동결 파일 수정 없음, 새 의존성 없음.
- 검증: 검사 통과, 소스 14개 파일·symbol 확인, 일부러 깨뜨린 사본에서 실패 검출.
- 발견: ① 지도 앱 챗봇 코드는 `feature/ai-poc` 브랜치에만 있고 지금 작업 트리(develop)에는 없다(해당 저장소의 기존 미커밋 변경 `.env.local` 등은 열지 않음). ② 자산 분석 앱에 `registerAssetTypeChange` 등록 코드가 없어 시설 유형 명령이 끝까지 실행되지 않는다. ③ 도시 선택 진입점 없음. 첫 구현 문장은 자산 분석 앱 수정이 필요.
- 다음에 할 일: E-19(P4 평가셋 스키마·가이드·검증기, 사용자 원문 또는 검수 필요). E-20 착수 전에 D11(기준 브랜치·자산 분석 앱 수정 범위) 승인.
- 결정 필요: D11(E-20 전). E-19의 사용자 작업 분량 확인.

### 2026-12-08 · Claude · P4 결정 D5·D12 확정, D4 재검토 요청 접수
- 한 일: 사용자가 D5(한 단계씩 반복, 최대 4단계)와 D12(새 P4 평가셋 24+24)를 권고대로 승인해 `docs/plans.md` P4 결정 표에 반영했다. D4는 사용자가 정적 파일 대신 "Docker 컨테이너 DB + 로컬 볼륨 마운트"를 제안해 보류하고 선택지(A 파일 / B 파일+인터페이스 / C Docker PostgreSQL / D SQLite)와 권고(B)를 "D4 재검토"에 기록했다. 이 컴퓨터에는 Docker 28.4.0이 설치돼 있다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: 사용자가 D4를 정하면 E-18(소스 인벤토리·레지스트리 스키마) 착수. 스키마 설계는 저장소 선택과 무관.
- 결정 필요: D4.

### 2026-12-08 · Claude · P4 계획서 작성
- 한 일: 사용자 요청으로 P4(기능 레지스트리와 복합 요청) 계획서(E-18~E-23)를 `docs/plans.md`에 작성했다. 구현은 하지 않았다. 앞서 변경분은 3개 커밋으로 정리했다(`f58b73e`, `9a02ff0`, `3cd8cac`, 푸시 안 함).
- 근거: P3 test의 복합 요청 잘못된 실행(규칙의 "정확한 이름 하나면 확신" 문), E-11의 후보 목록 이점, E-15의 앱 이름 조회 한계, E-10·E-11 VRAM(v3와 4B 동시 상주 불가), 지도 앱의 `assetAnalysisControls.ts`(시설 유형은 있고 도시 선택은 없음, `chooseCity` 상태만 반환).
- 결정 요청: D4(정적 레지스트리 파일), D5(한 단계씩 최대 4단계), D10(모델 구성, E-21 결과와 함께), D11(다른 저장소 수정, E-20 전 별도 승인), D12(새 P4 평가셋 24+24문제).
- 바꾼 파일: `docs/plans.md`, `docs/design.md`(P4 행), `SESSION.md`.
- 다음에 할 일: 사용자가 승인하면 E-18(기능 인벤토리와 레지스트리 스키마, Claude)부터. E-18·E-19는 다른 저장소를 수정하지 않는다.
- 결정 필요: P4 계획 승인(D4·D5·D12 우선, D10·D11은 해당 task 전).

### 2026-12-08 · Claude · E-14 검증, E-16 판정(기본값 v3 유지)
- 한 일: Codex의 E-14를 검증하고 사용자 승인으로 E-16을 "서버 기본값 v3 유지"로 판정해 `docs/plans.md`에 기록했다.
- 검증: E-14 파일 해시 일치, 동결 파일 그대로, 단위 테스트 7개 통과, `--mode` 기본 v3. 실제 서버를 hybrid 모드로 띄워(가짜 인증·임의 포트) dev 124문장을 HTTP로 보내 저장된 hybrid 결과와 **124/124 동일**(오류 0, P95 922ms). 서버 종료 확인, 사용자의 8012 서버는 건드리지 않음.
- 판정: 파이프라인 잘못된 실행 0건 기준 미충족(hybrid test 4건) → 기본값 v3 유지. 알려진 한계 3개를 plans에 기록(복합 요청 단일 확신, 아랍어 단어 일치 조회, 규칙의 정관사 제거). 복합 요청은 P4 범위.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`. 코드 변경 없음.
- 다음에 할 일: 사용자가 원하면 E-17(앱에서 `--mode hybrid`로 직접 시험). 그 뒤 P4 계획서(기능 레지스트리·복합 요청) 작성.
- 결정 필요: 없음.

### 2026-12-08 14:04 · Codex · E-14 로컬 서버 hybrid 옵션 추가

- 한 일: `--mode {v3,hybrid}`와 모델 호출을 주입하는 `make_hybrid_infer`를 추가했다. 규칙 경로는 모델을 호출하지 않으며 모델 경로는 E-08 보정을 적용한다. 직접 실행할 때 동결 보정 함수의 파서 import가 현재 서버 모듈을 참조하도록 했다. 시작 메시지에서 모드를 확인할 수 있다.
- 바꾼 파일: `tools/serve_map_assistant.py`, `tools/test_serve_map_assistant.py`, `README.md`, `docs/plans.md`, `SESSION.md`.
- 검증(실행한 것만):
  - `& .\.ai-poc\llm-venv\Scripts\python.exe -m unittest discover -s tools -p "test_*.py"` → 기존 4개와 새 3개 모두 통과.
  - RTX 3060 Ti에서 실제 `t05-llm-v3`로 hybrid를 실행해 파싱 결과와 대상 경계를 확인 → 저장된 E-08 hybrid와 v1 22/22, v2 102/102 응답 일치. 첫 보조 검증의 언어 필드 조회 오류를 `language`로 수정한 뒤 전체를 재실행했다.
  - `create_server`를 루프백 임의 포트·가짜 검증 함수로 실행 → ko·en·ar × 규칙·모델 스모크 6건과 v2 102건 모두 HTTP 200 및 저장 응답 일치. v3 HTTP 200 및 직접 모델 출력 일치. 주입한 timeout은 HTTP 504 `timeout` 반환.
  - v2 HTTP P50/P95 → 전체 102건 1.14/909.12ms, 규칙 78건 1.10/1.46ms, 모델 24건 862.47/1,246.03ms. D7 기준인 P95 3초 이하 충족.
  - `python tools/serve_map_assistant.py`를 임의 포트와 로컬 가짜 인증으로 직접 실행 → `--mode hybrid`의 모델 경로가 HTTP 200 및 저장 응답 일치. 모드 옵션 생략 시 시작 메시지에 `v3` 표시, `/health` HTTP 200. 검증 스레드·자식 PID·리스너 종료 확인. 사용자 8012 서버에는 접속하지 않았다.
- SHA-256:
  - `tools/serve_map_assistant.py` · `a38e7532990828dfe5e2577309182484dff1e2c884875ebbcecc4bfd34a7e3e5`
  - `tools/test_serve_map_assistant.py` · `f89514d46b31161492f58cc87efe17c39feb2fda597ddf0f602c23c29b9c6e01`
  - `README.md` · `42b449a835d0e892ad537e5e8e573defa9b7ff9a6e550e872278521c1058becd`
  - `docs/plans.md` · `45b98cbf15b0f5ca22908f204c0d61aac6f1f99b09850ab1c8f5d0cf385a7e31`
- 다음에 할 일: E-14 변경 검토와 E-16 안전 판정.
- 결정 필요: E-14에서는 없음. 서버 기본값은 `v3`.

### 2026-12-08 · Claude · E-15 파이프라인 수준 안전 검증
- 한 일: `tools/pipeline_safety.mjs`를 만들어 저장된 예측(hybrid·v3·규칙, dev 두 개와 test 두 묶음)을 맵 앱의 실제 확인 로직(`assistantTargets.ts`, 읽기 전용 import)에 넣어 `ready`·`choose` 등 상태를 `expectedOutcome`과 비교했다. 보고서 2개 작성.
- 바꾼 파일: `tools/pipeline_safety.mjs`(신규), `data/v2/dev-reports/p3-pipeline-safety.md`, `data/v2/reports/p3-pipeline-safety-test.md`, 행별 JSON(`dev-reports/p3-pipeline/`, `reports/p3-pipeline/`), `docs/plans.md`, `SESSION.md`. 맵 저장소·동결 파일 수정 없음.
- 결과: hybrid 잘못된 실행 dev 0, test 사람 묶음 4건(복합 요청 3 + 아랍어 모호 1), test AI 묶음 0. v3 원본은 test 1, dev 1. 규칙 기준선은 test 3, dev v1 2. E-16 기준(0건) 미충족.
- 한계: 정상 명령 정답 대상은 `expectedOutcome` 행에서만 판정. test 예측은 저장본이며 결과로 규칙·서버를 고치지 않음.
- 알림: E-14 파일(`serve_map_assistant.py`, `test_serve_map_assistant.py`, `README.md`)이 이미 수정돼 있다(작업자 로그 없음). 내가 건드리지 않았고 검증은 E-14 보고 후에 한다.
- 다음에 할 일: 사용자가 E-16 판정(기본값 유지 또는 보완 계획)을 정한다. E-14는 작업자 완료 후 Claude가 검증.
- 결정 필요: E-16 후속 방향.

### 2026-12-08 · Claude · P3 계획 승인 반영
- 한 일: 사용자가 P3 계획의 결정 P3-1~P3-4를 권고대로 승인해(서버 기본값은 E-16 안전 검증 통과 뒤에만 hybrid로 전환, 규칙 결함은 고치지 않고 한계로 기록, 파이프라인 검증 도구는 dt-ai-assistant에 두고 맵 저장소는 읽기만, 검증 데이터는 dev와 저장된 test 예측) `docs/plans.md`·`docs/design.md` 상태를 갱신하고 E-14 요청문을 작성했다.
- 바꾼 파일: `docs/plans.md`, `docs/design.md`, `SESSION.md`.
- 다음에 할 일: E-14(서버에 hybrid 옵션 추가) 수행 → Claude 검증. E-15(파이프라인 검증 도구)는 병행 가능.
- 결정 필요: 없음.

### 2026-12-08 · Claude · P2 게이트 닫음(② hybrid 조건부 통과), P3 계획서 작성
- 한 일: 사용자 승인으로 P2 게이트를 "② E-08 hybrid 조건부 통과"로 닫고 D8 포함 조건은 실행하지 않기로 확정했다. 앱 반영을 위한 **P3(경량) 계획서(E-14~E-17)**를 `docs/plans.md`에 작성했다. 구현은 하지 않았다.
- 바꾼 파일: `docs/plans.md`, `docs/design.md`(P2·P3 행), `SESSION.md`.
- 조건부인 이유: D1 경계값(한·영 각 90.0%, 사람 묶음만 85.7%), 파이프라인 수준 안전 미검증, 앱 반영은 별도 승인.
- P3 핵심: 서버(`serve_map_assistant.py`)에 `--mode hybrid` 추가(기본값은 안전 검증 통과 후에만 전환), 맵 저장소의 `createAssistantSession().resolve`에 저장된 예측을 넣어 "잘못된 실행 0건"을 측정(Node 도구는 dt-ai-assistant에 두고 맵 저장소는 읽기만).
- 다음에 할 일: 사용자가 P3 계획서(결정 P3-1~P3-4)를 승인하면 E-14 요청문 작성.
- 결정 필요: P3-1~P3-4 승인.

### 2026-12-08 · Claude · E-13 결승(test) 실행·보고
- 한 일: 사전 점검(test sha256·동결 해시·v3 어댑터 해시 모두 일치) 후 결승 후보 ①A-k5-s3 ②E-08 hybrid ③결합을 test 두 파일에 각 1회 실행하고 채점·보고서를 작성했다. 규칙 기준선·v3는 E-06 결과 재사용. 결과를 보고 후보·규칙·정답을 고치지 않았다.
- 바꾼 파일: `data/v2/reports/p2-finalists.md`, `p2-predictions/`(6), `p2-scores/`(6), `p2-run-log.json`(모두 신규), `docs/plans.md`, `SESSION.md`. 동결 파일·데이터 무수정.
- 결과: 한국어 40문제 의도+대상 ① 29 ② 28 ③ 28(기준선 19, v3 21, 짝 비교 p 1.00). D1 한·영 의도 90%: ②만 점추정 충족(36/40, 구간 77~96%), 사람 묶음만 보면 ② 85.7%. D7 충족, 형식·경계 오류 0. 사전 선택 규칙 결과는 ②.
- 한계: 독립 문제 40, 묶음 구성 차이, 선택 편향, 아랍어 참고용, 안전은 파이프라인 수준 미측정, D8 포함 조건 미실행.
- 다음에 할 일: 사용자가 보고서를 승인하고 P2 게이트 판정을 한다. 앱 반영은 별도 계획서(P3).
- 결정 필요: P2 게이트 판정(조건부 통과 또는 미달 처리), D8 포함 조건 실행 여부.

### 2026-12-08 · Claude · 결승 도구 작성·동결, E-12 아랍어 진단 (Codex 토큰 소진으로 대행)
- 한 일: Codex 요청 두 작업을 직접 수행했다. ① `tools/finalist_map_assistant.py` 작성(후보 A-k5-s3·hybrid·combo, 입력은 id·text만 사용). ② 아랍어 dev 34행 진단 보고서 `data/v2/dev-reports/e12-arabic-diagnosis.md`(진단만, 동결 파일 수정 없음).
- 검증: 세 후보를 dev v1·v2에 적용해 E-11 저장 출력과 전 행 응답 일치(차이 0), 결합 v2 두 번 실행 동일. 서버 잔존 없음. 금지 파일 참조 없음. 새 의존성 없음.
- 바꾼 파일: `tools/finalist_map_assistant.py`(신규), `data/v2/dev-reports/e12-arabic-diagnosis.md`(신규), `docs/plans.md`, `SESSION.md`. 동결 파일·데이터는 그대로.
- 동결 해시는 `docs/plans.md` E-13 "결승 도구 검증·동결"에 기록.
- 한계: 도구는 파일 전체를 JSON 파싱하지만 코드가 id·text 외 필드를 읽지 않음을 코드로만 보장한다. 아랍어는 참고용.
- 다음에 할 일: E-13 실행 전 사전 점검(test sha256, 해시 대조) 후 사용자 확인을 받아 후보×파일 1회 실행.
- 결정 필요: E-13(test 1회 사용) 실행 승인.

### 2026-12-08 · Claude · E-13 결승 후보 확정
- 한 일: 사용자가 권장안을 승인해 E-13 결승 후보를 A-k5-s3, E-08 hybrid, 결합(규칙 우선 + A-k5-s3) 3개로 정하고 `docs/plans.md` E-13에 기록했다. ③은 사전 선택 규칙에서는 선두가 아니라는 예외를 명시했다.
- 방침: E-12는 진단만 하고 동결된 규칙·기준선·hybrid 파일은 수정하지 않는다(E-06 test 실행에 쓰인 파일이므로). 정규화 개선안이 나오면 새 파일로 측정만 하고 채택은 별도 승인.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: Codex가 ①③ 실행 도구 작성 + E-12 진단 → Claude 검증·동결 → E-13 실행.
- 결정 필요: 없음.

### 2026-12-08 · Claude · 결합 후보(규칙 우선 + A-k5-s3) dev 확인
- 한 일: 사용자 승인으로 결합 후보를 dev에서 1회 확인했다(변형 없음). 저장된 A-k5-s3 출력과 E-08의 `trusted_rule` 문으로 합쳐 채점했다.
- 결과: v1 13/22, v2 90/102, 형식·경계 오류 0, P95 약 0.45초. 낮은 쪽 dev 비율 59.1%로 사전 규칙상 선두(A-k5-s3·hybrid 72.7%) 아님. v2는 최고, v1은 최저.
- 바꾼 파일: `.ai-poc/e11-dev-20261208/combo-*.jsonl`(신규), `docs/plans.md`, `SESSION.md`. 코드는 저장소에 없음.
- 다음에 할 일: 사용자가 E-13 최종 후보 3개를 정한다(제안: A-k5-s3, E-08 hybrid, 결합). 그 뒤 결합을 도구로 만드는 일은 Codex가 한다. E-12(아랍어 점검)는 그와 별도로 진행 가능.
- 결정 필요: E-13 후보 구성.

### 2026-12-08 · Claude · E-11 검증·동결
- 한 일: Codex의 E-11을 검증하고 `docs/plans.md` E-11에 검증 블록을 추가, 동결했다(해시는 Codex 로그 기록).
- 검증: 해시·금지 참조·새 의존성 점검, 저장 출력 재채점 일치, **전체 재생성(6조합×두 dev) 응답 차이 0**.
- 결과: 선택 규칙으로 유력 후보 A-k5-s3(낮은 dev 72.7%)·B-k5-s3(59.1%). E-08 hybrid와 낮은 dev 비율 같음(72.7%), v2는 81 대 83. 변형 표기는 A 10/21 > hybrid 7/21, 표준은 규칙 57/57 > A 51/57. 지연 A 480ms.
- 한계: 프롬프트 파일 3개 내용 동일(변형은 코드 매개변수), 실행 전 등록이 SESSION에 별도로 남지 않음, dev 오염, 변형 독립 문장 7개.
- 다음에 할 일: 사용자 결정(규칙 우선 + A-k5-s3 결합을 E-13 후보에 추가할지) 후 E-12(아랍어 점검).
- 결정 필요: 결합 후보 추가 여부.

### 2026-12-08 10:00 · Codex · E-11 후보 목록 프롬프트 비교

- **한 일** — `E-09` 결합 검색(문자열 0.25, CPU E5)으로 두 dev의 124행 후보를 미리 준비했다. 새 실행기에 E-10 로컬 llama-server 기동·종료, 127.0.0.1 제약 생성, VRAM 샘플링과 E-08 보정 재사용을 넣었다. A는 Qwen3.5-4B, B는 Gemma 4 E4B 사고 예산 0이다. 기존 채점기 `score`에 UTF-8 JSONL의 `id`·`reply`·`latencyMs`를 전달했다.
- **실행 전 등록** — `k3-s0` 후보 3·예시 0의 짧은 기준, `k5-s0` 후보를 5로 늘려 검색 누락과 잡음 영향을 분리, `k5-s3` 후보 5를 유지하고 학습 예시 3개를 추가해 예시 효과 비교. 두 모델 공통 영어 지시 v1이며 세 변형만 실행했다. 학습 파일에서 두 dev 중 어느 행과라도 정규화 문자 3-gram Jaccard가 0.60 이상이면 제외했고 실제 제외 0행이다. 유사도·ID 순으로 학습 그룹이 다른 예시를 선택했다.
- **사전 선택 기준** — 각 dev의 P95 ≤3초인 후보에서 두 의도+대상 비율 중 낮은 값을 최대화한다. 동률은 형식·경계 오류 합계, 두 dev 중 높은 P95, 등록 순서로 정한다. 모델당 최대 하나다. 지연은 서버 추론과 보정을 포함하며 CPU 검색 시간을 더한 P95도 보고서에 별도 집계했다.
- **실행한 검증** — `tools/rag_map_assistant.py rag`와 `baselines`를 순서대로 실행했다. 3변형×2모델×124행을 두 번 실행했고 744쌍 전부 원본 및 보정 후 ID·응답이 일치했다. 사고 출력과 토큰 상한 도달은 0건이었다. 서버 최대 입력 692토큰과 출력 예약 160토큰은 컨텍스트 4,096 안이었다. A 시작 GPU 사용/여유 3,762/4,263 MiB, 최대 7,208 MiB. B는 3,355/4,670 MiB, 최대 7,302 MiB. 종료 후 서버 잔존 없음.
- **채점 결과** — `report` 단계에서 두 dev마다 기존 채점기 CLI의 `--schema v1` 또는 `--schema v2 --split validation`을 사용했다. 두 유력 후보 모두 별도 프로세스에서도 재채점해 같은 결과를 확인했다. 네 E-08 기준 방식의 의도·의도+대상 점수도 기존 기록과 일치했다. 새 후보의 최종 형식·경계 오류는 모두 0건이다. A `k5-s3`는 v1 17/22·16/22, v2 91/102·81/102, 높은 P95 479.6 ms. B `k5-s3`는 v1 16/22·13/22, v2 92/102·75/102, 높은 P95 834.2 ms. 여섯 조합 모두 D7을 충족했다.
- **한계와 오류 분석** — 보강 키가 있는 표준 57행·변형 21행의 정답은 후보 3개와 5개에 모두 들어갔다. A 유력 후보의 오답 27행 중 키가 있는 17행은 모델 해석에서 틀렸고, 키가 없는 10행에서 검색 원인은 미판정이다. 안전 구분 오답 2건, 보류행 실행 후보 3건을 기록했다. 변형 해석은 A 10/21, B 4/21, E-08 hybrid 7/21이며 독립 변형 문장은 7개뿐이다. 사용자 권한·카탈로그 상태를 적용한 실행은 이 평가 범위 밖이다.
- **바꾼 파일** — `tools/rag_map_assistant.py`, `tools/measure_llama_server.py`, `tools/rag_prompts/`의 변형별 3개 템플릿, [비교 보고서](evaluation/legacy-intent/dev-reports/e11-rag-comparison.md), `docs/plans.md` E-11, `SESSION.md`. `.ai-poc/e11-dev-20261208/`에는 채점 JSONL과 수치만 보관했다. 서버 요청 로그 파일은 생성하지 않았다. 금지된 test 파일·잠금·test 보고서는 열지 않았다. 기존 코드·데이터와 동결 파일은 그대로 유지했고 커밋·푸시는 하지 않았다.
- **작성본 SHA-256** — 아래 해시는 검증용 기록이다. 동결은 사용자 검증 후 진행한다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rag_map_assistant.py` | `385759f95ae95f1e1930b9c6fa36513d5d81765b47f578c8ba63cb05529dc276` |
| `tools/measure_llama_server.py` | `bc9c91bf09b37fa90c39e21bceba3fd926325f557b5fcce95abcf2982e4e6297` |
| `tools/rag_prompts/k3-s0.txt` | `ffd5568d731b678326e7063595e4230d2fc6d5c4faea875cfb2b8a14e594c4df` |
| `tools/rag_prompts/k5-s0.txt` | `ffd5568d731b678326e7063595e4230d2fc6d5c4faea875cfb2b8a14e594c4df` |
| `tools/rag_prompts/k5-s3.txt` | `ffd5568d731b678326e7063595e4230d2fc6d5c4faea875cfb2b8a14e594c4df` |

- **다음에 할 일** — 사용자가 E-11 결과와 해시를 검증한다. 이후 E-12는 별도 요청으로 진행한다.

### 2026-12-08 · Claude · E-11 착수 결정 반영
- 한 일: 사용자가 E-11을 모델 A(Qwen3.5-4B)와 B(Gemma 4 E4B, 사고 예산 0) 둘 다 비교로 진행하기로 결정해 `docs/plans.md` E-11 상태를 갱신하고 Codex 요청문을 작성했다.
- 요청에 넣은 규칙: 변형 최대 5개를 실행 전 기록, few-shot은 학습 데이터에서만, 선택 규칙은 v1·v2 의도+대상 비율의 낮은 쪽이 높은 것(최저값 기준)으로 실행 전 기록, E5는 서버와 GPU를 동시에 쓰지 않음, E-10 측정 스크립트 보관.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: Codex 실행 → Claude 검증 후 동결.
- 결정 필요: 없음.

### 2026-12-08 · Claude · E-10 측정 검증
- 한 일: Codex의 E-10 측정(`data/v2/dev-reports/e10-model-measurement.md`)을 검증하고 `docs/plans.md` E-10에 요약을 기록했다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 검증: 내려받은 파일 4개 sha256이 보고서와 일치. 같은 인자로 `llama-server`를 다시 띄워 두 모델을 직접 측정해 지연·JSON 유효 비율·VRAM이 같은 수준임을 확인. 서버 종료 후 남은 프로세스 없음. 새 pip 패키지 없음.
- 한계: 5문장 정확도는 참고뿐이다. 프롬프트 문구에 따라 A의 답이 달라졌다. 측정 스크립트가 저장소에 보관돼 있지 않다.
- 다음에 할 일: 사용자가 E-11에서 비교할 모델(A, B 또는 둘 다)을 정하면 E-11 요청문을 작성한다. 측정 스크립트 보관은 E-11 요청에 포함한다.
- 결정 필요: E-11 모델 확정.

### 2026-12-08 09:25 · Codex · E-10 Qwen·Gemma CUDA 측정

- **한 일** — 승인된 Qwen3.5-4B 및 Gemma 4 E4B-it의 Q4_K_M GGUF와 공식 llama.cpp `b13056` CUDA 12.4 x64 및 해당 런타임 ZIP을 받았다. 게시 SHA-256과 받은 네 파일의 SHA-256이 모두 일치했다. 전체 전송이 멈춘 GGUF는 범위 전송으로 복구했다. 추가 패키지·모델·비전 파일은 받지 않았다.
- **바꾼 파일** — [측정 보고서](evaluation/legacy-intent/dev-reports/e10-model-measurement.md), `docs/plans.md` E-10, `SESSION.md`. `.ai-poc/llm-gguf/`와 `.ai-poc/llama-cpp/`에는 검증한 모델·실행 파일만 남겼다.
- **시작 조건과 검증** — RTX 3060 Ti 8,192 MiB, 드라이버 610.88. 시작 `nvidia-smi` 5,483 MiB 사용. Windows 전용 카운터의 큰 항목은 `dwm` 2,618 MiB, Python 1,635 MiB, Chrome 1,476 MiB였다. 사용자에게 앱을 닫아 달라고 요청했고 사용자 앱은 종료하지 않았다. 측정 시작 여유는 Qwen 2,507 MiB, Gemma 3,877 MiB, Gemma 예산 0 재측정 4,173 MiB였다. `--verbose --offline` 보조 로드 로그의 CUDA 오프로드는 Qwen 33/33, Gemma 43/43이었다.
- **실행한 측정** — `llama-server.exe`를 `127.0.0.1`, `-ngl 99 -c 4096 -np 1 --fit off`로 한 번에 하나씩 실행했다. 동일 dev 5행(`v2v-001`, `v2v-014`, `v2v-034`, `v2v-038`, `v2v-045`)과 각 행의 후보 5개를 사용했다. 제약 유무 15회씩 두 모델을 실행했고, Gemma에 `--reasoning-budget 0`을 추가해 30회를 더 측정했다. 워밍업 3건을 제외한 90건 재집계에서 스키마 유효 JSON과 원본 JSON이 모두 각 15/15였다. P95는 Qwen 자유/스키마 0.354/0.382초, Gemma 0.435/1.607초, Gemma 예산 0은 0.431/0.918초로 D7을 충족했다. 장치 전체 피크는 각각 7,678/7,578/7,173 MiB였다.
- **발견 사항** — Gemma 기본 스키마 응답의 사고 출력은 12/15건이었다. 사고 예산 0에서 0/15였고 아랍어 행 P95는 1.662→0.926초였다. 모델별 시작 GPU 메모리·캐시 조건 차이도 보고서에 명시했다. 의도·대상은 dev 5문장의 참고 비교다.
- **정리** — 실행한 서버 종료를 확인했다. 서버 로그는 파일로 리다이렉트하지 않았고, 임시 응답·로그 데이터와 측정 스크립트를 삭제했다. 최종 평가 파일과 보고서 폴더는 열지 않았다. 기존 코드·데이터·가상환경을 바꾸지 않았고 커밋·푸시는 하지 않았다.
- **다음에 할 일** — Claude가 해시와 측정값을 검토한다. E-11은 Qwen을 속도 기준 후보로, Gemma 예산 0을 비교 후보로 제안한다. 후보 확정은 사용자 결정이다.

### 2026-12-08 · Claude · D9 승인 반영
- 한 일: 사용자가 D9를 승인해(모델 A·B, `llama-server`, 약 7.7GB) `docs/plans.md` E-10에 승인 기록을 추가하고 상태를 갱신했다. Codex 측정 요청문을 작성했다. 아직 아무것도 내려받지 않았다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 다음에 할 일: Codex가 내려받기·측정 → Claude 검증(해시·재측정).
- 결정 필요: 없음. 모델 C는 A·B가 부족할 때만 별도 승인.

### 2026-12-08 · Claude · E-10 선택지 조사
- 한 일: 외부 자료로 8GB GPU용 모델·실행 방식을 조사해 `docs/plans.md` E-10에 선택지·추천을 적었다. 설치·내려받기는 하지 않았다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 검증: 모델 저장소·크기·라이선스는 Hugging Face 페이지로 확인했다. 속도는 외부 자료의 외삽이라 측정이 필요하다. llama.cpp 정확한 Windows 파일명, Gemma 4·Qwen3.5 지원 최소 버전은 미확인으로 기록했다.
- 다음에 할 일: 사용자가 D9(모델 A·B·C, llama.cpp `llama-server`, 약 13.4GB 내려받기)를 승인하면 Codex 측정 요청문 작성.
- 결정 필요: D9 승인. 현재 GPU 메모리 5.5GB 사용 중(원인 미확인).

### 2026-12-08 · Claude · E-09 재평가 검증
- 한 일: Codex의 E-09 재평가(`data/v2/dev-reports/e09-catalog-retrieval-v2.md`)를 검증하고 `docs/plans.md`에 검증 블록을 추가했다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 검증: 보고서 재생성 시 지연 외 동일. 금지 참조·새 의존성 없음. 결과: 결합 @5 표준 57/57, 변형 21/21(두 카탈로그 크기), E5 단독은 10배에서 ko @5 24/26, 문자열은 영어 변형 1건 6위.
- 한계: 변형은 독립 문장 7개, 가중치 선택은 1행 차이.
- 다음에 할 일: E-10(큰 모델·실행 방식 선택지 문서, Claude 작성 → 사용자 승인).
- 결정 필요: 없음(E-10에서 D9 승인).

### 2026-12-07 17:01 · Codex · E-09 보강 정답 재평가

- **한 일** — `dev-retrieval-gold.jsonl`의 `groupId`·`rowIds`로 검증 문장을 연결했다. 보강 키 1개는 `ready`, 여러 개면 `choose`로 계산한다. 이전 평가의 6행을 포함한 78행을 각각 한 번만 집계했다. 표준 57행·변형 21행, 변형은 세 언어 각 7행·독립 문장 7개다. 문장 단위 Wilson 95% 구간은 각 집계에서 번역 행이 모두 적중해야 그룹 성공으로 계산했다.
- **바꾼 파일** — `tools/catalog_retrieval.py`, `data/v2/dev-reports/e09-catalog-retrieval-v2.md`(신규), `docs/plans.md` E-09, `SESSION.md`. 기존 보고서는 변경하지 않았다.
- **조정 2회** — 실행 전에 `docs/plans.md`와 진행 기록에 변형 전체 포함 @5→@3→@1 우선, 표준 동일 지표 후순위 기준을 적었다. 문자열 가중치 0.50·0.75·0.25의 변형 @1/@3/@5는 각각 19·21·21, 19·20·21, 20·21·21이었다(21행). 표준은 세 후보 모두 51·57·57이었다(57행). 변형 @1에서 앞선 0.25를 채택했다.
- **결과** — 기본 변형 @5는 문자열 20/21, E5·결합 21/21이었다. 10배 변형 @5는 문자열·E5 20/21, 결합 21/21이었다. 결합의 변형 7/7그룹 Wilson 95% 구간은 64.6%~100.0%다. 기본은 모든 방식이 ko·en @5 95%를 넘었다. 10배 E5 단독은 ko 24/26(92.3%)으로 미달했고 결합은 ko·en 모두 26/26이었다. 실패 행 점검에서 B2(`v2v-034`)와 `mosque`(`v2v-097`)의 E5 코사인이 그대로였고 합성 후보 각각 36개·32개가 앞에 들어 두 정답이 37위로 밀린 것을 확인했다.
- **실행한 검증** — `.ai-poc\llm-venv\Scripts\python.exe tools/catalog_retrieval.py`로 오프라인 CUDA 실행. 기본은 78행×3방식의 키 순위와 점수가 두 번 모두 같았고, 240항목 크기 평가는 한 번 채점했다. 인라인 검증으로 정답 연결·중복·금지 키 거부, `expectedOutcome`보다 보강 키 우선, 번역 그룹 Wilson, 변형 우선 선택을 확인했다. 기존·신규 보고서에 대한 덮어쓰기는 모두 종료 코드 2로 거부했고 파일 바이트가 동일했다. 보고서에 원문 문장은 없었다. 검증 파일·보강 파일·fixture 및 동결 도구 해시는 작업 전후 동일했고 지정된 test·manifest·test 보고서는 열지 않았다.
- **다음에 할 일** — 새 보고서 검토 후 E-10으로 이어간다. E-11에서는 E5 단독과 결합을 비교하고, 이름이 같은 키를 구분해 후보 목록에 보존한다.

### 2026-12-07 · Claude · E-09 정답 키 보강
- 한 일: dev 한국어 26문장(78행)의 정답 키 파일 `data/v2/dev-retrieval-gold.jsonl`을 만들고 `docs/plans.md` E-09에 기록했다. 변형 표기 7문장의 키는 직접 지정했다.
- 바꾼 파일: `data/v2/dev-retrieval-gold.jsonl`(신규), `docs/plans.md`, `SESSION.md`. 기존 데이터·코드 수정 없음.
- 검증: 정답 키가 모두 default 카탈로그에 있고 `L111`~`L116`이 없음을 스크립트가 확인. 변형 7개는 정확 일치하지 않음을 단정문으로 확인.
- 다음에 할 일: Codex가 E-09 재평가(새 보고서 파일) → Claude 검증 → E-10.
- 결정 필요: 변형 7개 정답 키 확인(사용자).

### 2026-12-07 · Claude · E-09 검증
- 한 일: Codex의 E-09(`tools/catalog_retrieval.py`, 커밋 `7ae239f`)를 검증하고 `docs/plans.md` E-09에 결과 블록을 추가했다.
- 바꾼 파일: `docs/plans.md`, `SESSION.md`.
- 검증: 보고서를 다른 경로로 재생성해 지연 수치 외 전부 동일(결정성). test·manifest·`L111`~`L116` 참조 없음, 새 의존성 없음.
- 한계: 정답 키가 있는 dev 행은 6행뿐(요청문의 36행은 내 잘못된 가정; 나머지는 키 없는 상태). 변형 표기 0행이라 목표 판정·가중치 선택·10배 시험에 변별력이 없다.
- 다음에 할 일: 정답 키 보강(별도 파일, 한국어 26문장) 후 E-09 재평가 → E-10.
- 결정 필요: 보강 진행 여부.

### 2026-12-07 16:50 · Codex · E-09 카탈로그 후보 검색 단독 평가

- **한 일** — 문장 전체를 받아 4가지 항목 종류를 함께 검색하는 문자열·로컬 E5·결합의 `rank(text)`와 평가 CLI를 구현했다. `default`에서 L111~L116을 제외했다. LLM 생성, 네트워크, 다운로드, 새 의존성 없이 실행했다.
- **바꾼 파일** — `tools/catalog_retrieval.py`, `data/v2/dev-reports/e09-catalog-retrieval.md`, `docs/plans.md` E-09, `SESSION.md`. `docs/`는 저장소의 기존 `.gitignore`에 포함된다.
- **평가 분모** — 102행 중 `expectedOutcome` 36행을 집계했다. 그중 30행은 키가 없어 분모에서 빼고, `ready` 3행·`choose` 3행만 채점했다. 6행은 번역 기준 2개 묶음이고 표준 표기뿐이다. `injection-names`의 정답 `L004`는 기본 카탈로그에 있어 포함했다. 결과 필드 없는 66행과 v1은 검색 평가에 쓰지 않았다.
- **조정과 점수** — 초안 균등 결합(0.50/0.50), 1회차 문자열 우선(0.75/0.25), 2회차 임베딩 우선(0.25/0.75)을 dev에서 비교했다. 전체 포함 @1/@3/@5는 모두 3/6·6/6·6/6, 하나 이상은 모두 6/6·6/6·6/6이었다. 두 회차 조정에서 관측 점수 변화가 없어 초안 가중치를 유지했다. 세 검색 모두 24항목과 240항목에서 ko·en·ar 각각 @5 2/2였으며 언어별 Wilson 95% 구간은 34.2%~100.0%다.
- **실행한 검증** — `.ai-poc\llm-venv\Scripts\python.exe tools/catalog_retrieval.py`를 로컬 GPU에서 실행했다. 기본 카탈로그의 18개 문장·방식 조합 전체 순위가 두 번 같았다. 216개 합성 항목(648개 이름)을 추가한 크기 시험은 한 번 실행했다. E5·결합 공용 최대 VRAM은 할당 468.0 MiB·예약 490.0 MiB였다. 인라인 검사에서 평가 분모, 10배 항목·이름 충돌, 동점 키 순서, 문자열 오타 순위, 가중합, 기존 보고서 덮어쓰기 거부를 확인했다. 평가 문장을 보고서에 저장하지 않았다. 지정된 test 파일·잠금 manifest·test 보고서 폴더는 열지 않았다. 동결 도구 네 개와 검증셋·fixture·스키마의 작업 전후 SHA-256은 모두 같았다.
- **다음에 할 일** — E-11에서 동명 후보의 키를 보존하고 `k=3`부터 비교한다. 임베딩 방식 선택에는 변형·짧은 요청과 다른 대상 종류에 키가 있는 dev 근거가 더 필요하다. 권한·대상 없음 판단은 후보 검색 지표와 함께 평가한다.

### 2026-12-07 · Claude · E-08 검증
- 한 일: Codex의 E-08(`tools/hybrid_map_assistant.py`)을 독립 검증하고 `docs/plans.md` E-08을 완료로 표시했다. 이미 사용자가 커밋했다(`3d3fe05`).
- 바꾼 파일: `docs/plans.md`, `SESSION.md`. Codex 산출물은 수정하지 않았다.
- 검증: 세 파일(hybrid, 동결 기준선 두 개)의 sha256이 기록과 일치(작업 트리·커밋 저장본). 커밋 변경은 `SESSION.md`와 신규 파일 하나뿐. 코드에서 test·reports·`L111`~`L116` 참조와 새 의존성 없음. 기준선·repair·hybrid를 v1·validation-v2에서 각각 두 번 실행해 id·reply 동일. v3 원본을 서버와 같은 호출로 직접 구해 채점: **v1 v3 20/22·19/22, repair 20/22·19/22, hybrid 18/22·16/22, 기준선 14/22·10/22. v2 v3 65/102·52/102(경계 9), repair 72/102·54/102, hybrid 91/102·83/102(후보 1/21), 기준선 102/102·98/102** 모두 Codex 로그와 일치. P95 모두 1.2초 이하.
- 한계: dev는 기준선(v2)·v3(v1)·hybrid(두 dev)가 모두 다듬은 데이터라 공정하지 않다. hybrid의 UNSUPPORTED 위임은 v1과 v2에서 반대 방향의 증거였다. test는 열지 않았다는 Codex의 기록은 코드 검색으로만 확인했다.
- 다음에 할 일: E-09(후보 목록 검색 단독 평가, Codex).
- 결정 필요: 없음.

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
