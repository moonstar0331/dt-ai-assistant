# DT AI Assistant → Digital Twin AI Agent 발전 계획

- 대상 프로젝트: `dt-ai-assistant`
- 목표 서비스: On-premises DT AI Agent (Digital Twin Domain-Specific AI Agent)
- 모델 정책: **Local-only. GPT, Claude 등 외부 상용 AI API 및 외부 호스팅 AI 추론 서비스를 사용하지 않는다.**
- 문서 목적: Codex 개발 지시 및 단계별 설계·구현·검증 기준
- 작성일: 2026-12-21
- 상태: 제안 설계 (저장소 현황 분석 후 확정)

---

## 1. 개발 목표

기존 `dt-ai-assistant`를 단순한 질의응답 챗봇에서 DT Cloud의 자산, 공간정보, 데이터베이스, 플랫폼 기능을 자연어로 이해하고 활용할 수 있는 AI Agent로 발전시킨다.

사용자가 자연어로 요청하면 Agent는 다음 작업을 수행할 수 있어야 한다.

1. 사용자 의도와 현재 지도 및 프로젝트 Context를 파악한다.
2. 업무에 적합한 Skill을 선택한다.
3. Semantic Layer와 RAG를 통해 업무 의미, 관련 데이터 구조, 플랫폼 문서를 확인한다.
4. 실행 계획을 수립하고 기존 플랫폼 API, DB 조회, 공간 분석, 지도 제어 Tool을 호출한다.
5. 호출 결과와 권한, 데이터 정합성을 검증한다.
6. 텍스트, 표, 차트, 지도 시각화 등 적절한 결과 형태로 반환한다.
7. 사용자 후속 질문에서 이전 분석 결과와 지도 상태를 안전하게 재사용한다.

**목표는 기존 DT Cloud 기능을 대체하는 것이 아니라, 내부 인프라에 설치된 로컬 LLM 기반 Agent를 통해 기존 기능을 자연어로 활용할 수 있도록 확장하는 것이다.**

로컬 LLM은 사용자 PC가 아니라 DT Cloud의 관리되는 내부 서버 또는 프라이빗 Kubernetes 환경에 설치할 수 있다. 모든 프롬프트, 모델 추론, 임베딩, RAG, Tool Calling 및 결과 검증은 승인된 내부 실행 환경에서 처리한다. 기존 OCI 프라이빗 인프라를 사용하는 경우에도 외부 AI API와 연결하지 않는 동일한 정책을 적용한다.

### 대표 사용자 시나리오

| 유형 | 사용자 요청 예시 | 결과 |
|---|---|---|
| 자산 조회 | 리야드 지역의 건물 유형별 개수를 알려줘 | 근거 있는 집계, 표 및 차트 |
| 자산 검색 | 현재 지도 범위의 상업용 건물을 찾아줘 | 자산 목록, 지도 하이라이트 |
| 지도 제어 | 마디나 지역으로 이동해서 건물 레이어를 보여줘 | 카메라 이동, 레이어 활성화 |
| 공간 분석 | 선택한 학교 주변 반경 500m의 건물을 분석해 줘 | Buffer 영역, 검색 자산, 집계 |
| 가시권 분석 | 선택한 관측점에서 가시권을 분석해 줘 | 지원되는 분석 기능의 결과 및 한계 |
| 지형 분석 | 현재 영역의 고도 및 경사도 특성을 알려줘 | 지형 분석 결과 및 지도 표시 |
| 후속 질문 | 그중 상업용 건물만 표시해 줘 | 직전 결과의 필터링 및 지도 표시 |
| 플랫폼 가이드 | WMS 레이어를 추가하는 방법을 알려줘 | 문서 기반 사용 안내 |
| 보고서 | 방금 분석한 내용을 보고서로 만들어 줘 | 근거와 분석 조건을 포함한 문서 |

위 요청들은 목표 시나리오이다. 실제 구현 여부, API 및 데이터 가용성을 확인하기 전에는 기능이 존재한다고 가정하지 않는다. 지원하지 않는 요청은 명확히 안내하고 가짜 분석 결과를 생성하지 않는다.

## 2. 설계 원칙과 범위

### 2.1 핵심 설계 원칙

- Single Agent + Multiple Skills를 기본으로 한다.
- Agent Harness, 모델, 지식, 도구, 업무 Skill의 책임을 분리한다.
- 기존 DT Cloud MSA, 인증·인가, 데이터 모델, Map SDK, 비즈니스 로직을 우선 재사용한다.
- 기존 Qwen3-0.6B 실험 및 로컬 LLM 활용 경험을 바탕으로 **Local-only** 모델 전략을 적용한다. 실제 사용 모델과 성능은 저장소, 모델 라이선스, 내부 CPU/GPU 자원 및 평가 결과로 결정한다.
- Model Gateway는 내부 설치 모델과 내부 추론 엔진을 추상화한다. GPT/Claude 등 외부 AI API Provider, 외부 AI 클라우드 SDK 연동, 외부 AI 모델 호출 및 Cloud Fallback은 개발 범위에 포함하지 않는다.
- 생성 모델뿐 아니라 임베딩, Reranker 및 필요한 OCR/분류 모델도 내부 실행을 원칙으로 한다. 내부 모델 연결 장애 시 오류 및 복구 방법을 안내하며 외부 AI로 전환하지 않는다.
- 모델 가중치와 추론 컨테이너는 라이선스 및 보안 검토를 거쳐 내부 저장소로 반입 및 버전 관리한다. 모델 다운로드/업데이트는 승인된 반입 절차로 분리한다.
- 지식 검색과 도구 실행을 구분한다. LLM이 임의 SQL·코드·명령어를 무제한 실행하지 않도록 한다.
- 기존 API가 제공하는 기능은 해당 API를 우선 활용한다. 모든 기능을 MCP 서버로 변환하지 않는다.
- 공간 연산, 통계 집계, 권한 검사는 검증된 코드 또는 API에서 수행한다.
- Agent가 접근하는 정보와 실행 권한은 실제 로그인 사용자의 범위를 초과할 수 없다.
- 변경 사항은 작은 단위로 적용하고 회귀 테스트를 수행한다.

### 2.2 1차 개발 범위

- 기존 챗봇 기능 유지 및 Agent Core 도입
- 내부 추론 엔드포인트 기반 모델 연결 및 외부 AI 연동 제거/비활성화·송신 차단 검증
- 업무 의도 분류, Skill 로딩 및 선택, Tool Registry
- 기존 Semantic Layer, DB Schema RAG, Text-to-SQL의 재사용 또는 필요한 보완
- Document RAG 및 추천 질문 연동
- 자산 조회, 데이터 분석, 지도 제어, 플랫폼 사용 안내 Skill
- 실제 지도 범위, 선택 객체, 활성 레이어 Context 연동
- 읽기 전용 Tool 실행, 검증, 실행 이력, 취소 및 오류 처리
- 대표 질문을 기반으로 한 Agent 평가

### 2.3 후속 개발 범위

- 복합 공간 분석, 가시권·지형 분석, 보고서 자동 생성
- 장시간 분석 Job 및 고급 데이터 시각화
- 내부망에서 접근 가능한 승인된 MCP 서버 연동 및 다른 내부 서비스 확장
- 업무별 모델 라우팅 및 성능 튜닝
- 검증된 업무에서만 제한적으로 데이터 변경 기능 도입
- 실제 필요성이 확인된 경우 Multi-Agent 및 공통 Agent Core 분리

## 3. 추천 최종 서비스 아키텍처

```mermaid
flowchart TD
    U[DT Cloud 사용자] --> F[DT Front Map / AI Assistant UI]
    F -->|인증된 요청 + Map Context| GW[Spring Cloud Gateway / 기존 인증 체계]
    GW --> A[dt-ai-assistant / DT AI Agent]
    subgraph CORE[Agent Harness]
      R[Intent Router / Planner]
      SK[Skill Registry / Loader]
      C[Context Builder / Session]
      M[Model Gateway]
      P[Policy Manager / Validator]
      T[Tool Registry / Executor]
      E[Run State / Trace / Evaluation]
      R --> SK
      SK --> C
      C --> M
      M --> P
      P --> T
      T --> E
      E --> R
    end
    A --> R
    C --> K[Knowledge Layer]
    K --> SL[Semantic Layer]
    K --> SR[DB Schema RAG]
    K --> DR[Document RAG]
    M --> L[내부 LLM 추론 서버 / Local-only]
    L --> MW[내부 모델 가중치 저장소]
    K --> EM[내부 Embedding / Reranker]
    T --> BT[Native Backend Tools / API Adapters]
    T --> DBT[Read-only SQL / Spatial Tool]
    T --> FT[Frontend Map Action Dispatcher]
    T -.필요 시.-> MCP[MCP Client / 승인된 내부 MCP Servers]
    BT --> MSA[DT Backend MSA]
    MSA --> PG[PostgreSQL / PostGIS]
    MSA --> GS[GeoServer / Object Storage]
    DBT --> PG
    FT -->|구조화된 사용자 세션별 Action| F
    F --> SDK[Cesium Map SDK / CameraManager / Layer 제어]
    E --> ST[세션 / 실행 이력 / 결과 참조 저장소]
```

### 3.1 레이어별 역할

| 레이어 | 구성 요소 | 책임 |
|---|---|---|
| Frontend | 기존 DT Front Map, AI Assistant UI | 자연어 입력, 지도 상태 전달, 진행 상태, 표·차트·지도 결과 표시 |
| Entry / API | Gateway, Agent API | 인증된 사용자·프로젝트 Context 전달, API 요청·응답, 이벤트 스트리밍 |
| Harness | Runner, Router, Planner, Policy, Validator | 실행 흐름, Skill·Tool 선택, 검증, 제한, 오류 복구 |
| Model | Model Gateway, 내부 LLM Providers | 내부 추론 엔드포인트만 호출, 구조화 응답, 스트리밍, 모델별 기능 및 한도 관리 |
| Knowledge | Semantic Layer, DB Schema RAG, Document RAG, 내부 Embedding/Reranker | 업무 정의, DB 구조, 관련 문서 및 근거 검색 (외부 AI 서비스 미사용) |
| Skills | Registry, Loader, SKILL.md | 업무별 절차, 입력·출력 규격, 성공 기준 |
| Tools | Native Tools, API Adapters, MCP Client | 실제 데이터·분석·지도 기능 호출 |
| Platform | 기존 DT Cloud MSA, GeoServer, DB, Map SDK | 기존 서비스 기능 및 데이터의 원천 |
| State & Eval | Session, Run, Result, Trace | 대화 및 분석 결과 참조, 실행 이력, 테스트 및 품질 평가 |

## 4. Single Agent + Multiple Skills

한 개의 DT Agent가 여러 업무 Skill을 선택하고, 필요에 따라 복수 Skill의 실행 순서를 계획한다. Skill은 독립적인 업무 매뉴얼이며 별도 Agent나 모델을 반드시 요구하지 않는다.

```text
DT AI Agent
├── asset-analysis
├── data-analysis
├── text-to-sql
├── map-control
├── layer-management
├── platform-guide
├── spatial-analysis
├── visibility-analysis
├── terrain-analysis
└── report-generation
```

| Skill | 역할 | 우선순위 |
|---|---|---|
| asset-analysis | 자산 검색, 속성 조회, 자산 유형·지역별 집계 | 1차 |
| data-analysis | 검증된 데이터 기반 통계, 표, 차트, 결과 해석 | 1차 |
| text-to-sql | API로 제공되지 않는 허용 범위 내 조회 질의 처리 | 1차, 제한적 |
| map-control | 카메라 이동, 현재 영역 및 선택 객체 조회, 결과 강조 | 1차 |
| layer-management | 레이어 검색 및 현재 사용자의 표시 상태 제어 | 1차 |
| platform-guide | 플랫폼 사용 매뉴얼, 기능 설명, 추천 질문 | 1차 |
| spatial-analysis | Buffer, 거리, 교차, 포함, 면적 등 공간 연산 | 후속, API 지원 시 앞당김 |
| visibility-analysis | 기존 가시권 분석 기능의 실행 및 해석 | 후속 |
| terrain-analysis | 기존 지형 분석 기능의 실행 및 해석 | 후속 |
| report-generation | 분석 결과와 조건·근거를 포함한 문서 생성 | 후속 |

### 4.1 Agent 실행용 Skill과 개발용 Skill의 구분

- `.agents/skills/`: Codex가 프로젝트를 개발할 때 사용하는 개발 업무 Skill
- `agent-skills/`: DT AI Agent가 실제 사용자 요청을 처리할 때 사용하는 제품 런타임 Skill

둘을 혼동하지 않는다. 제품 런타임에서 Skill의 검색, 선택, 읽기, 입력·출력 검증, 허용 Tool 관리 기능을 구현해야 한다.

### 4.2 Skill 구성 예시

```text
agent-skills/
  spatial-analysis/
    SKILL.md
    manifest.json
    references/
      spatial-analysis-guide.md
    schemas/
      input.schema.json
      output.schema.json
  asset-analysis/
    SKILL.md
    manifest.json
  map-control/
    SKILL.md
    manifest.json
```

- SKILL.md: name, description, 적용·제외 조건, 업무 절차, 제약사항, 완료 기준
- manifest.json: 버전, 입력·출력 스키마, 허용 Tool, 실행 한도, 권한 요구사항
- references: 상세 업무 정의, 분석 기준, 사용 예시
- schemas: 런타임 검증용 JSON Schema 또는 기존 기술 스택에서 지원하는 검증 형식

Agent Skills 표준의 SKILL.md 구조를 참고하되, manifest 등의 제품별 확장 메타데이터는 명시적으로 정의한다. Skill이 자체적으로 실행 권한을 부여하거나 정책을 우회할 수 없어야 한다.

### 4.3 spatial-analysis SKILL.md 예시

```markdown
---
name: spatial-analysis
description: 사용자가 거리, 반경, 교차, 포함 또는 공간 분포 분석을 요청할 때 사용한다. 일반 속성 조회나 매뉴얼 질의는 제외한다.
---

# 목적
기존 DT Cloud의 검증된 공간 분석 도구를 활용하여 요청된 공간 관계를 분석한다.

# 작업 절차
1. 사용자 권한, 프로젝트와 레이어 범위를 확인한다.
2. 기준 객체, 위치 또는 현재 지도 범위를 확인한다.
3. 분석 유형, 거리 단위, 좌표계와 공간 관계를 확인한다.
4. 허용된 공간 분석 Tool을 실행한다.
5. 결과의 개수, 대상, 공간 범위 및 계산 조건을 확인한다.
6. 표, 차트 또는 지도 표시를 위한 구조화된 결과를 반환한다.

# 제약사항
- 모호한 기준 위치나 좌표계는 추측하지 않고 사용자에게 확인한다.
- LLM이 임의 공간 연산 코드나 SQL을 직접 실행하지 않는다.
- 사용자가 접근할 수 없는 자산과 공간정보를 조회하지 않는다.
- 단위와 좌표계를 혼용하지 않는다.
- 분석 Tool이 지원되지 않으면 사실대로 안내한다.
- 지도 표시 성공은 Frontend 실행 결과를 확인한 이후에만 보고한다.

# 완료 조건
분석 입력 및 조건, 결과 데이터, 근거, 지도 표시 상태, 미검증 사항을 반환한다.
```

## 5. Agent Harness 설계

LLM은 요청을 이해하고 다음 작업을 결정한다. Harness는 LLM·Skill·Knowledge·Tool이 안전하고 예측 가능한 방식으로 동작하도록 실행 흐름을 관리한다.

### 5.1 핵심 모듈

| 모듈 | 역할 |
|---|---|
| Agent Runner | Agent Loop 또는 정형 Workflow 실행 |
| Intent Router | 요청 유형 식별, 모호성 확인 |
| Skill Registry / Loader | 업무 Skill 탐색, 버전 관리, 필요한 리소스 로딩 |
| Planner | 복합 요청의 실행 단계 및 의존성 결정 |
| Context Builder | Semantic Layer, RAG, 지도 상태, 대화 Context 조합 |
| Model Gateway | 모델 및 Tool Calling/구조화 응답 연결 |
| Tool Registry | 허용 도구의 메타데이터, 스키마, 위험 수준 및 권한 정의 |
| Tool Executor | 입력 검증, 정책 확인, 도구 호출, 타임아웃·결과 처리 |
| Policy Manager | 사용자·프로젝트·환경별 권한, 데이터 전송, 승인 확인 |
| Validator | SQL, 공간 분석 조건, 결과 스키마, 근거 및 표시 상태 검증 |
| Session Manager | 대화 및 이전 분석 결과 참조 |
| Run Repository | 작업 단계, 진행상태, Checkpoint, 오류와 취소 관리 |
| Trace / Evaluation | 실행 추적, Tool 호출 성공률, 응답 품질과 회귀 평가 |

### 5.2 실행 흐름

```mermaid
flowchart TD
 A[사용자 요청 + 인증 Context + Map Context] --> B[입력·접근 범위 검증]
 B --> C[Intent Router / Skill 선택]
 C --> D[Context Builder / Knowledge 검색]
 D --> E[정형 Workflow 또는 LLM Planner]
 E --> F{Tool 실행 필요?}
 F -->|예| G[입력 스키마, 권한, 실행 정책 검사]
 G --> H[Tool 호출 및 결과 수집]
 H --> I[결과 및 오류 검증]
 I -->|다음 단계 필요| E
 F -->|아니오| J[최종 결과 검증]
 I -->|완료| J
 J -->|검증 성공| K[텍스트 / 표 / 차트 / 지도 Action]
 J -->|수정 가능| E
 G -->|승인 필요| L[사용자 승인 대기]
 L -->|승인 및 재검증| G
 I -->|한도 또는 실패| N[상태 저장 / 실패 사유 반환]
 J -->|검증 불가| N
```

- 초기 구현은 복잡한 자유 실행 Agent보다 입력에 따라 정해진 Workflow를 우선한다.
- 복합 업무에서만 Planner가 여러 Skill과 Tool의 실행 순서를 결정하도록 한다.
- 최대 단계, 최대 Tool 호출 수, 요청 타임아웃, 결과 크기 및 재시도 한도를 설정한다.
- 예시 초기값 maxSteps=8, maxToolCalls=12, 재시도 1~2회는 검증용 후보이며 운영 수치는 부하 평가 후 확정한다.
- 모델 실패를 도구 실행 성공으로 간주하지 않는다. 부분 성공과 미확인 결과를 구분한다.
- 사용자가 취소하면 추가 실행을 중단하고 가능한 범위 내에서 진행 중인 작업도 취소한다.
- 변경성 작업은 별도 승인 및 멱등성 정책을 적용한다. 1차는 읽기 전용 및 일시적인 지도 상태 변경만 허용한다.

### 5.3 논리 인터페이스 예시

```text
AgentRunner.run(AgentRequest)
AgentRunner.cancel(runId)
IntentRouter.route(request, context, availableSkills)
SkillRegistry.list()
SkillRegistry.resolve(name, version)
SkillLoader.load(skill)
ContextBuilder.build(request, skill, authorizedScope)
ModelGateway.generate(messages, options, availableTools)
Planner.plan(request, context, skill)
ToolRegistry.resolve(toolName)
PolicyManager.authorize(userContext, tool, arguments)
ToolExecutor.execute(validatedCall, runContext)
Validator.validate(toolResult, constraints)
RunRepository.saveCheckpoint(runId, state)
ResultRepository.getAuthorizedResult(resultId, userContext)
```

위 인터페이스와 디렉터리는 개념 예시이다. 실제 언어, 프레임워크, 모듈명은 기존 코드 스타일을 따른다.

## 6. Knowledge Layer

### 6.1 Semantic Layer

업무 용어와 DB 내부 구조 사이를 연결한다. 모델이 DB에 존재하는 이름을 추측하지 않도록 사람이 검토 가능한 업무 정의를 제공한다.

- 자산 종류, 행정구역, 카테고리 및 레이어의 의미
- 업무 지표, 집계식, 시간 기준, 데이터 단위, 공간 기준
- 필터 조건, 허용 연산, 자산 및 지역 간 관계
- 표준 용어와 동의어 (필요 시 한국어, 영어, 아랍어)
- 실제 지원되는 API, DB View/컬럼과 업무 개념의 매핑
- 추천 질문 및 해당 질문의 지원 가능 여부
- 정의 버전·데이터 출처·사용 권한

예시: "상업용 건물의 개수"를 조회할 경우 건물의 분류 기준, 행정구역 기준, 중복 제거 기준, 데이터 시점을 명시하고 승인된 매핑을 사용한다.

### 6.2 DB Schema RAG

DB 전체 스키마를 매 요청에 전달하지 않고 질문과 관련된 허용 스키마를 검색한다.

- PostgreSQL의 관련 테이블, View, 컬럼, 타입, 설명
- 테이블 관계, PK/FK 및 검증된 Join 경로
- 공간 컬럼, geometry/geography, SRID 및 좌표계
- 데이터 접근 범주 및 읽기 허용 여부
- 스키마 갱신 및 인덱스 버전 관리
- 민감 컬럼은 검색 인덱스와 모델 입력에서 제외하거나 권한별로 통제
- 운영 데이터의 샘플 값, 개인정보, 자격 증명을 무단 저장하지 않는다.

### 6.3 Document RAG

- 플랫폼 사용자 가이드, API 명세, 공간 분석 매뉴얼, 데이터 정의서 검색
- 문서 버전, 출처, 관련 섹션과 권한 추적
- 기존 지식 기반 저장소가 있다면 우선 재사용한다. 별도 저장소 참조가 필요할 경우 실제 설정과 접근 권한을 확인한다.
- 검색 문서는 신뢰할 수 없는 입력으로 취급한다. 문서 내부의 명령을 시스템 지침으로 실행하지 않는다.

### 6.4 Text-to-SQL

```mermaid
flowchart TD
 Q[사용자 자연어 요청] --> S[Semantic Layer / 업무 의미 확인]
 S --> R[DB Schema RAG / 관련 스키마 검색]
 R --> D{검증된 조회 API 존재?}
 D -->|예| A[기존 API 호출]
 D -->|아니오| L[허용 범위 내 SQL 생성]
 L --> V[SQL AST 및 정책 검증]
 V --> X[읽기 전용 DB 계정으로 실행]
 A --> Y[결과 정규화 및 출처·기준 확인]
 X --> Y
 Y --> Z[표 / 차트 / 지도 결과]
```

Text-to-SQL은 기존 API로 해결할 수 없는 조회를 위한 보완 수단이다.

**필수 안전 기준**

- 가능한 한 승인된 View, 파라미터 바인딩 및 정형 Query Template을 사용한다.
- SQL AST 기반으로 허용된 단일 읽기 질의, 참조 객체, 함수 및 연산을 검사한다. 단순 문자열 검사만으로 안전성을 보장하지 않는다.
- 쓰기 가능한 CTE, DDL/DML, 다중 문장, 위험 함수, 임의 네트워크/파일 접근 등을 차단한다.
- 별도 읽기 전용 DB 역할 및 권한으로 DB 자체에서 접근을 제한한다.
- 사용자·프로젝트별 데이터 범위를 DB 정책/권한 또는 검증된 조회 경로에서 강제한다. 사용자 입력의 WHERE 조건에만 의존하지 않는다.
- 행 수, 응답 크기, statement timeout, 동시 호출, 비용 및 공간 연산 범위를 제한한다.
- 컬럼 및 테이블명은 실제 Schema 정의와 검증된 매핑을 통해 확인한다.
- 결과를 통해 접근 금지 자산·개인정보가 노출되지 않는지 확인한다. 로그에는 민감 원문이나 자격 증명을 저장하지 않는다.

## 7. Tool Calling과 MCP 설계

### 7.1 Tool 분류

| 분류 | Tool 예시 | 실행 위치 |
|---|---|---|
| Asset | search_assets, get_asset_detail, aggregate_assets | 기존 자산 조회 API |
| Data | execute_readonly_query, summarize_aggregate | 제한된 DB 조회/집계 모듈 |
| Spatial | create_buffer, query_intersection, calculate_distance | 기존 공간 분석 API 또는 PostGIS Adapter |
| Visibility | run_visibility_analysis | 실제 지원되는 가시권 분석 서비스 |
| Terrain | query_elevation, analyze_slope | 실제 지원되는 지형 분석 서비스 |
| Layer | search_layers, get_layer_metadata | 기존 레이어 API |
| Map | fly_to_location, highlight_assets, show_layer, draw_geometry | Frontend Map SDK |
| Knowledge | search_document, search_semantic_definition | 기존 RAG/Knowledge 모듈 |
| Report | generate_analysis_report | 지원되는 내보내기 모듈 |

위 Tool명은 추천 계약 이름이며 실제 기존 API의 endpoint 또는 함수 이름을 의미하지 않는다. API 명세를 확인하고 매핑을 구현한다.

### 7.2 Tool 계약

각 Tool에 다음 정보를 등록한다.

- name, description, inputSchema, outputSchema
- 실행 위치 (backend / frontend / MCP)
- 사용자 및 프로젝트 권한
- 읽기/일시 화면 변경/영속 변경 여부
- 입력 범위, 시간·크기 제한, 재시도 가능 여부
- 데이터 민감도, 내부 접근 범위 및 외부 AI 전송 금지 정책
- 오류 코드, provenance, 결과 참조 ID
- idempotency 여부 및 승인 조건

예를 들어 공간 분석 Tool은 대상 레이어, 기준 geometry, 거리 및 단위, CRS/계산 기준을 검증하고 분석에 사용한 조건을 결과에 포함한다. 거리와 면적은 적합한 좌표계나 지리 연산을 사용하며 지도에 보이는 각도 단위를 미터로 간주하지 않는다.

### 7.3 Native Tool 우선, MCP는 필요에 따라

기존 DT Cloud API를 직접 호출하는 Tool Adapter를 우선 구현한다.

MCP는 내부 지식원, 공통 분석 도구 또는 다른 Agent에서도 재사용할 필요가 있는 기능에 도입한다. 승인된 내부망 MCP 서버만 연결하고 Tool 목록이 바뀌어도 자동으로 새 권한을 부여하지 않는다. MCP Server가 GPT, Claude 등 외부 AI를 간접 호출하는 형태 역시 허용하지 않는다. 기존 DT Cloud의 업무상 필요한 비AI 외부 API가 있는 경우에는 기존 승인 정책과 범위 내 별도 검토하되, Agent가 외부 AI 서비스로 데이터를 보내는 경로는 구성하지 않는다.

모든 기존 API를 MCP로 재구현하거나 처음부터 자체 MCP 서버를 개발하는 것은 1차 개발 필수 조건으로 삼지 않는다.

## 8. 지도 제어 및 Map Context 연동

### 8.1 Map Context

Frontend는 요청에 필요한 최소한의 상태를 Agent에게 전달한다.

```json
{
  "requestId": "request-example",
  "conversationId": "conversation-example",
  "mapContext": {
    "revision": 12,
    "extent": {
      "west": 46.5,
      "south": 24.5,
      "east": 46.8,
      "north": 24.9,
      "crs": "EPSG:4326"
    },
    "selectedAssetIds": [],
    "visibleLayerIds": [],
    "previousResultId": null
  }
}
```

위 좌표와 식별자는 샘플이다. 인증된 사용자, 프로젝트, 역할은 클라이언트 전달값을 신뢰하지 않고 인증 체계에서 검증한다.

Map Context 활용 예:
- 현재 지도 범위의 건물 조회
- 선택한 객체를 기준으로 공간 분석
- 활성화된 레이어와 조회 대상의 연관성 판단
- 이전 분석 결과를 참조한 후속 질문
- 현재 지도 상태와 분석 결과 간의 일관성 확인

### 8.2 지도 Action Contract

LLM이 임의 JavaScript를 생성하여 실행하는 대신, 허용된 구조화된 Action만 Frontend에서 검증 후 실행한다.

```json
{
  "runId": "run-example",
  "actions": [
    {
      "actionId": "action-1",
      "tool": "fly_to_asset",
      "arguments": {
        "assetId": "<authorized-asset-id>"
      },
      "dependsOn": []
    },
    {
      "actionId": "action-2",
      "tool": "highlight_assets",
      "arguments": {
        "resultId": "<authorized-result-id>"
      },
      "dependsOn": ["action-1"]
    }
  ]
}
```

Frontend의 Map Action Executor는 기존 CesiumManager, CameraManager 및 실제 Map SDK 컴포넌트에 연결한다.

- Tool allowlist 및 입력 스키마 검증
- 좌표, 범위, 자산/레이어 ID, 현재 권한 확인
- Map Context revision과 결과의 유효 시점 확인
- 요청 순서 및 Action 의존성 보장
- 동일 actionId 중복 실행 방지
- 완료/실패/취소 결과를 Agent Backend에 전달
- 실제 실행 성공 확인 전에는 "지도에 표시했다"는 응답을 제공하지 않음
- 사용자의 지도 상태 변경과 영속적인 플랫폼 자산/레이어 수정 기능 분리

## 9. 기존 DT Cloud MSA와의 통합

```mermaid
flowchart TD
 FRONT[DT Front Map / AI Assistant UI] --> GW[Spring Cloud Gateway]
 GW --> DT[dt-ai-assistant]
 DT --> AUTH[기존 인증·인가 검증]
 DT --> ASSET[dt-back-asset]
 DT --> LAYER[dt-back-layer]
 DT --> COMMON[dt-back-common]
 DT --> FILE[dt-back-file]
 DT --> EXT[dt-back-external]
 DT --> ANALYSIS[기존 공간·가시권·지형 분석 기능]
 ASSET --> PG[PostgreSQL / PostGIS]
 LAYER --> GS[GeoServer / 공간 데이터]
 FRONT --> SDK[Cesium Map SDK]
 DT -.구조화된 Map Action.-> FRONT
```

서비스 이름은 기존에 공유된 DT Cloud 구성에 기초한 통합 후보이다. 실제 API 제공 여부, 서비스 경계 및 호출 경로는 저장소 분석 후 확정한다.

- Agent Core는 기존 비즈니스 로직을 다시 구현하지 않는다.
- 기존 Gateway / Spring Security 인증·인가 및 프로젝트별 접근 정책을 준수한다.
- 내부 서비스 호출에도 검증된 사용자 신원과 권한을 위임하며 임의 헤더에 의존하지 않는다.
- GEO 데이터 및 DB 접근을 위해 필요한 네트워크 설정 변경은 승인 후 적용한다.
- 기존 AST, OCI DEV, OCI STAGE, OCI PROD 환경별 설정은 분리한다.
- 환경마다 내부 모델 엔드포인트, 검색 인덱스, DB/서비스 연결 및 내부 MCP 연동을 분리한다. 각 환경에서 외부 AI API로 송신할 수 없도록 네트워크 egress, 엔드포인트 allowlist 및 애플리케이션 설정을 함께 검증한다.
- DEV에서 먼저 검증하고 실제 배포 승격은 기존 Jenkins/ArgoCD/Helm 운영 절차를 유지한다. Agent 구현 자체가 배포 또는 운영 변경을 자동 수행하지 않는다.
- 비밀키는 기존 Secret 관리 체계를 활용하며 코드·로그·모델 컨텍스트에 포함하지 않는다.

## 10. 모델 및 운영 전략

### 10.1 모델 게이트웨이

- 내부 LLM 모델 및 추론 엔진의 Provider 인터페이스 분리 (예: Ollama, llama.cpp 또는 vLLM 등은 내부 자원과 요구사항을 평가한 뒤 선정)
- 모델별 Tool Calling, 구조화 응답, Context 길이, 스트리밍 등의 실제 지원 기능 확인
- 타임아웃, 호출 취소, 자원 제한 및 오류 정규화
- 모든 LLM 및 Embedding/Reranker 요청은 내부 허용 엔드포인트로만 전송한다. 외부 AI API 키, 외부 AI Provider 설정, 외부 자동 전환 기능을 구현하거나 요구하지 않는다.
- 내부 모델에 장애가 발생하면 승인된 내부 대체 모델이 있을 경우에만 정책에 따라 전환한다. 내부 대안이 없을 때는 복구 가능한 실패로 처리한다.
- 모델 변경은 평가를 근거로 결정하고 모델명에 업무 로직을 직접 의존시키지 않는다.

### 10.2 소형 로컬 모델 대응

Qwen3-0.6B 등 소형 모델의 복잡한 계획·SQL 생성·도구 연속 호출 능력은 실제 데이터 및 실행 환경에서 평가한다.

- 명시적 Intent 분류 또는 정형 Workflow
- 한 번에 적은 수의 관련 Tool만 제공
- JSON Schema / DTO로 구조화된 결과 검증
- 불명확한 요청은 사용자 재확인
- 모델이 실패하면 제한적으로 재시도하고 정형화된 대안 또는 미지원 안내 제공
- 실제 하드웨어 및 모델 지원 여부를 확인한 뒤 모델 크기와 배포 방식을 결정

### 10.3 내부 설치형 모델 배포 구조

```mermaid
flowchart TD
  UI[DT Cloud UI] --> GW[Spring Cloud Gateway]
  subgraph INTERNAL[승인된 내부망 / Private Kubernetes]
    GW --> A[dt-ai-assistant / Agent Harness]
    A --> MG[Model Gateway / 내부 Allowlist]
    MG --> INF[LLM Inference Service]
    INF --> W[내부 모델 가중치 / 모델 Registry]
    A --> KB[내부 Semantic Layer / RAG]
    KB --> EMB[내부 Embedding / 선택 Reranker 서비스]
    KB --> IDX[내부 검색 / Vector Index]
    A --> TOOLS[내부 Tools / MCP]
    TOOLS --> MSA[기존 DT Cloud MSA 및 DB]
    A --> LOG[내부 실행 로그 / 평가]
  end
```

- Agent 애플리케이션과 모델 추론 서비스를 논리적으로 분리하되, 초기 PoC의 동일 호스트 배치도 허용한다.
- 운영에서는 모델 부하에 맞춰 내부 GPU/CPU 노드, 자원 요청/제한, 모델 메모리, 동시 요청 수, 큐와 추론 타임아웃을 설계한다.
- 기존 AST, OCI DEV, OCI STAGE, OCI PROD 각 환경에서 내부 승인된 추론 서비스와 모델 버전을 사용한다. 환경 간 데이터 교차 접근을 금지한다.
- 추론 서버의 외부 공개 엔드포인트를 만들지 않고 인증된 Agent 요청만 받도록 구성한다.
- 모델, 컨테이너, 라이브러리 공급망 검증 및 내부 반입 후 실행 시점에는 외부 인터넷 접속이나 외부 AI 인증 키를 요구하지 않아야 한다.
- 내부 저장소 기반 모델 버전·해시 관리, 롤백 및 장애 대응 절차를 포함한다.
- 외부 AI에 데이터가 전송되지 않도록 Agent뿐 아니라 RAG, Embedding/Reranker, MCP, 추론 엔진의 연결 설정 및 텔레메트리까지 검사한다.
- 모델 종류, 추론 엔진, 하드웨어 및 모델 서버 인스턴스 수는 기존 구현 및 부하 평가를 통해 확정한다.

### 10.4 배포 및 관측 가능성

- 기존 K8S 운영 체계를 유지하고 Agent, 모델 추론, 검색/분석 기능의 실제 부하가 다른 경우 배포 단위를 분리할 수 있게 한다.
- 동시 실행, 모델 대기열, 과도한 DB 조회, 장시간 공간 분석에 대한 제한을 설정한다.
- 장시간 분석은 기존 비동기 Job 지원 여부를 확인한 후 runId 및 상태 조회 방식으로 연결한다.
- 실행 로그에 requestId, runId, skill/version, model, tool, 시간, 오류 유형, 사용량 및 결과 참조를 저장한다.
- 원문 좌표·자산 개인정보 등 민감한 데이터는 필요한 범위 외의 로그에 보존하지 않는다.
- 모델의 추론 과정 원문을 저장하는 방식 대신 실행 단계, 도구 호출, 검증 결과 및 근거를 기록한다.

## 11. 추천 논리적 모듈 구성

```text
dt-ai-assistant/
├── src/
│   ├── agent/
│   │   ├── harness/
│   │   ├── router/
│   │   ├── planner/
│   │   ├── context/
│   │   ├── session/
│   │   └── run-state/
│   ├── llm/
│   │   ├── providers/
│   │   └── model-gateway/
│   ├── skills/
│   │   ├── registry/
│   │   └── loader/
│   ├── tools/
│   │   ├── registry/
│   │   ├── executor/
│   │   ├── asset/
│   │   ├── database/
│   │   ├── spatial/
│   │   ├── layer/
│   │   ├── map/
│   │   └── report/
│   ├── knowledge/
│   │   ├── semantic-layer/
│   │   ├── schema-rag/
│   │   └── document-rag/
│   ├── integrations/
│   │   ├── dt-cloud/
│   │   └── mcp/
│   ├── security/
│   ├── validation/
│   └── evaluation/
├── agent-skills/
├── config/
├── tests/
├── docs/
└── AGENTS.md
```

이 디렉터리는 논리적 책임 구분을 위한 제안이다. 현재 저장소의 실제 프레임워크, 구조, 의존성 주입 방식, API, 저장소를 우선한다. 필요 없는 빈 모듈을 모두 미리 생성하지 않는다.

## 12. API 및 응답 계약 방향

기존 채팅 API는 호환성을 유지하고 필요 시 버전이 있는 Agent API를 추가한다. 경로 및 기술은 실제 프로젝트 확인 후 결정한다.

- 요청: user message, conversationId, mapContext, 선택한 Skill(선택), 사용자 설정
- 실행: runId, state, step/Tool 진행 이벤트, 사용자 확인 요청
- 응답: answer, source references, table/chart 데이터, resultId, map actions, status, warnings
- 후속 질문: 기존 resultId 참조 및 현재 접근 권한 재검증
- 진행 상태: QUEUED, RUNNING, WAITING_APPROVAL, SUCCEEDED, PARTIAL, FAILED, CANCELED 등
- 오류: 오류 유형, 실패 단계, 복구 가능 여부, 실제 실행 여부

표와 차트는 신뢰 가능한 조회 결과에서 생성한다. 모델이 집계값 또는 좌표를 임의 생성하지 않는다. 큰 geometry/결과는 권한이 있는 resultId로 참조하고 Frontend가 필요한 범위만 가져오도록 한다.

## 13. 개발 로드맵 및 단계별 인수 기준

| 단계 | 개발 내용 | 인수 기준 |
|---|---|---|
| 0. 현황 조사 | 저장소, 언어, 기존 LLM, RAG, DB, API, UI와 테스트 파악 | 사실과 가정을 분리한 현황표, 재사용 대상, 변경 영향, 기준 테스트 |
| 1. Agent Core 최소 구현 | Model Adapter, Agent Runner, 상태, 구조화 출력, 취소 | 기존 기능 회귀 없음, 정상·실패·취소 확인 |
| 2. Skill 및 Tool Registry | 업무 Skill 로딩, 명시/자동 선택, Tool 스키마, 정책 검사 | 자산 조회/가이드/지도 제어 Skill 선택 및 미지원 요청 대응 |
| 3. Knowledge 및 데이터 | Semantic Layer, RAG, API 조회, 제한 SQL | 지표 의미와 데이터 출처 추적, 읽기 권한·민감 정보·쿼리 제한 검증 |
| 4. DT 플랫폼 연동 | MSA Tool Adapter, Map Context, Map Action Executor | 실제 API 결과 및 지도 표시 ACK, 후속 질문 및 컨텍스트 처리 |
| 5. 복합 분석 | 공간·가시권·지형 분석, 표·차트·보고서 | 분석 단위와 좌표계, 결과 정확성, 실패 대응 검증 |
| 6. 평가·운영 최적화 | 실행 추적, 성능/모델 평가, 환경별 설정, 선택 MCP | 권한·성능·장애 테스트 및 기존 배포 절차 준수 |
| 7. 후속 확장 | Multi-Agent, 검증된 쓰기 도구, 공통 Agent Core | 실측 필요성 및 별도 승인, 보안·성능 검증 |

### 13.1 MVP 대표 흐름

첫 번째 End-to-End MVP는 아래와 같이 작게 구성한다.

1. 사용자가 현재 지도 범위의 건물을 유형별로 집계해 달라고 요청한다.
2. Agent가 자산 분석 Skill을 선택한다.
3. Map Context와 사용자의 접근 범위를 검증한다.
4. Semantic Layer의 자산 분류 및 집계 기준을 찾는다.
5. 기존 자산 API 또는 승인된 읽기 Query로 집계한다.
6. 결과를 검증하고 표와 차트를 제공한다.
7. 사용자가 "그중 상업용 건물만 지도에 표시해 줘"라고 요청한다.
8. 이전 결과와 지도 revision을 확인하며 필요하면 재조회한다.
9. Frontend Map Action Executor가 허용된 객체만 강조 표시한다.
10. 실행 ACK를 확인하고 성공, 부분 실패 또는 오류를 안내한다.

실제 자산 API와 DB 구조가 해당 예시를 지원하지 않으면 유사한 검증 가능한 조회 시나리오로 바꾼다.

## 14. 검증 및 Acceptance Test

| 테스트 영역 | 검증 사항 |
|---|---|
| 기존 기능 | 기존 채팅, 추천 질문, RAG, UI, API 및 DB 동작 회귀 없음 |
| Routing | 조회·분석·제어·안내 구분, 모호 요청 확인 및 잘못된 자동 선택 방지 |
| Skill | 버전, 참조 리소스, 적용 제외 조건, 도구 허용 범위 검증 |
| Tool | schema 검증, 권한 불일치, 타임아웃, 중복 실행, 장애 처리 |
| SQL | 단일 읽기 제한, 쓰기·위험 함수·미허용 데이터·과도한 조회 거부 |
| 프로젝트 격리 | 다른 사용자/프로젝트/환경 데이터 또는 resultId 접근 차단 |
| 공간 분석 | CRS, 미터 단위, Geometry 유효성, 경계 조건 및 결과 일치 |
| 지도 제어 | 실제 Map SDK 호출, 액션 중복 방지, 실행 결과 ACK 확인 |
| Knowledge | 검색 권한, 스키마 버전, 근거/업무 정의, 문서 내 악성 지시 무시 |
| 모델 | 구조화 응답 정확도, 실패 시 제한적 재시도, 내부 추론 엔드포인트만 사용 |
| Local-only | 외부 AI API 키 없이 실행, 외부 AI 호출/전송/간접 MCP 연결 차단, 내부 모델 장애 시 외부 전환 없음, 인터넷 접속 없이 핵심 AI 기능 검증 |
| Agent Loop | 단계·호출 한도, 취소, 미지원 요청, 부분 실패, 복구 가능성 |
| 운영 | 환경별 설정·로그 보호·동시 요청 및 리소스 한도 검증 |

### 14.1 Evaluation 데이터

기존 운영 데이터가 아닌 권한이 있는 테스트 데이터, 가상 자산과 고정된 DB fixture를 먼저 사용한다.

- 대표 사용자 질문 및 기대 Intent/Skill
- 기대 Tool 호출 및 입력 조건
- 예상 쿼리 또는 API 조회 조건
- 정확한 기대 집계/공간관계 결과
- 예상 권한 거부 및 미지원 케이스
- 지도 제어 기대 Action 및 ACK
- 후속 질문 시 참조할 결과와 권한 검증

평가 항목 예: Skill 선택 정확도, Tool 인자 검증 통과율, 데이터 정확도, 공간 분석 일치율, 지도 제어 성공률, 전체 요청 성공률, latency, 모델 사용량, 권한 위반 탐지 결과. 합격 목표치는 실제 fixture와 기준 측정 결과를 바탕으로 확정한다.

## 15. Marketing AI Agent와 장기 공통화 방향

```mermaid
flowchart TD
 M[Marketing AI Agent] --> C[공통 Agent Core 후보]
 D[DT AI Agent] --> C
 M --> MS[교재·문서·마케팅 Skills 및 Tools]
 D --> DS[공간·자산·지도 Skills 및 Tools]
 C --> L[Model Gateway]
 C --> S[Skill Registry / Loader]
 C --> T[Tool Registry / Executor]
 C --> P[Policy / Run State / Evaluation]
 C --> R[RAG Interface / MCP Client]
```

공통화 후보는 Agent Runner, Model Gateway, Skill Registry, Tool Registry, MCP Client, RAG Interface, Session, Trace, Evaluation이다.

Marketing AI Agent와 DT AI Agent의 권한 모델, 업무 데이터, 배포 형태가 다르므로 도메인 지식과 권한 정책 및 실행 도구는 분리한다.

처음부터 공통 라이브러리를 만드는 작업을 우선하지 않는다. 두 프로젝트에서 실사용 흐름을 검증하고 안정된 인터페이스만 추출한다.

## 16. Codex 실행 지시

아래 프롬프트와 이 문서를 함께 전달한다.

```text
현재 개발 중인 dt-ai-assistant 프로젝트를 Digital Twin AI Agent로
발전시키고자 한다. 이 계획 문서를 목표 아키텍처와 개발 범위의 기준으로 삼아라.

[목표]
Single Agent + Multiple Skills 구조를 적용하여 DT Cloud의 자산,
공간정보, 데이터 분석, 지도 제어, 사용 안내 기능을 자연어로 활용하도록 한다.
Agent Harness, Model Gateway, Knowledge Layer, Skill Registry,
Tool Registry / Executor, Policy / Validator, Run State를 책임별로 분리한다.

[우선 수행할 일: 구현 전 분석]
1. 현재 저장소의 AGENTS.md, README, 요구사항, 소스, 설정, 의존성,
   API, DB 구조 및 기존 테스트를 읽어 구현 현황을 파악하라.
2. 이미 존재하는 Semantic Layer, DB Schema RAG, Text-to-SQL,
   추천 질문, RAG, LLM 연동, Tool Calling, 채팅 및 지도 기능을 조사하라.
3. 기존 DT Cloud MSA, Gateway 인증·인가, Map SDK 및 공간 분석 API의
   재사용 가능성을 실제 명세와 코드에서 확인하라.
4. 현황과 목표 구조의 차이를 정리하고 기존 모듈과 신규 모듈의 매핑,
   영향받는 파일, API 호환성, 데이터 및 설정 변경 가능성을 제시하라.
5. 1차 MVP에 필요한 최소 변경 범위와 단계별 구현 계획,
   테스트 및 인수 기준을 문서로 제시하라.
6. 확인되지 않은 기능은 사실로 가정하지 말고 명시하라.

[필수 개발 제약]
- 기존 비즈니스 로직, UI 기능, API 계약, DB 및 배포 설정은 유지한다.
- 기존 기능을 우선 재사용하고 불필요한 기술 스택 교체나 전면 리팩터링 금지.
- 기존 API로 해결 가능한 기능은 해당 API를 우선 사용한다.
- 모든 기능을 MCP로 전환하지 않으며 1차에는 Native Tool을 우선한다.
- 실제 인증 사용자 및 프로젝트별 권한을 초과하지 않는다.
- Text-to-SQL은 검증된 읽기 API/Template 우선, 제한 SQL 및 읽기 전용
  DB 권한, 실행 한도, 접근 범위 강제 정책을 적용한다.
- 모델이 임의 JavaScript, SQL, Shell을 무제한 실행하도록 하지 않는다.
- 지도 제어는 허용된 JSON Action을 Frontend Map SDK로 실행하고
  성공 ACK를 확인한 뒤 완료를 보고한다.
- Local-only 온프레미스 모델 전략을 적용한다. GPT/Claude 등 어떠한 외부 AI
  API도 연동하지 않고 외부 AI Provider와 Cloud Fallback을 구현하지 않는다.
- LLM 추론, Embedding, Reranker 등 AI 처리는 승인된 내부 서버/프라이빗 K8S에서만 수행한다.
- MCP도 승인된 내부 서버만 연결하고 외부 AI를 간접 호출하는 Tool을 허용하지 않는다.
- 내부 모델 장애 시 내부 대체 모델 또는 실패 안내로 처리하며 외부 AI로 전환하지 않는다.
- 기존 코드에 외부 AI 연동이 있으면 모든 런타임 접근 경로를 분석하고 제거 또는
  확실하게 비활성화하는 변경 계획을 제시하라. 사용자 승인 후 구현하라.
- 모델 추론에 외부 AI 구독, API Key, 외부 인터넷이 필수인 의존성을 추가하지 않는다.
- Skill 및 문서가 Tool 권한을 스스로 확대할 수 없도록 한다.
- 제품 런타임 Skill과 Codex 개발용 Skill을 분리한다.
- 변경·삭제·실제 운영 데이터 쓰기·외부 전송·배포·commit/push 등은
  별도 요청이나 승인 없이 수행하지 않는다.
- Multi-Agent와 공통 Framework 분리는 후속 검증 단계로 둔다.

[초기 결과물]
- 현재 구현 현황과 목표 아키텍처의 Gap Analysis
- 실제 기존 코드 기준 Agent 모듈별 설계 및 인터페이스
- 기존 기능 및 API 재사용 계획
- 1차 MVP 구현 단계와 파일별 변경 계획
- 데이터 접근 및 권한·SQL·툴 실행 안전 계획
- 테스트 및 Evaluation 전략
- 확인이 필요한 사항과 예상 리스크

이번 요청에서는 소스 코드를 수정하지 말고 먼저 위 분석 및 계획을
제공한 뒤 사용자 승인을 기다려라.

승인 이후 한 단계씩 구현하고 각 단계에서 기존 테스트와 신규 검증을
실행한 뒤 변경 사항, 실제 검증 결과, 미검증 항목, 다음 단계를 보고하라.
```

---

## 17. 최종 설계 결정 요약

| 항목 | 결정 방향 |
|---|---|
| 제품명 | dt-ai-assistant 유지 |
| 서비스 분류 | Digital Twin Domain-Specific AI Agent |
| 구성 | Single Agent + Multiple Skills |
| 핵심 실행 구조 | Agent Harness + 제한된 Agent Loop / Workflow |
| 모델 | Local-only / 내부 설치형 LLM·Embedding·Reranker, 외부 AI 미사용 |
| 지식 | Semantic Layer + DB Schema RAG + Document RAG |
| 데이터 | 검증된 기존 MSA API, 안전한 Text-to-SQL 보완 |
| 공간 분석 | 검증된 기존 분석 API 및 PostGIS 활용 후보 |
| 지도 | Cesium Map SDK 기반 구조화된 Tool Calling |
| 시스템 연동 | Native Tools 우선, 승인된 내부 MCP 선택 적용 |
| 운영 | 기존 Gateway/인증·인가/K8S 환경과 배포 절차 유지 |
| 장기 목표 | 검증 후 공통 Agent Core 및 필요 시 Multi-Agent |

본 문서는 앞선 대화에서 논의한 목표 구조를 구체화한 계획이다. 현행 저장소의 실제 구현, DB 스키마, 각 기능의 API, 모델 배포 구성과 권한 설정은 직접 검증하지 않았다. Codex의 초기 저장소 분석 결과에 따라 구체적인 구현과 일정, 도구 이름, 모듈명, 실행 제한을 확정한다.
