# DT AI Agent 설계 및 개발 계획 (현행 코드 기준)

- 대상: `dt-ai-assistant`
- 기준 문서: [dt-ai-agent-development-plan.md](dt-ai-agent-development-plan.md) (목표 아키텍처: Single Agent + Multiple Skills)
- 작성일: 2026-12-21
- 상태: **결정 D-1~D-7 승인됨. P0~P5 구현 완료, P6 공원 주변 영역 일부 구현.** [P0 개발 평가 기준선](e38-p0-baseline.md) · [MVP 보완·검증 계획과 단계 1 승인 항목](e38-mvp-plan.md)
- 모델 정책: Local-only. 생성 모델은 현재 사용 중인 **Qwen3.5-4B Q4_K_M(llama.cpp)을 그대로 사용**한다. Qwen3-0.6B는 필수가 아니다.

---

## 0. 착수 전 설계 요약

- 현재 코드는 Agent가 아니라 **정규식 라우터 + 결정론적 검증이 두꺼운 단발 응답기**다. 이 검증 자산(지도 계획 검증, 카드 근거 검증, 스키마 시멘틱)은 그대로 보존하고, 그 위에 **얇은 Agent Harness(Runner/Skill/Tool/Result)를 감싸는 방식**으로 확장한다.
- 기존 `/plan` 계약은 변경하지 않는다. 신규 엔드포인트(`/agent/run`, `/agent/ack`)를 추가한다.
- 4B 모델(컨텍스트 4096, 출력 160토큰)의 한계 때문에 **LLM 자유 계획(Planner)은 쓰지 않고 결정론적 Workflow**를 기본으로 한다. LLM은 슬롯 추출과 답변 문장화에만 쓴다.
- 1차 MVP: **"메디나 시설 유형별 집계(표·차트) → '그중 학교만 지도에 표시'"**. 기존 자산 API와 기존 지도 도구만으로 구현된다.
- 범위는 로컬 PoC다(AGENTS.md). 게이트웨이·Helm 통합은 후속이다.

---

## 1. 현황 분석 (확인된 사실 / 미확인 구분)

### 1.1 확인된 사실

| 영역 | 내용 | 근거 |
|---|---|---|
| 서버 | Python 표준 `http.server`, 엔드포인트 `/health` `/plan` `/suggestions` `/inspect`, 서버 코드 약 2,600줄 | `app/api/routes.py`, `app/main.py` |
| 동시성 | 추론 동시 1건(`BoundedSemaphore(1)`), 초과 시 503 `busy`, 요청 타임아웃 8초 | `routes.py` |
| 추론 | llama.cpp + Qwen3.5-4B Q4_K_M, 컨텍스트 4096, 출력 160토큰, temperature 0, JSON schema 강제 출력, `--offline` | `app/llm/llama_server.py` |
| 임베딩 | 로컬 multilingual-e5-small (CPU) | `app/llm/embeddings.py` |
| 요청 흐름 | `/plan` → `KnowledgeAnswer.handle` → 정규식 `route_normalized` → `plan` / `knowledge` / `schema` / `api_notice` | `app/agent/knowledge_answer.py` |
| 지도 계획 | `Planner.plan`: 입력 검증, 후보 레이어 축소(E5), 프롬프트 + 예시 9개, 출력 JSON schema, 단계별 규칙 검증(최대 4단계, 인자 3개) | `app/agent/map_planner.py` |
| 지식 | 감수 카드 20장, 답변은 카드 ID 인용·숫자·민감어·언어·내부 식별자 검증 | `knowledge/cards/`, `knowledge_answer.py` |
| 스키마/시멘틱 | DDL 또는 PostgreSQL 카탈로그 수집, 시멘틱 도메인 11개, 관리자 ERD·SQL 미리보기 | `app/infrastructure/`, `app/retrieval/`, `knowledge/semantics/` |
| 데이터 조회 | `park_statistics.py` 한 개. 기존 `GET /api/asset/statistics`를 사용자 JWT 쿠키로 호출, 도시 2곳(002001 메카, 003001 메디나) | `app/tools/park_statistics.py` |
| 권한 | `session_verifier`가 `user-context`로 세션을 확인하고 `allowed_cities`를 산출 | `routes.py`, `park_statistics.py` |
| 도구 레지스트리 | `registry/features.json` 33개. surface=map 17(wired), visibility 6·sunlight 5·terrain 3(discovered), asset 2(wired). **전부 지도 UI 도구** | `registry/features.json` |
| 프론트 실행기 | `runPlan`: 선검증, `sessionVersion` 변경 시 중단, 단계 타임아웃, AbortSignal 취소, 단계별 `ok/reason` | `AssistantChat/assistantPlan.ts` |
| 프론트 응답 파서 | `parsePlanReply`가 decision 6종을 엄격 검증(키 집합 정확 일치) | `assistantPlan.ts` |
| 자산 API | `POST /api/asset/list`(amanaCode → 학교/병원/공원/모스크 전체), `GET /api/asset/buffer`(type, amanaCode, unqId), `GET /api/asset/statistics`(amanaCode, assetType) | `dt-partner-back/ksa-platform-back-asset/.../AssetController.java` |
| 외부 AI | `app/` 내 외부 AI 호출 없음. 네트워크 호출은 인증 서버와 자산 통계 API뿐 | grep 확인 |
| 기준 테스트 | `unittest` 90개 통과(약 31초) | 2026-12-21 실행 |

### 1.2 확인하지 못한 것 (해당 단계 착수 전 확인)

- 자산 API 응답 스키마(`/list`, `/buffer`의 필드), 게이트웨이를 통한 호출·인증 경로
- `AssistantChat.tsx`의 상태·렌더링 구조(표·차트 렌더 가능 여부)
- `schema_knowledge.py`, `semantic_layer.py`, `assistant_inspector.py`의 세부 인터페이스
- 건물 등 지도 범위(extent) 기반 집계 API의 존재 여부 → **없다고 가정하지 않고, 없는 것으로 보고 MVP를 설계**
- 읽기 전용 DB 계정, SQL AST 검증 라이브러리 사용 가능 여부

---

## 2. 목표 아키텍처와 Gap

### 2.1 구성

```mermaid
flowchart TD
  F[지도 앱 AssistantChat] -->|/plan 기존| P[기존 KnowledgeAnswer.handle]
  F -->|/agent/run 신규 + mapContext| R[AgentRunner]
  F -->|/agent/ack 신규| R
  R --> IR[Intent Router]
  IR --> SK[Skill Registry]
  SK --> TX[Tool Executor / Policy / Validator]
  TX --> L[기존 래핑: Planner / KnowledgeAnswer / SchemaKnowledge]
  TX --> A[자산 Tool 어댑터: 기존 Asset API]
  TX --> RS[ResultStore 메모리 TTL]
  R --> MG[Model Gateway = 기존 LlamaServer]
  R --> TR[Trace 문장 없는 지표]
```

핵심 원칙은 **기존 코드를 호출하는 쪽으로 새 계층을 얹는 것**이다. `Planner`와 `KnowledgeAnswer`의 내부는 수정하지 않는다.

### 2.2 Gap 표

| 목표 구성요소 | 현재 | Gap | 방침 |
|---|---|---|---|
| Agent Runner | 없음 | 중 | 신규. 기존 `handle`을 래핑 |
| Intent Router | 정규식 + 시멘틱 매칭 | 소 | 기존 `route_normalized`를 형식화·재사용 |
| Skill Registry | 없음 | **대** | 신규. 기존 4경로를 Skill로 선언 |
| Tool Registry | 지도 UI 도구만 | 중 | 백엔드 데이터 Tool 계약 추가, 기존 `features.json`은 유지 |
| Model Gateway | `LlamaServer` 단일, 모델 A/B 고정 | 소 | 인터페이스만 추출, 구현 불변 |
| Semantic / Schema RAG / Document RAG | 3종 모두 존재 | 소 | 재사용, 자산 집계 기준만 보완 |
| Text-to-SQL | 미리보기 SQL만 | **대** | 승인된 템플릿 우선, 임의 SQL은 결정 후 |
| Map Context | 레이어·배경·서비스·도시·분석 메뉴 | 중 | extent, 선택 객체, 표시 레이어, revision 추가 |
| Map Action + ACK | `runStep` 결과가 클라이언트 내부에만 존재 | 중 | `/agent/ack`로 서버 전달 |
| Session / Result | 없음 (무상태) | **대** | 메모리 TTL `ResultStore` (결정 필요) |
| Run State / 취소 | 없음 | 중 | `RunState` 신규 |
| Trace / Eval | 문장 없는 trace, JSONL 평가 체계 | 소 | 확장 |
| 공간·가시권·지형 | 지도 메뉴 열기·값 설정 수준(discovered) | 대 | 후속. UI가 사용자 입력을 요구 |

---

## 3. 프로젝트 규칙과의 충돌 및 결정 사항

| # | 충돌 | 제안 | 상태 |
|---|---|---|---|
| D-1 | AGENTS.md D6 "서버에 문장·해석 결과 저장 금지" ↔ Session/Result | 메모리 내 TTL(예: 30분) `ResultStore`, 사용자 바인딩, 디스크·로그 기록 없음, 재시작 시 소멸. **문장은 저장하지 않고 구조화 결과만** 보관. 저장소는 인터페이스(`ResultStore` 프로토콜)로 분리해 후속 P8에서 Redis/Valkey로 교체 가능하게 한다 | **승인됨** (Redis/Valkey는 후속 과제 P8) |
| D-2 | "운영 배포·게이트웨이·Helm 범위 밖" ↔ 설계 문서 §9 | 로컬 PoC 범위 유지. §9 통합은 후속 | **승인됨** |
| D-3 | "의존성 추가·API 계약 변경은 결정 대기" | `/plan`은 불변, 신규 엔드포인트만 추가. 의존성 추가는 P5에서 별도 결정 | **승인됨** (의존성은 해당 시점에 재질의) |
| D-4 | "단위 테스트 파일 먼저 만들지 않음" | 각 단계 승인 후 해당 단계 테스트 작성 | **승인됨** |
| D-5 | 설계 문서의 `dt-back-asset` ↔ 실제 `dt-partner-back/ksa-platform-back-asset`(usecase), 경로 `/dtcloud-partner/asset/api/asset/*` | 실제 경로 기준으로 구현 | **승인됨** |
| D-6 | MVP "현재 지도 범위 건물 유형별 집계" ↔ 확인된 API는 도시 단위 시설 4종 | MVP를 **시설 유형별 집계 → 학교만 지도 표시**로 변경 | **승인됨** |
| D-7 | 모델 | Qwen3.5-4B 유지, 교체 없음 | **승인됨** |

---

## 4. 모듈 설계

기존 폴더 구조(`app/agent`, `app/tools`, `app/llm` 등)를 따른다. 설계 문서의 `src/` 구조를 새로 만들지 않는다.

### 4.1 신규 / 변경 파일

| 파일 | 구분 | 역할 |
|---|---|---|
| `app/agent/runner.py` | 신규 | `AgentRunner.run/cancel`, 단계·호출 한도, `RunState` 전이, 시간 제한 |
| `app/agent/router.py` | 신규 | `route_normalized`를 감싸 Skill 이름으로 매핑. 모호하면 `ask_user` |
| `app/agent/skills.py` | 신규 | `SkillRegistry.list/resolve`, `SKILL.md` frontmatter + `manifest.json` 로딩·검증 |
| `app/agent/results.py` | 신규 | `ResultStore` 프로토콜 + 메모리 TTL 구현(`memberId` 바인딩, 크기 제한). 저장소 교체를 고려해 호출부는 프로토콜만 사용 |
| `app/agent/workflows/` | 신규 | Skill별 결정론적 Workflow (`asset_aggregate.py`, `asset_followup.py`) |
| `app/tools/asset.py` | 신규 | `aggregate_assets`, `search_assets` — 기존 `park_statistics.py`의 호출·검증 패턴을 일반화 |
| `app/tools/contracts.py` | 신규 | Tool 계약(name, inputSchema, outputSchema, risk, 권한, 한도) |
| `app/llm/gateway.py` | 신규 | `ModelGateway` 프로토콜. `LlamaServer`를 그대로 구현체로 사용 |
| `app/api/routes.py` | 변경(추가만) | `POST /agent/run`, `POST /agent/ack` 추가. 기존 경로·검증 불변 |
| `app/main.py` | 변경(추가만) | Runner 조립 |
| `agent-skills/<skill>/` | 신규 | `SKILL.md`, `manifest.json`, `references/` |
| `evaluation/agent/` | 신규 | Agent 평가셋·보고서 |
| 프론트 `AssistantChat/*` | 변경(P3~P4) | `mapContext` 전송, 표·차트 렌더, 지도 Action 실행·ACK 전송 |

**변경하지 않는 것**: `map_planner.py`, `knowledge_answer.py`, `park_statistics.py`의 로직, `registry/features.json`, `/plan` 응답 형식, `parsePlanReply`의 기존 decision 6종.

### 4.2 Skill 정의 (1차)

| Skill | 래핑 대상 | 허용 Tool |
|---|---|---|
| `map-control` | `Planner.plan` | `registry/features.json`의 map·service·layer·basemap·asset 도구 |
| `platform-guide` | `KnowledgeAnswer.answer` (카드 RAG) | `search_document` |
| `data-info` | `KnowledgeAnswer.schema_answer` (스키마·시멘틱) | `search_semantic_definition` |
| `asset-analysis` | **신규** 자산 집계·검색 | `aggregate_assets`, `search_assets` |

`manifest.json` 예시:

```json
{
  "name": "asset-analysis",
  "version": "0.1.0",
  "allowedTools": ["aggregate_assets", "search_assets"],
  "limits": { "maxSteps": 3, "maxToolCalls": 4, "timeoutSeconds": 8 },
  "requires": { "menu": "asset-analysis", "cityScope": true },
  "input": "schemas/input.schema.json",
  "output": "schemas/output.schema.json"
}
```

Skill은 Tool 권한을 스스로 늘릴 수 없다. `allowedTools`는 Registry가 등록된 Tool과 교집합만 허용한다.

### 4.3 Tool 계약 (1차)

| Tool | 실행 위치 | 위험 | 입력 | 출력 |
|---|---|---|---|---|
| `aggregate_assets` | 서버 → 기존 `/api/asset/statistics` | 읽기 | `amanaCode`, `assetType?` | `resultId`, 유형별 건수 표, 조회 시각, 출처 |
| `search_assets` | 서버 → 기존 `/api/asset/list` | 읽기 | `amanaCode`, `assetType?` | `resultId`, 건수, 요약(큰 geometry는 `resultId`로만 참조) |
| `highlight_assets` / 기존 `asset.setFacilityType` | 프론트 Map SDK | 일시 화면 변경 | `resultId` 또는 `assetType` | ACK(`ok`/`reason`) |

공통 규칙: 호출은 항상 사용자 JWT를 위임하고(`park_statistics.py`와 동일 방식), `allowed_cities`를 벗어나면 `forbidden`으로 처리한다. 집계 값은 API 응답에서만 만들고 모델이 숫자를 만들지 않는다.

### 4.4 신규 API 계약

`POST /agent/run`

```json
{
  "text": "메디나 시설 유형별로 집계해 줘",
  "conversationId": "c-1",
  "surface": "map",
  "state": { },
  "catalog": { },
  "mapContext": {
    "revision": 12,
    "extent": {"west": 0, "south": 0, "east": 0, "north": 0, "crs": "EPSG:4326"},
    "selectedAssetIds": [],
    "visibleLayerIds": [],
    "previousResultId": null
  }
}
```

- `state`와 `catalog`는 기존 `/plan`과 **같은 검증**(`parse_body`)을 재사용한다. `mapContext`는 신규 필드로 별도 검증한다.
- 인증된 사용자·도시 권한은 클라이언트 값을 믿지 않고 세션 검증 결과만 사용한다.

응답:

```json
{
  "runId": "r-1",
  "status": "SUCCEEDED",
  "skill": "asset-analysis",
  "answer": "…",
  "sources": [],
  "table": {"columns": [], "rows": []},
  "chart": {"kind": "bar", "x": "assetType", "y": "count"},
  "resultId": "res-1",
  "actions": [],
  "warnings": []
}
```

- `status`: `QUEUED | RUNNING | SUCCEEDED | PARTIAL | FAILED | CANCELED`. 1차는 동기 응답이므로 대부분 `SUCCEEDED/PARTIAL/FAILED`이다.
- 실패 시 오류 유형, 실패 단계, 복구 가능 여부, 실제 실행 여부를 포함한다.
- `actions`는 **허용된 도구 ID의 구조화 JSON만** 가진다(임의 코드 없음). 형식은 기존 `PlanStep`(`tool` + 문자열 `args`)과 호환시켜 프론트 `runPlan`을 재사용한다.

`POST /agent/ack`: `{runId, actionId, status: "ok"|"failed"|"cancelled", reason?}`. 서버는 ACK 이전에는 "지도에 표시했다"는 표현을 응답에 쓰지 않는다.

### 4.5 4B 모델 사용 방침

| 업무 | 방식 |
|---|---|
| Skill 선택 | 기존 정규식·시멘틱 매칭(결정론). 모호하면 `ask_user`. 1차는 LLM 분류 없음 |
| 슬롯 추출(도시·시설 유형) | 기존 별칭 사전·정규식 우선. 미해결일 때만 JSON schema 강제 출력으로 LLM 1회 |
| 집계·검색 | 코드가 수행 |
| 답변 문장화 | 기존 `generate` 경로(카드 인용·숫자 검증)와 동일한 검증 적용. 표의 숫자는 응답의 `table`에서 오고 문장은 보조 |
| 후속 질문 | `previousResultId` + 규칙(예: "그중 ○○만") → 코드로 필터 |

복합 요청은 모델이 계획을 만들지 않고 **정해진 2~3단계 Workflow 템플릿**을 실행한다.

---

## 5. 데이터 접근·권한·실행 안전 계획

- **권한**: 세션 검증(`session_verifier`)과 `allowed_cities`를 모든 Tool 진입점에서 강제한다. Tool은 사용자 JWT를 위임해 호출하며 임의 헤더에 의존하지 않는다.
- **ResultStore**: `resultId`는 추측 불가능한 난수, `memberId`와 바인딩, TTL·개수·크기 상한, 조회 시 현재 권한 재검증. 타 사용자 접근은 `not_found`와 동일하게 응답한다.
- **Tool Executor**: 입력은 JSON schema로 검증하고, 타임아웃·결과 크기·재시도(1회) 한도를 적용한다. 모델 실패를 Tool 성공으로 취급하지 않고 `PARTIAL`과 구분한다.
- **임의 실행 금지**: 모델이 SQL·JavaScript·Shell을 만들어 실행하는 경로는 만들지 않는다.
- **Text-to-SQL**: P5에서 승인된 파라미터 템플릿만 우선. 임의 SQL은 읽기 전용 DB 계정과 SQL AST 검증(의존성 추가 → 별도 결정) 이후에만 검토한다.
- **로그/Trace**: `runId`, skill/version, tool, 소요 시간, 오류 유형, 토큰 수만 기록한다. 사용자 문장·좌표·모델 추론 원문은 기록하지 않는다(D6 유지).
- **문서·카드 내 지시문**은 신뢰하지 않는 데이터로 취급한다(기존 `<knowledge>` 처리 유지).
- **Local-only**: 외부 AI Provider·API Key·Cloud Fallback을 구현하지 않는다. 모델 장애 시 실패 안내만 반환한다(기존 `PlanError("unavailable")` 경로와 동일).

---

## 6. 단계별 개발 계획

각 단계는 승인 후 착수하며, 단계 종료 시 변경 파일·실제 검증 결과·미검증 항목·한국어 커밋 메시지 제안을 보고한다. 커밋·푸시는 하지 않는다.

### P0. 결정과 기준선
- **상태: 완료.** 결과와 계획 보정은 [e38-p0-baseline.md](e38-p0-baseline.md) 5장. 이후 단계의 `/list` 투영, 표 렌더링 추가, 후속 질문의 기존 단계 재사용, 기준선 값(테스트 기준)은 그 문서를 따른다.
- 내용: D-1, D-2, D-6 확정. 자산 API 응답 스키마·게이트웨이 경로 확인(읽기만). 현 평가셋의 정확도·지연 기준선 기록.
- 변경: 문서만.
- 인수 기준: 결정 기록, 기준선 수치, 확인된 API 스키마 정리.

### P1. Agent Core 최소 구현
- **상태: 완료(2026-12-22).** `runner.py`(`AgentRunner.run/cancel`, `RunContext.step`, 한도 6단계·도구 4회·30초), `gateway.py`, `routes.py`/`main.py` 추가만. `/agent/run` 본문은 `/plan` 본문 + 선택 `conversationId`(≤64자)이며 `mapContext`는 P4 전까지 `invalid_input`. 응답은 `{runId, status, skill:"legacy-plan", result(=/plan 응답), actions:[], warnings:[], trace}`, 실패는 HTTP 상태 + `{error, failedStep, recoverable, executed, status:FAILED, trace}`. `/agent/ack`·취소 HTTP 엔드포인트는 P4 범위(취소는 `AgentRunner.cancel`만 존재). 총 시간 제한은 단계 사이에서만 검사하므로 단일 단계(현 pass-through)는 기존 모델 요청 타임아웃(8초)에 의존한다.
- 내용: `AgentRunner`, `RunState`, 한도, 문장 없는 trace, `ModelGateway` 프로토콜. `/agent/run`은 우선 기존 `handle`을 그대로 호출하는 pass-through.
- 변경: `app/agent/runner.py`, `app/llm/gateway.py`, `routes.py`·`main.py`(추가만).
- 인수 기준: `/plan` 동작·응답 불변, 기존 90개 통과, 정상·실패·타임아웃·취소 시나리오 확인.

### P2. Skill / Tool Registry
- **상태: 완료(2026-12-22).** Skill 3종(map-control=`plan`, platform-guide=`knowledge`·`api_notice`, data-info=`schema`)을 선언했다. `asset-analysis`는 구현이 없어 P3에서 선언한다. manifest는 `name·version·routes·allowedTools·allowedKinds·limits`만 허용하고(`input/output` 스키마 파일은 asset Skill부터), 등록되지 않은 Tool·중복 route·범위 초과 한도는 시작 시 거부한다. 라우팅 자체는 `KnowledgeAnswer.handle` 안에 그대로 두고 `observe`로 실제 route를 받아 Skill에 매핑한다(사전 선택형 Router와 `ask_user` 모호성 처리는 asset Skill이 생기는 P3에서). Skill `limits`는 검증만 하고 아직 Runner에 적용하지 않는다(단일 단계 pass-through; manifest의 8초는 선언일 뿐). 서버 도구(`search_document`·`search_semantic_definition`·`park_statistics`)는 기존 `plan` 단계 안에서 Skill 결정 전에 실행되므로 P2의 차단은 응답 `steps` 검사뿐이다. `ctx.call_tool` 차단은 P3의 새 Tool부터 적용된다. 지식·스키마 답변의 `open` 필드(서비스 열기 제안)는 `steps`가 아니라서 검사 대상이 아니다(기존 응답 유지를 위해 의도적으로 제외). `allowedKinds: ["ui"]`는 향후 `features.json`에 추가되는 도구도 자동 허용하므로 manifest 변경은 검토 대상이다.
- 내용: `agent-skills/`와 `SkillRegistry`, `router.py`, Tool 계약 로딩·검증. 기존 4경로를 Skill로 선언.
- 인수 기준: 기존 평가셋(지식·지도 플래너)의 라우팅 결과가 P1과 동일, 미허용 Tool 호출 차단, 미지원 요청은 사실대로 안내.

### P3. 자산 데이터 Skill (MVP 전반부)
- **상태: 완료(2026-12-22).** 구현은 `aggregate_assets`(+표·차트 응답, `resultId`)까지이며 `search_assets`는 `/api/asset/list` 필드 투영(허용 목록)을 실제 응답으로 확인한 뒤 추가한다. 요청 인식은 결정론적 정규식(시설·자산 명사 + 유형별 + 집계어, 기존 라우터가 plan으로 보내는 문장만)이라 "…건수 알려줘"·"How many … ?"처럼 질문형 문장은 기존 knowledge 경로로 간다. 도시가 없거나 둘 이상이면 도시를 되묻는다. 권한 밖 도시는 HTTP 403 `forbidden`(프론트가 안내 문구 표시). `inference_slot`을 asset 경로도 공유한다. 프론트는 `/agent/run`을 먼저 호출하고 404면 `/plan`으로 대체하므로 게이트웨이에 `agent/run` 경로가 없어도 기존 동작은 유지된다(게이트웨이 경로 추가는 범위 밖, 미확인).
- 내용: `aggregate_assets`/`search_assets`, `ResultStore`, 구조화 응답(table/chart), 시멘틱 집계 기준 문구. 프론트는 표·차트 렌더.
- 인수 기준: 집계 값이 기존 `/statistics` 응답과 일치, 권한 밖 도시 `forbidden`, 타 사용자 `resultId` 차단, API 장애 시 `FAILED`와 복구 안내.

### P4. Map Context · 후속 질문 · 지도 Action (MVP 후반부)
- **상태: 완료(2026-12-22).** `mapContext`는 `{revision, previousResultId}`만 허용한다(extent·선택 객체는 미지원). `revision`은 어시스턴트가 적용한 지도 변경 횟수(후속 필터 실행은 세지 않음)이며 사용자가 직접 바꾼 지도 변경은 반영하지 못한다. 후속 질문은 "그중/among them" 지칭 + 시설 유형 하나 + 표시 동사가 있어야 인식한다(공백 없는 "학교만표시" 등은 기존 planner로 감). 이전 결과가 없거나 만료면 먼저 집계하라고 안내한다. ACK는 ok/failed/cancelled만 기록하며 아직 다른 응답에 쓰지 않는다(서버는 완료를 주장하지 않는다). 후속 단계는 Skill 허용 도구 검사만 거치고 planner의 상세 검증 파이프라인은 거치지 않는다(단계는 코드가 만든다). manifest `limits`는 여전히 선언일 뿐이다. 게이트웨이 yaml에는 map-assistant 경로가 없다(어시스턴트는 로컬 vite 프록시로만 연결) — 운영 경로는 §9 게이트웨이 통합에서 다룬다.
- 내용: 프론트가 `mapContext` 전송. 후속 질문("그중 학교만 표시")을 `previousResultId`로 처리하고 기존 `asset.setFacilityType` 계열 단계를 `actions`로 반환. 실행 후 `/agent/ack` 전송.
- 인수 기준: ACK 이전에는 완료 보고 없음, `revision` 불일치 시 재조회, 세션 변경 시 중단(기존 `sessionVersion` 유지), 프론트 `pnpm lint` 통과.

### P5. 제한 조회 확장
- **상태: 템플릿 조회 완료(2026-12-22). 자유 형식 Text-to-SQL은 사용자가 A(템플릿 유지)로 결정했다(2026-12-22) — 아래 결정안은 재검토용으로 남긴다.** 완료분: 승인된 파라미터 템플릿 `by_municipality`(도시·시설 유형 하나·상위 N≤20)를 `query_assets`로 제공한다. 기존 `/api/asset/statistics` 응답만 쓰므로 DB 직접 접근과 새 의존성이 없고, 템플릿 밖 파라미터·미지원 템플릿·범위 밖 N은 `invalid_input`으로 거부한다. 지자체 이름은 API의 `municipality2`(없으면 `municipality1`)를 그대로 표시하며 **두 컬럼의 의미(영문/아랍어명 여부)는 확인하지 못했다**(브라우저 확인 항목).

#### Text-to-SQL 결정안 (자유 형식 SQL을 실행할지, 어떻게 막을지)

| 선택지 | 내용 | 장점 | 단점·위험 |
|---|---|---|---|
| A. 템플릿만 유지 | 새 질의는 코드로 템플릿을 추가. 의존성·DB 계정 없음 | 가장 안전, 4B 모델 정확도에 의존하지 않음, 지금 구조 그대로 | 질문 범위가 템플릿에 묶임. 템플릿마다 개발 필요 |
| B. DB 권한 중심 | 읽기 전용 전용 계정 + 승인된 뷰에만 SELECT, `default_transaction_read_only`, `statement_timeout`, 서버 측 LIMIT. 이미 선택 설치인 `psycopg`만 사용(새 의존성 없음). 코드 쪽 검증은 단일 SELECT 정도의 최소 검사 | 마지막 방어선을 DB가 강제(테이블 허용 목록 = 권한). 의존성 0 | DBA 작업 필요(계정·뷰). 코드 쪽 검증이 약하면 오류·거부 사유 안내가 거칠다. 정규식 검증은 우회 가능하므로 DB 권한이 필수 |
| C. B + `sqlglot` AST 검증 | 순수 Python(MIT) 파서로 PostgreSQL 방언을 파싱해 단일 SELECT·테이블/컬럼/함수 허용 목록·CTE/서브쿼리 제한을 검사하고 LIMIT을 주입 | 허용 목록을 코드로 설정·테스트 가능, 거부 사유를 명확히 안내, 설치 쉬움(휠) | 의존성 1개 추가(버전 고정 필요). 파서와 PostgreSQL의 해석 차이가 우회 경로가 될 수 있어 **B의 DB 권한을 대체하지 못한다** |
| D. B + `pglast`(PostgreSQL 실제 파서 바인딩) | libpg_query 기반으로 PostgreSQL과 동일하게 파싱 | 파서 불일치 위험이 가장 낮음 | 네이티브 빌드/휠 의존, 라이선스를 확인하지 못했다(GPL 계열로 알고 있으나 미확인 — 채택 전 확인 필요) |

공통 전제:
- 모델은 4B이고 컨텍스트 4096·출력 160토큰이다. SQL 생성 정확도를 재는 평가셋이 아직 없다. 어느 선택지든 **먼저 실행하지 않는 미리보기(기존 `schema` 경로의 preview SQL) 단계에서 검증·평가**하고, 실행은 평가 결과를 본 뒤 켠다.
- 어느 선택지든 쓰기·다중 문장·미허용 테이블 거부, 행 수·시간 제한이 인수 기준이다. 결과 표는 기존 `table` 응답과 `ResultStore`를 재사용한다.
- 실행 결과는 D6 때문에 서버 디스크에 저장하지 않는다(메모리 TTL).

권장: **A를 기본으로 유지하고, 자유 SQL이 꼭 필요하면 C(B 포함)** — 즉 DBA가 읽기 전용 계정과 승인된 뷰를 발급하고, `sqlglot`을 버전 범위로 고정해 추가한 뒤, 실행 없이 미리보기 평가부터 한다. D는 라이선스 확인 후 재검토한다.

결정이 필요한 항목: ① 자유 형식 SQL 실행 여부(A 유지 vs C) ② `sqlglot` 의존성 추가 승인과 버전 범위 ③ 읽기 전용 DB 계정·허용 뷰 목록(DBA) ④ SQL 생성 평가셋 작성 범위.
- 내용: 승인된 파라미터 템플릿 조회 추가. 임의 Text-to-SQL은 **의존성·DB 계정 결정 후** 진행.
- 인수 기준: 쓰기·다중 문장·미허용 테이블 거부, 행 수·시간 제한.

### P6. 공간·분석 (후속)
- 내용: `/api/asset/buffer` 연동한 반경 분석. 가시권·지형·일조는 UI가 사용자 입력(영역 지정)을 요구하므로 "메뉴 열기·값 설정" 범위를 유지.
- 인수 기준: 단위·좌표계 명시, 미지원 기능은 사실대로 안내.
- **2026-12-22 조사 결과 — 전제 불일치(코드 미착수, 결정 대기)**: `partner-back-asset`의 `GET /api/asset/buffer`는 사용자 지정 반경 분석이 아니다. 입력은 `amanaCode`·`unqId`(특정 공원 1건)이고 `type`은 공원만 허용하며, 반경은 DB 쿼리에 고정(분류 1~3·기타 800m, 분류 4 300m, 볼록껍질 기준 geography 버퍼)이다. 출력은 GeoJSON 다각형 1개(`assetBuffer`)뿐이며 버퍼 안 시설 수 같은 분석 값은 없다. 따라서 "반경 N m 안의 학교 수" 같은 질의는 이 API로 만들 수 없다. 로컬 자산 DB 연결이 끊겨 있어 응답 형식은 실호출로 확인하지 못했다(소스 기준).
- **2026-12-22 실호출 확인(로컬 9090, 메디나 003001, 쿠키 없이 직접 호출)**: `POST /api/asset/list {"amanaCode"}` → 200, `data={school,hospital,park,mosque}`, 약 6.4MB(학교 1511·병원 28·공원 2459·모스크 5126). 공원 `unqId`는 도시 안에서 유일(2459건 모두 값 있음). 공원 행만 `geom`(GeoJSON 문자열, MultiPolygon)을 가지며 나머지는 `pointGeom`. `GET /api/asset/buffer?type=park&amanaCode&unqId` → 200, `data.assetBuffer`=GeoJSON MultiPolygon 문자열(약 1KB, 37~46점, 0.01초) — `geoJsonManager`가 그대로 받는 형식. 없는 `unqId`는 200이고 `data={}`(assetBuffer 없음) → "결과 없음"으로 처리 필요. `type=school`은 오류. 공원 이름은 아랍어가 대부분이고 영어는 대부분 빈 값(이름 없는 공원 9건) → 한국어·영어 이름 지정은 어렵다. 버퍼의 의미는 컬럼명(`wkNoplanBuffer`) 기준 도보 영향권 추정이며 미확인.

- **2026-12-22 P6 상태**: 단계 1(map-sdk `geoJsonManager`)·단계 2 B안(아랍어 이름 → 주변 영역 표시) 구현. 이름으로 찾을 수 있는 공원은 메디나 기준 176/2,459곳(7%)이라 활용 범위가 좁고, 지도에서 선택한 공원(A안)이 필요하다. 반경·가시권·지형·일조의 미지원 안내(C안)는 미착수.

### P7. 평가·Local-only 검증
- 내용: Agent 평가셋, 송신 차단 검증, 부하 측정.
- 인수 기준: 인터넷 차단 상태에서 핵심 기능 통과, 외부 접속 시도 0건, 동시 요청 한계 수치 기록.

### P8. 후속 과제 — 결과 저장소를 Redis/Valkey로 확장 (P7 이후, 별도 승인)
- 배경: 메모리 TTL은 재시작 시 소멸하고 다중 인스턴스 간 공유가 안 된다. 운영형 전환(설계 문서 §9)을 할 때 필요해진다.
- 내용: `ResultStore` 프로토콜의 Redis/Valkey 구현체 추가. 키는 `memberId`+`resultId`로 네임스페이스를 분리하고 TTL을 Redis 측에서 강제한다. 값은 구조화 결과만 저장하고 사용자 문장·모델 추론 원문은 저장하지 않는다. 환경별(AST/DEV/STAGE/PROD) 인스턴스·키 접두사 분리, 접속 정보는 기존 Secret 체계의 환경변수 이름으로만 참조한다.
- 착수 전 결정 사항: (1) 클라이언트 의존성 추가, (2) 기존 플랫폼 Redis/Valkey 재사용 vs Agent 전용 인스턴스, (3) 영속 저장이 되므로 D6(문장·해석 결과 비저장)과의 관계 재확인(보존기간·암호화·삭제 정책), (4) 인증 토큰이 저장되지 않음을 확인.
- 인수 기준: 메모리 구현과 동일한 계약 테스트 통과, TTL 만료·타 사용자 접근 차단, 재시작 후 결과 유지, 저장소 장애 시 `FAILED`로 안전하게 처리(외부 서비스로 전환하지 않음).
- 이 단계는 로컬 PoC 범위(D-2)를 벗어나므로 범위 변경 승인이 함께 필요하다.

---

## 7. 테스트 및 평가 전략

| 영역 | 방법 |
|---|---|
| 기존 기능 회귀 | 매 단계 `unittest`(현 90개), 프론트 node 테스트(현 12개), P4 이후 `pnpm lint`·`pnpm build`. `BasemapProvider.ts`에 기존 타입 오류가 있어 전체 build가 실패한 적이 있으므로 기존 오류와 신규 오류를 분리해 보고 |
| Routing | 질문 → 기대 Skill JSONL. 모호 요청 확인, 잘못된 자동 선택 방지 |
| Tool | schema 검증, 권한 불일치, 타임아웃, API 장애, 중복 ACK |
| 데이터 정확도 | 고정 fixture(모의 `/statistics` 응답)로 집계 값 일치 |
| 격리 | 타 사용자·타 도시 `resultId` 접근 차단 |
| 지도 | ACK 이전 완료 미보고, `revision` 불일치 재조회 (Chromium 수동 확인 포함) |
| Local-only | 외부 호스트 접속 시도 차단 확인, API Key 없이 구동 |
| 모델 변경 시 | `llm-eval` 절차(전후 정확도·지연 비교) |
| 평가 데이터 | 기존 JSONL 방식으로 `evaluation/agent/` 구성. 최종 평가셋(`data/archive/v1/test.jsonl`)은 사용하지 않음. 아랍어는 기존대로 참고용 |

합격 목표치는 P0 기준선과 fixture 결과를 바탕으로 확정한다.

---

## 8. 리스크

| 리스크 | 영향 | 대응 |
|---|---|---|
| 4B의 아랍어 슬롯 추출 약함 | 아랍어 정확도 | 별칭 사전 우선, 아랍어 평가는 참고용 유지 |
| 동시 추론 1건 | 다단계 시 503 증가 | P7에서 측정, 큐잉은 별도 결정으로 상정 |
| 프론트·서버 동시 변경 | 계약 불일치 | `/plan` 불변, 신규 엔드포인트만 확장, 계약 테스트 |
| 자산 API가 시설 4종·도시 2곳에 한정 | 시나리오 범위 | MVP를 해당 범위로 한정, 확장은 별도 요청 |
| D6와 결과 저장 | 규칙 위반 가능성 | 메모리 TTL·문장 비저장(승인됨). Redis/Valkey 영속화는 P8에서 D6 재확인 후 별도 승인 |
| 프론트 `AssistantChat.tsx` 구조 미확인 | P3~P4 공수 오차 | P0에서 확인 후 공수 재산정 |

---

## 9. 결정 기록 및 남은 승인 사항

| 결정 | 내용 | 일자 |
|---|---|---|
| D-1 | 메모리 TTL `ResultStore` 승인. Redis/Valkey 저장은 후속 과제 P8로 등록 | 2026-12-21 |
| D-2 ~ D-7 | 제안대로 승인 (로컬 PoC 유지, `/plan` 불변, 단계별 테스트, 실제 자산 API 경로 기준, MVP = 시설 유형별 집계 → 학교만 지도 표시, Qwen3.5-4B 유지) | 2026-12-21 |

남은 사항:
1. P5 Text-to-SQL 의존성 결정은 P4 완료 후 질의한다.
2. `docs/plans.md`에 E-38로 등록하고 `SESSION.md`에 기록했다(P0 완료).
3. P1 착수 승인.
