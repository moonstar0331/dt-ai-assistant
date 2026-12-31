# dt-ai-assistant

KSA 디지털 트윈 지도에서 자연어로 지도를 조작하고, 사용법과 데이터에 대해 질문할 수 있는 **로컬 AI Assistant PoC**입니다. Python 서버가 질문의 의도를 파악하고 실행 계획이나 답변을 반환합니다. 시설 집계와 공원 주변 영역처럼 데이터가 필요한 요청은 정해진 Skill과 도구가 처리하고, 지도 조작은 로그인한 사용자의 권한과 현재 화면 상태를 확인한 지도 앱이 수행합니다.

공부와 사업을 함께 하는 프로젝트이며, 문서는 AI Platform·Backend Engineer를 처음 준비하는 사람도 따라올 수 있게 씁니다. 다음 순서로 읽으면 됩니다.

1. [실행 명령](#실행-명령-powershell)으로 서버를 띄워 봅니다.
2. [학습 가이드](docs/learning-guide.md)에서 개념을 코드와 함께 익힙니다.
3. [구조와 설계 이유](docs/architecture.md)에서 요청 하나가 지나가는 길을 따라갑니다.
4. [로드맵](docs/roadmap.md)에서 다음에 할 일을 봅니다. 현재 상태는 [SESSION.md](SESSION.md)에 있습니다.

## 주요 기능

| 기능 | 처리 방식 | 질문 예시 |
| --- | --- | --- |
| 자연어 지도 조작 | 현재 레이어·배경지도·도구를 찾아 계획을 만들고, 여러 단계면 실행 전 미리보기를 표시합니다. | “타이프 정사영상을 켜고 도로망은 꺼 줘” |
| 분석 도구 제어 | 권한이 있는 지형·일조·가시권 메뉴를 열고 입력값을 설정합니다. 분석 영역이나 관측점은 지도에서 먼저 지정합니다. | “토공량 분석 열고 기준고를 120으로 설정해 줘” |
| 사용법 질문 | 감수된 카드에서 근거를 찾아 답하고, 답변 아래에 출처를 표시합니다. | “일조 분석은 뭘 알려줘?” |
| DB 스키마 설명 | 허용된 테이블·컬럼·코멘트와 시멘틱 정의를 대조해 데이터 항목과 집계 기준을 설명합니다. | “공원 데이터에는 어떤 항목이 있어?” |
| 공원 통계 조회 | 기존 자산 분석 API에서 조회한 도시별 공원 통계와 조회 시각을 표시합니다. | “메디나에 공원이 몇 개야?” |
| 시설 유형별 집계 | 도시 한 곳의 학교·병원·공원·모스크 건수를 표와 막대 차트로 보여 줍니다. 숫자는 자산 분석 API 응답의 합계이며 모델이 쓰지 않습니다. | “메디나 시설 유형별로 집계해 줘” |
| 지자체별 집계 | 승인된 템플릿으로 시설 유형 하나의 지자체별 건수(상위 20개까지)를 보여 줍니다. | “메디나 학교를 지자체별로 집계해 줘” |
| 후속 질문 | 직전 집계 결과를 바탕으로 자산 분석 서비스에서 해당 유형을 표시하는 단계를 준비합니다. 완료 여부는 브라우저가 알려 줍니다. | “그중 학교만 표시해 줘” |
| 공원 주변 영역 | 아랍어 공원 이름으로 한 곳을 찾아 자산 분석 서비스가 계산한 주변 영역(반경은 분류별 고정값)을 지도에 그립니다. | “메디나 حديقة إدمان 주변 영역 보여줘” |
| 건물 인허가 현황 | 도시 한 곳의 전체 건물 수와 인허가 자료가 연결된·연결되지 않은 건물 수를 BVD의 NCBM 통계에서 읽어 줍니다. 용도별로도 볼 수 있습니다. | “메디나 건물 인허가 현황 알려줘” |
| Red Zone 건물 수 | 도시 한 곳의 건물 중 Red Zone 밖과 안(인허가 있음·없음)의 수를 BVD 위반 통계에서 읽어 줍니다. 저장된 분석 결과이며 실시간 값이 아닙니다. | “메디나 레드존 건물 수 알려줘” |
| NCBM 화면 열기 | 건물 인허가 답변에 이어서 같은 도시의 NCBM 대시보드를 엽니다. | “NCBM 화면에서 보여줘” |
| 추천과 관리 화면 | 사용자 권한에 맞는 질문과 서비스를 추천합니다. 승인 관리자는 수집한 스키마, ERD, 시멘틱 정의, 공원 집계 SQL을 확인할 수 있습니다. | “건물 주변 일조를 어디서 확인해?” |

## 아키텍처

```text
브라우저의 DT 지도 앱과 Map SDK
    │ 현재 화면 상태·권한 카탈로그·질문
    ▼
Vite 개발 프록시 (5000) ── JSON ── Python Assistant (8012)
                                     ├─ AgentRunner + Skill       /agent/run: 단계·도구·시간 한도 적용
                                     ├─ llama.cpp + Qwen3.5-4B   답변·실행 계획 생성
                                     ├─ 로컬 E5                   카드·레이어 후보 검색
                                     ├─ 지식 카드·시멘틱 정의       답변 근거
                                     ├─ 개발 DDL / PostgreSQL     스키마 메타데이터 수집
                                     ├─ 기존 인증 API              로그인·권한 확인
                                     ├─ 기존 자산 분석 API         시설 통계·공원 목록·주변 영역 조회
                                     └─ 기존 BVD API              건물 인허가 통계 조회
```

| 구성요소 | 역할 |
| --- | --- |
| [지도 앱](../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/) | 채팅, 추천 질문, 관리 화면과 실행 미리보기를 표시합니다. Map SDK가 검증된 단계를 실행합니다. |
| [Python 서버](app/main.py) / [HTTP 처리](app/api/routes.py) | 인증과 요청 형식을 확인하고, 답변·계획·관리 정보를 JSON으로 반환합니다. |
| [Agent 실행기](app/agent/runner.py) / [Skill 등록](app/agent/skills.py) / [라우터](app/agent/router.py) | `/agent/run`의 요청을 Skill에 연결하고, 단계 6개·도구 호출 4개·30초 한도 안에서 실행합니다. Skill이 선언하지 않은 도구는 호출할 수 없습니다. |
| [결정적 워크플로](app/agent/workflows/) | 시설 집계, 지자체별 집계, 후속 질문, 공원 주변 영역, 건물 인허가 현황을 코드로 처리합니다. 모델을 쓰지 않아 숫자나 좌표가 만들어지지 않습니다. |
| [앱 선언](registry/apps/) / [공통 실행기](app/tools/executor.py) / [도구 계약](app/tools/contracts.py) | 선언에 적힌 API를 한곳에서 호출합니다. 앱별 도시 권한, 입력값, 시간과 크기 제한을 확인하고, Skill이 쓸 수 있는 도구 이름을 정의합니다. |
| [도구 선택](app/agent/tool_choice.py) | 정규식이 놓친 질문에 로컬 모델이 선언된 도구 중 하나를 고릅니다. 지원하지 않는 조건은 코드가 거절합니다. |
| [자산 변환](app/tools/asset.py) / [BVD 변환](app/tools/bvd.py) | API 응답을 검사해 답변에 쓸 숫자로 바꿉니다. |
| [선언형 답변](app/agent/workflows/declared.py) / [값 읽기](app/tools/record.py) | 선언의 `read`와 `answer`만으로 도시별 숫자를 읽어 문장과 표를 만듭니다. 도구마다 Python을 쓰지 않습니다. |
| [로컬 모델 실행기](app/llm/llama_server.py) | Windows용 llama.cpp에서 Qwen3.5-4B GGUF를 실행합니다. |
| [검색 및 시멘틱 처리](app/retrieval/) | 카드와 레이어는 문자열 유사도와 로컬 E5 벡터를 사용합니다. 스키마 검색은 테이블·컬럼 이름, 별칭과 업무 설명을 사용합니다. |
| [플랫폼 데이터 연결](app/infrastructure/) | 승인 범위 안에서 스키마를 수집하고 검증된 카탈로그를 갱신합니다. |

## 폴더 구조

```text
dt-ai-assistant/
├── app/
│   ├── main.py                       # 설정 읽기와 서버 시작
│   ├── api/routes.py                 # HTTP 경로·로그인 검증
│   ├── api/assistant_inspector.py    # ERD·추천 질문·SQL 미리보기
│   ├── agent/workflow.py             # 계획·답변 경로 연결
│   ├── agent/map_planner.py          # 자연어 명령과 실행 계획 검증
│   ├── agent/knowledge_answer.py     # 질문 분기와 근거 기반 답변
│   ├── agent/runner.py               # AgentRunner: 한도·취소·trace
│   ├── agent/skills.py               # Skill 읽기와 도구 범위 검사
│   ├── agent/router.py               # 요청을 Skill·워크플로로 연결
│   ├── agent/results.py              # 결과 저장소(메모리 TTL)와 지도 단계 ACK 기록
│   ├── agent/workflows/              # 시설 집계·지자체별·후속 질문·공원 주변 영역·건물 인허가
│   ├── llm/                         # llama.cpp 실행, E5 임베딩, 모델 게이트웨이 인터페이스
│   ├── retrieval/                   # 지식 카드·지도 카탈로그·DB 검색
│   ├── infrastructure/              # DDL·PostgreSQL 메타데이터 수집
│   ├── tools/                       # 도구 정의·계약, 공원 통계, 자산·BVD 조회
│   └── prompts/map_planner/          # 모델에 전달하는 지도 명령 예시
├── agent-skills/                     # Skill 선언(SKILL.md, manifest.json)
├── knowledge/
│   ├── cards/                       # 감수된 사용법 자료
│   ├── schema/scope.json            # 승인된 스키마 수집 범위
│   └── semantics/domains/           # 업무 용어·조인·집계 정의
├── registry/features.json            # 지도 기능과 허용 인자
├── registry/apps/                   # 앱별 API 도구 선언(자산, BVD)
├── tools/                            # 실행 진입점·작성·검사·평가 명령
├── tests/                            # 자동 테스트와 테스트용 카탈로그
├── evaluation/
│   ├── agent-routing/               # 질문을 알맞은 Skill로 보내는지 평가
│   ├── knowledge-answers/           # 지식 검색·답변 평가
│   ├── map-planner/                 # 지도 실행 계획 평가
│   └── legacy-intent/               # 초기 의도 분류 평가
├── data/archive/v1/                  # 초기 LoRA 자료와 분할 기록
├── docs/                            # 학습 가이드·구조·로드맵·기준선·브라우저 확인
└── .ai-poc/                         # 로컬 실행기·모델·가상환경
```

구체적인 작성 절차는 [지식 카드 안내](knowledge/README.md)와 [도구 정의 형식](registry/SCHEMA.md)을 참고하세요. [평가 자료](evaluation/README.md), [초기 학습 자료](data/README.md), [개발 도구](tools/README.md)는 각각의 안내에서 찾을 수 있습니다. `docs/`는 버전 관리 대상입니다. 모델과 가상환경을 담은 `.ai-poc/`는 Git에서 제외합니다.

## 사전 준비

- Windows PowerShell과 `.ai-poc\llm-venv\Scripts\python.exe` 가상환경을 사용합니다. 가상환경에서 패키지를 설치할 때는 `python -m pip`를 사용합니다.
- `.ai-poc\llama-cpp\b13056-cuda-12.4-x64\llama-server.exe`, `.ai-poc\llm-gguf\Qwen3.5-4B-Q4_K_M.gguf`, `.ai-poc\pretrained\multilingual-e5-small`을 준비합니다. RTX 3060 Ti 8GB를 사용한 로컬 검증 구성은 [GPU 자원 사용](#gpu-자원-사용)을 참고하세요.
- 지도 화면을 함께 실행하려면 같은 작업 공간에 지도 프런트엔드와 Map SDK 소스, Node.js와 pnpm, 기존 플랫폼에 로그인할 수 있는 환경이 필요합니다.
- 서버 시작에 `"reviewed": true`가 설정된 [지식 카드](knowledge/cards/)가 최소 한 장 필요합니다. PostgreSQL 직접 연결과 공원 통계 API는 해당 기능을 확인할 때 설정합니다.

## 실행 명령 (PowerShell)

```powershell
Set-Location D:\dt-cloud\dt-ai-assistant
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
```

### 1. 서버 테스트

```powershell
& $py -m unittest discover -s tests -p "test_*.py"
```

### 2. AI Assistant 실행 (터미널 2개)

**터미널 A · Python 서버**

아래는 인증 서비스가 `localhost:8000`에 연결된 경우의 예입니다. 사용 중인 플랫폼의 `user-context` 주소를 적용하세요. [.env.local을 설정](#환경-변수)했다면 `& $py -m app.main`으로 시작할 수 있습니다.

```powershell
& $py -m app.main --auth-url http://localhost:8000/dt-back-auth/api/get/user-context
```

기존 `tools\serve_map_assistant.py`도 같은 서버를 실행합니다. 모델 로드 후 `Map assistant ready`가 표시되면 준비된 상태입니다.

**터미널 B · 지도 프런트엔드**

```powershell
Set-Location D:\dt-cloud\KSA-MFA\ksa-platform-front-map
$env:VITE_USE_LOCAL_SDK = "true"
pnpm dev
```

`http://localhost:5000`에서 로그인한 뒤 **Time Control → AI Assistant**를 엽니다. “메디나 빌딩 보여줘”로 지도 실행을, “일조 분석은 뭘 알려줘?”로 출처가 있는 답변을 확인할 수 있습니다. 채팅은 `/ksa-msa/map-assistant/agent/run`을 먼저 호출하고, 서버가 이 경로를 모르면(404) `/plan`으로 대신 보냅니다. Vite는 허용 목록(`plan`, `inspect`, `suggestions`, `agent/run`, `agent/ack`)의 경로만 Python으로 전달하며, 이 설정을 바꾼 뒤에는 Vite를 다시 시작합니다. Assistant 서버 주소를 바꿨다면 Vite의 `MAP_ASSISTANT_URL`도 맞춥니다. 플랫폼 게이트웨이에는 아직 `map-assistant` 경로가 없어 개발 프록시로만 접근합니다.

## 동작 원리

### 지도 명령과 실행 계획

1. 지도 앱이 사용자 문장과 현재 레이어·배경지도·서비스 목록, 열린 분석 패널 등 화면 상태를 보냅니다.
2. 서버가 로그인 세션을 확인하고 대상 후보와 허용 도구를 좁힙니다. [플래너](app/agent/map_planner.py)가 모델 응답의 단계, 도구 이름, 인자, 대상 키를 검증합니다.
3. 앱이 최신 카탈로그와 권한으로 다시 검증합니다. 두 단계 이상이면 미리보기를 보여 준 뒤 사용자가 확인한 계획을 실행합니다.

### 사용법 답변과 DB 질문

- **사용법 질문**은 [지식 카드 검색](app/retrieval/knowledge_retrieval.py)에서 문자열과 E5 점수로 감수된 카드를 찾습니다. 서버는 모델이 인용한 카드 ID와 답변에 사용한 숫자 등을 확인합니다.
- **DB 항목 질문**은 [스키마 검색](app/retrieval/schema_knowledge.py)을 통해 테이블·컬럼과 [시멘틱 정의](knowledge/semantics/domains/)를 찾습니다. 예를 들어 `planned_park`가 계획 공원 여부라는 컬럼 설명과, 계획 공원을 도시 합계에 포함한다는 집계 기준을 함께 설명할 수 있습니다.
- **공원 수량 질문**은 설정된 [통계 조회 도구](app/tools/park_statistics.py)로 처리합니다. 해당 도시의 조회 권한을 확인하고 자산 분석 API가 반환한 그룹별 건수를 합산합니다.

### Agent 실행과 Skill (`/agent/run`)

`/agent/run`은 `/plan`과 같은 요청 본문에 선택 항목 `conversationId`와 `mapContext`(`revision`, `previousResultId`)를 더한 입구입니다. `/plan`은 그대로 유지됩니다. 요청은 먼저 라우터가 의도를 판별한 뒤 하나의 Skill에 연결됩니다.

| Skill | 맡는 일 | 쓸 수 있는 도구 |
| --- | --- | --- |
| `map-control` | 기존 지도 명령 계획 | 지도 UI 단계(`ui`) |
| `platform-guide` | 사용법 답변, API 안내 | `search_document` |
| `data-info` | DB 항목 설명, 공원 수량 | `search_semantic_definition`, `park_statistics` |
| `asset-analysis` | 시설 집계, 지자체별 집계, 후속 질문, 공원 주변 영역 | `aggregate_assets`, `query_assets`, `search_parks`, `park_buffer`, `service.open`, `asset.selectCity`, `asset.setFacilityType`, `map.showGeoJson` |
| `building-violation` | 건물 인허가 현황, NCBM 대시보드 열기 | `building_license_status`, `service.open`, `ncbm.selectCity` |

- **한도와 실패**: 한 번의 실행은 단계 6개, 도구 호출 4개, 30초를 넘을 수 없고, Skill의 `manifest.json`에 더 작은 `limits`가 있으면 그 값을 씁니다(자산 분석 11초, 나머지 8초). 남은 시간은 도구에 전달됩니다. 실패는 HTTP 상태와 `{error, failedStep, recoverable, executed, status:"FAILED", trace}`로 반환합니다(`invalid_input` 400, `forbidden` 403, `invalid_reply` 502, `unavailable`·`limit_exceeded` 503, `timeout` 504).
- **권한 확인**: 서버 도구는 실행기의 관문 한곳을 지납니다. Skill이 선언하지 않은 도구와 세션이 볼 수 없는 도시의 데이터는 요청을 보내기 전에 거부합니다.
- **trace**: 단계 이름과 걸린 시간만 담습니다. 사용자 문장과 해석 결과는 담지 않습니다.
- **결과 저장소**: 집계 표는 `resultId`로 서버 메모리에 30분간 보관합니다(전체 200개, 사용자당 20개, 64KB 이하). 사용자와 도시에 묶여 있어 다른 사용자는 읽을 수 없고, 서버를 다시 시작하면 사라집니다.
- **지도 단계와 ACK**: 서버는 `actions`로 지도 단계를 돌려주며 "준비했습니다"라고만 말합니다. 브라우저가 실행한 뒤 `/agent/ack`로 `ok`·`failed`·`cancelled`를 알립니다. 기록은 10분간 유지되고 같은 단계의 중복 ACK는 409입니다. 채팅은 서버가 보고를 수락한 뒤에만 완료로 표시합니다. 응답이 없으면 보고만 한 번 더 보내고, 그래도 확인되지 않으면 완료 확인을 받지 못했다고 알립니다.
- **서버가 만드는 지도 단계**: `map.showGeoJson`과 `ncbm.selectCity`는 `registry/features.json`의 기능이 아니라 서버가 직접 만드는 단계입니다. 모델 플래너는 이 단계를 고를 수 없습니다.

### 시설 집계와 공원 주변 영역

- **시설 유형별 집계**: 사용자의 세션으로 `GET /api/asset/statistics`를 호출해 유형별 건수를 합산합니다. 도시를 한 곳만 지정해야 하며, 합계에는 계획 공원이 포함될 수 있고 고유 시설 수와 다를 수 있다는 안내가 함께 표시됩니다.
- **공원 주변 영역**: 도시의 공원 이름을 `POST /api/asset/list`에서 찾아 정확히 한 곳이면 `GET /api/asset/buffer`의 폴리곤을 지도에 그립니다. 반경은 자산 서비스가 공원 분류별로 정해 두며(800m, 분류 4는 300m) 요청으로 바꿀 수 없습니다. 목록은 도시별로 `unqId`·이름·분류만 30분간 메모리에 둡니다.
- **지금의 한계**: 이름 검색은 아랍어 이름만 대상입니다. 메디나 공원 2,459곳 중 이름이 있는 곳은 176곳(7%)이고 같은 이름이 여러 곳인 경우도 있어, 이름이 없거나 겹치면 안내만 합니다. 반경 지정, 반경 안 시설 수 같은 분석은 자산 서비스에 해당 API가 없어 지원하지 않습니다.
- **지도 그리기**: 프런트의 Map SDK `geoJsonManager`가 Polygon/MultiPolygon만 고정 스타일로 그립니다. 새 요청은 이전 결과를 교체합니다.

### AI Assistant 추천 질문과 관리 화면

첫 화면에 제안된 질문을 누르면 입력창에 채워집니다. 스키마와 사용자 메뉴 권한이 맞으면 공원·시설의 위치나 분포 질문에 자산 분석을, 건물 주변 일조 질문에 일조 분석을 추천합니다. 추천 버튼에 초점이 있을 때 Enter·Space로 열고 Esc로 입력창에 돌아갑니다.

승인 관리자는 **AI Assistant → 관리**에서 활성 소스, 수집 시각, 스키마 버전, ERD, 추천 질문, 시멘틱 정의를 볼 수 있습니다. “메카에 공원이 몇 개 있어?”의 **SQL 생성**은 기존 매퍼에 근거한 공원 집계 SQL과 `$1`에 전달할 도시 코드를 보여줍니다. 실제 채팅 수치는 기존 자산 분석 API를 사용합니다.

맨 위의 **답변 가능 기능**은 기능별로 빠진 설정이나 권한을 알려 줍니다. **최근 실행**에서는 실패한 단계와 오류를, **검색 미리보기**에서는 스키마 질문의 답변 근거를 확인합니다. 질문과 답변 내용은 기록하지 않습니다.

**Text-to-SQL 미리보기**는 데이터 소스 바로 아래에 있습니다. 스키마가 최신 상태이고 공원 집계 지표, 매퍼, 조인을 검증했을 때 SQL 생성이 활성화됩니다. 검증이 끝나지 않으면 같은 위치에 제한 사유가 표시됩니다. PostgreSQL에서 컬럼 이름을 큰따옴표로 감싸면 대소문자를 구분하므로 `"DISTRICTBALADI"`와 `districtbaladi`는 서로 다른 이름입니다.

## API 엔드포인트

| 메서드와 경로 | 용도 | 접근 조건 |
| --- | --- | --- |
| `GET /health` | 서버 상태를 반환합니다. PostgreSQL 모드에서는 수집 상태와 테이블 수도 포함합니다. | 로컬 서버 상태 확인 |
| `POST /plan` | 지도 실행 계획, 사용법 답변, DB 설명 또는 설정된 공원 통계를 반환합니다. | 유효한 플랫폼 세션 |
| `POST /agent/run` | `/plan`의 요청에 `conversationId`·`mapContext`를 더한 입구입니다. 기존 답변은 `{runId, status, skill, result, actions, warnings, trace}`로 감싸고, 집계·공원 주변 영역은 `answer`·`table`·`chart`·`resultId`·`actions`를 평평하게 반환합니다. | 유효한 플랫폼 세션 |
| `POST /agent/ack` | 지도 단계의 실행 결과 `{runId, actionId, status}`를 기록합니다. | 유효한 플랫폼 세션(요청한 본인) |
| `POST /suggestions` | 사용자의 도시 범위와 활성 카탈로그에 맞는 데이터 질문을 반환합니다. 요청 본문은 `{}`입니다. | 유효한 플랫폼 세션 |
| `POST /inspect` | 관리 화면에 필요한 ERD·시멘틱 정의·추천·SQL 미리보기를 반환합니다. `question`으로 미리보기, PostgreSQL 모드의 `refresh`로 재수집을 요청합니다. `diagnostics`에는 기능 상태, 카드 검수, 최근 실행, 검색 미리보기가 들어 있습니다. | 승인 관리자 세션 |
| `POST /admin/knowledge/*` | 승인된 관리자가 업무 정의 초안을 조회·수정·검사·승인·반려합니다. [구조](docs/architecture.md#업무-정의의-관리자-검토) |

지도 앱은 POST 경로를 `/ksa-msa/map-assistant/` 접두사로 호출합니다. 입력과 응답은 [HTTP 처리 코드](app/api/routes.py)에 정의되어 있습니다. `/agent/run`과 `/agent/ack`는 서버가 Agent 구성(Skill 등록, 라우터)과 함께 시작될 때만 열립니다.

## DB 스키마와 시멘틱 레이어

| 자료 | 수집하거나 정의하는 내용 | 쓰이는 곳 |
| --- | --- | --- |
| 개발 DDL 또는 PostgreSQL 카탈로그 | 테이블·뷰와 컬럼, 자료형, 코멘트, 기본 키, 외래 키, 유일 제약 | DB 항목 설명과 ERD |
| [수집 범위](knowledge/schema/scope.json) | 설명을 허용할 테이블과 도메인 이름 | 연결별 카탈로그 생성 |
| [시멘틱 정의](knowledge/semantics/domains/) | 업무 별칭, 정리한 필드 설명, 조인과 집계 기준 | 시멘틱 설명과 추천 질문 |
| 기존 자산 분석 API | 사용자가 조회할 수 있는 도시의 시설 통계, 공원 목록, 공원 주변 영역 | 공원 수량, 시설 집계, 공원 주변 영역 |

### PostgreSQL 연결로 스키마 수집하기

기본 모드는 [플랫폼 개발 DDL](../KSA-MSA/ksa-platform-db/schema/dev/platform.sql)을 읽습니다. 다른 DDL은 `--schema-ddl`로 지정하고, `& $py tools\schema_catalog.py`로 수집 결과를 확인할 수 있습니다.

PostgreSQL 모드는 저장소 루트의 `.env.local`에 인증 주소, 연결 ID, 읽기 전용 DB 연결 정보를 설정한 뒤 실행합니다. 초기 설정 파일이 필요하면 [설정 양식](.env.example)을 참고하세요.

```powershell
& $py -m pip install -r tools\requirements-postgres.txt
& $py -m app.main
```

수집 계정에는 대상 스키마의 `USAGE`와 대상 테이블·뷰의 `SELECT` 권한이 필요합니다. Python 수집기는 읽기 전용 트랜잭션으로 시스템 카탈로그를 조회합니다. 다른 DB의 허용 목록은 `--schema-scope`로 지정합니다.

기본 갱신 간격은 60초입니다. 관리 화면의 **스키마 다시 수집**을 누르면 즉시 갱신을 요청합니다. 수집에 실패하면 관리 화면은 상태와 마지막 검증본을 표시하고, 새로운 스키마 답변과 데이터 추천은 수집이 회복될 때까지 보류됩니다.

### 앱 API 연결하기

자산 분석과 BVD의 데이터를 읽으려면 플랫폼 주소 하나를 설정합니다. 앱마다 주소를 따로 적지 않습니다.

```dotenv
MAP_ASSISTANT_PLATFORM_URL=http://127.0.0.1:5100
```

- 앱별 경로와 도구는 [`registry/apps/`](registry/apps/)의 선언 파일에 있습니다. 서버는 `플랫폼 주소 + basePath + path`로 API를 호출합니다. 선언이 잘못되면 이유를 알리고 시작하지 않습니다.
- 주소에는 프로토콜, 호스트, 포트만 적습니다. 로그인 쿠키를 전달하므로 인증 서버와 출처가 같아야 합니다. 둘 다 `localhost`나 `127.0.0.1`이면 포트는 달라도 됩니다.
- **Windows에서는 `localhost`보다 `127.0.0.1`을 권장합니다.** 로컬 compose는 IPv4만 열어 두어, `localhost`로 적으면 IPv6 연결을 먼저 시도하느라 요청마다 약 2초가 늦어집니다.
- 특정 앱만 끄려면 `MAP_ASSISTANT_DISABLED_APPS=bvd`처럼 선언의 앱 이름을 쉼표로 적습니다.

### 자산 통계 연결하기

공원 통계, 시설 집계, 후속 질문, 공원 주변 영역은 [플랫폼 주소](#앱-api-연결하기)를 설정해야 동작합니다. 시작 로그의 `App asset` 줄이 `on`이면 연결된 상태입니다.

- PostgreSQL 모드에서는 `MAP_ASSISTANT_ASSET_STATS_SOURCE_ID`를 활성 연결 ID와 같게 설정합니다.
- 관리자가 아닌 사용자는 자산 분석 메뉴의 읽기 권한이 있어야 조회할 수 있습니다. 메뉴는 `ksa_menu.remote_path`로 찾으며, 선언 파일의 `menuPath`에 있습니다(자산 `asset`, 인허가 `ncbm`). 환경마다 다르면 `MAP_ASSISTANT_ASSET_MENU_PATH`로 바꿉니다. 빈 값으로 두면 선언의 값을 씁니다. `remoteEntry.js`로 끝나는 `ksa_service.remote_url`과는 다른 값입니다.

### 건물 인허가 통계 연결하기

건물 인허가 현황은 [플랫폼 주소](#앱-api-연결하기)를 설정해야 동작합니다. 시작 로그의 `App bvd` 줄이 `on`이면 연결된 상태입니다. 설정이 없으면 이 기능만 꺼지고 질문은 기존 경로로 처리됩니다.

- 관리자가 아닌 사용자는 `MAP_ASSISTANT_BVD_MENU_PATH`와 `remotePath`가 일치하는 메뉴의 읽기 권한이 있어야 합니다. 자산 분석 메뉴의 권한과는 별개입니다.
- NCBM 화면을 여는 기능은 지도 앱과 BVD 프런트가 모두 `feature/ai-poc` 브랜치여야 하고, 메뉴 이름에 `NCBM`이 들어 있어야 합니다.

### 선언만으로 조회 기능 추가하기

도시 한 곳의 숫자 몇 개를 읽어 문장과 표로 답하는 기능은 Python을 고치지 않고 추가할 수 있습니다. [`bvd-statistics.json`](registry/apps/bvd-statistics.json)이 예입니다.

1. API가 데이터를 바꾸지 않는지, 화면의 숫자와 같은지 먼저 확인합니다.
2. `registry/apps/<앱>.json`에 도구를 적습니다. 메뉴 권한이 다르면 파일을 따로 만듭니다.
   - `read`: 도시 코드 필드(`city`), 행을 고르는 조건(`where`), 숫자가 JSON 문자열로 들어 있는 필드(`json`)
   - `answer`: 출처, 표 제목, 숫자 필드와 이름, 한국어·영어·아랍어 문장과 주의 문구. 문장의 `{필드 이름}`에 코드가 숫자를 넣습니다. `total`은 숫자들이 서로 겹치지 않을 때만 적습니다.
   - `choice`: 모델에게 보여 줄 설명과 예문. `words`는 질문에 반드시 있어야 하는 주제어(필수), `refuse`는 있으면 답하지 않을 말입니다.
3. `agent-skills/<스킬>/manifest.json`의 `allowedTools`에 도구 이름을 넣습니다.
4. `tests/`에 실제 응답 모양의 테스트를 추가하고, [도구 선택 정확도](tools/evaluation/tool_choice.py)와 [기준선](docs/baseline.md)을 다시 잽니다. `answer`를 선언한 도구는 주제어가 있는 질문에만 모델에게 보이므로 나머지 질문의 프롬프트는 바뀌지 않습니다.

행이 하나로 정해지지 않거나, 순위처럼 계산이 필요하거나, 지도에 표시해야 하는 기능은 아직 Python이 필요합니다.

## 환경 변수

서버 설정 적용 순서는 **명령줄 인자 → 프로세스 환경 변수 → `.env.local` → 기본값**입니다. DDL과 PostgreSQL은 두 소스 중 하나를 선택하며, 프로세스에 소스 선택 변수를 설정하면 파일의 소스 선택보다 우선합니다. `.env.local`은 `KEY=VALUE`를 한 줄씩 적고, 주석은 별도의 `#` 줄에 둡니다. 값 전체를 따옴표로 감쌀 수 있습니다. 서버는 시작 시 파일을 읽습니다.

| 이름 | 용도 | 기본값 |
| --- | --- | --- |
| `MAP_ASSISTANT_AUTH_URL` | 플랫폼 인증 서비스의 `user-context` 주소 | 시작 시 필요 |
| `MAP_ASSISTANT_HOST` | Python 서버가 수신할 주소 | `127.0.0.1` |
| `MAP_ASSISTANT_PORT` | Python 서버 포트 | `8012` |
| `MAP_ASSISTANT_SCHEMA_DDL` | 별도 개발 DDL 파일 경로 | 플랫폼 개발 DDL |
| `MAP_ASSISTANT_SCHEMA_POSTGRES` | PostgreSQL 모드를 선택하는 연결 ID | 설정 시 사용 |
| `MAP_ASSISTANT_POSTGRES_DSN` | PostgreSQL 읽기 전용 계정의 접속 정보 | PostgreSQL 모드에서 필요 |
| `MAP_ASSISTANT_SCHEMA_SCOPE` | PostgreSQL 모드의 사용자 지정 허용 범위 | `knowledge/schema/scope.json` |
| `MAP_ASSISTANT_SCHEMA_REFRESH_SECONDS` | PostgreSQL 스키마 갱신 간격 | `60` |
| `MAP_ASSISTANT_PLATFORM_URL` | 자산·BVD API를 제공하는 플랫폼 주소 | 설정 시 사용 |
| `MAP_ASSISTANT_DISABLED_APPS` | 끌 앱 이름(쉼표로 구분) | 없음 |
| `MAP_ASSISTANT_TOOL_CHOICE` | 정규식이 놓친 질문에 모델이 도구를 고르는 기능(`on`, `off`) | `on` |
| `MAP_ASSISTANT_MODEL` | 로컬 모델. `A`는 Qwen3.5-4B, `B`는 gemma-4-E4B. 바꾸면 [기준선](docs/baseline.md)과 도구 선택을 다시 재야 합니다 | `A` |
| `MAP_ASSISTANT_ASSET_STATS_SOURCE_ID` | 통계 API와 짝이 되는 PostgreSQL 연결 ID | PostgreSQL 모드에서 통계를 쓸 때 필요 |
| `MAP_ASSISTANT_ASSET_MENU_PATH` | 일반 사용자의 자산 분석 메뉴 `remotePath` | 선언의 `asset` |
| `MAP_ASSISTANT_BVD_MENU_PATH` | 일반 사용자의 NCBM 메뉴 `remotePath` | 선언의 `ncbm` |
| `MAP_ASSISTANT_URL` | 지도 Vite 프록시가 사용할 Assistant 주소 | `http://127.0.0.1:8012` |
| `VITE_USE_LOCAL_SDK` | 지도 앱에서 작업 트리의 Map SDK 사용 | 로컬 SDK 개발 시 `true` 지정 |

## GPU 자원 사용

현재 구성은 단일 NVIDIA GPU에서 Qwen3.5-4B의 Q4_K_M GGUF를 CUDA용 llama.cpp로 실행합니다. 로컬 검증 장비는 RTX 3060 Ti 8GB였으며, 실행기의 컨텍스트 크기는 4,096 토큰입니다. 지도 카탈로그와 지식 카드의 E5 임베딩은 CPU에서 계산합니다. [모델 실행 설정](app/llm/llama_server.py) · [E5 실행 코드](app/llm/embeddings.py)

## 로컬 운영과 문제 해결

```powershell
Invoke-RestMethod http://127.0.0.1:8012/health
Get-NetTCPConnection -LocalPort 8012 -State Listen -ErrorAction SilentlyContinue |
    Select-Object OwningProcess
```

서버 코드나 `.env.local`을 바꾼 뒤에는 기존 서버를 `Ctrl+C`로 종료하고 다시 시작합니다. 포트 8012에 남은 프로세스가 있으면 PID를 확인한 뒤, 이전 Assistant 인스턴스를 종료하거나 `--port 8013`으로 실행하고 Vite의 프록시 주소를 맞춥니다.

| 증상 | 확인할 항목 |
| --- | --- |
| PowerShell에서 `& $py` 실행이 실패함 | 프로젝트 루트와 `$py` 값을 확인합니다. Git Bash에서는 `./.ai-poc/llm-venv/Scripts/python.exe -m app.main` 형태를 사용합니다. |
| 채팅이 서버에 연결할 수 없다고 표시함 | `/health`, Python 서버 포트, Vite의 `MAP_ASSISTANT_URL`을 확인합니다. |
| `401 unauthorized` | 로그인 상태, 인증 API 주소, Vite가 현재 세션을 전달하는지 확인합니다. |
| `400 invalid_input` 또는 수정 전 동작이 보임 | 브라우저 개발자 도구에서 요청·응답을 확인하고 이전 Assistant 프로세스가 포트를 사용 중인지 확인합니다. |
| `503 busy` | 서버는 추론 요청을 한 번에 하나 처리합니다. 잠시 후 다시 보냅니다. |
| 집계 요청에 "어느 도시를 선택할까요?"가 반복됨 | 기존 planner로 넘어간 것입니다. `/agent/run` 응답의 `skill`이 `map-control`인지 확인합니다. |
| `/agent/run`이 `503 unavailable`로 실패함(집계·공원 주변 영역·건물 인허가) | 자산 또는 BVD 백엔드가 떠 있는지, DB 연결이 정상인지(`/actuator/health`), 플랫폼 주소와 메뉴 경로 설정을 확인합니다. |
| `/agent/run`이 `504 timeout`으로 실패함 | 자산 또는 BVD 백엔드가 제때 응답하지 않은 것입니다. 통계와 주변 영역은 3초, 건물 인허가는 5초, 공원 목록은 11초까지 기다립니다. |
| 공원 주변 영역에서 "일치하는 공원이 없다"거나 "여러 곳"이라고 함 | 공원 이름은 아랍어만 검색하며 이름이 있는 공원은 일부입니다. 이름을 더 구체적으로 입력합니다. |
| ERD 또는 추천 질문이 비어 있음 | 활성 데이터 소스, `/health`의 스키마 상태, DB 권한, 허용 목록과 재수집 결과를 확인합니다. |
| CUDA 오류 또는 GPU 메모리 부족 | CUDA용 llama.cpp 실행 파일과 드라이버, 다른 프로세스의 GPU 메모리 사용량을 확인합니다. |

## 주요 설계 결정

각 결정의 이유와 감수하는 점은 [구조와 설계 이유](docs/architecture.md#왜-이렇게-만들었나)에 있습니다.

- **서버가 계획하고 지도 앱이 실행합니다.** 도구 인자와 후보 키, 로그인 상태, 현재 화면 상태를 확인한 뒤 플랫폼의 기존 동작을 호출합니다.
- **답변의 근거와 업무 기준을 따로 관리합니다.** 사용법은 감수 카드, DB 구조는 수집된 메타데이터, 업무 용어와 집계 기준은 시멘틱 정의에 둡니다.
- **스키마 수집과 실제 데이터 조회의 권한을 각각 확인합니다.** 통계는 기존 자산 API를 사용하고, 관리 화면에는 범위가 정해진 공원 집계 SQL 미리보기를 제공합니다.
- **Skill이 선언한 도구만 쓸 수 있습니다.** 선언 밖의 도구나 단계는 `forbidden`으로 막고, 집계·공원 주변 영역은 모델 없이 정해진 코드가 처리합니다. 숫자와 좌표는 자산 분석 API 응답에서만 나옵니다.
- **서버는 지도 단계를 "준비했다"고만 말합니다.** 실제 실행 결과는 브라우저의 ACK로만 확인하고, 화면도 서버가 ACK를 수락해야 완료로 표시합니다.
- **자유 형식 SQL은 쓰지 않습니다.** 지자체별 집계처럼 승인된 템플릿만 허용하며, 템플릿 밖의 파라미터는 거부합니다.
- **서버는 입력 문장과 해석 결과를 저장하지 않습니다.** 개발 검증은 [테스트](tests/)와 [평가 자료](evaluation/README.md)로 재현합니다. 초기 LoRA·hybrid 비교는 [과거 실험 안내](tools/README.md#과거-실험-재현)에 있습니다.
- 프로젝트 이름은 `dt-ai-assistant`, 지도 화면의 메뉴 이름은 **AI Assistant**입니다. 결정과 작업 상태는 [SESSION.md](SESSION.md)에서 확인할 수 있습니다.

## 기술 스택

| 영역 | 기술 |
| --- | --- |
| 지도 화면 | React, TypeScript, Vite, pnpm, KSA Map SDK |
| Assistant 서버 | Python 표준 라이브러리 `http.server`, JSON HTTP API, Skill·도구 계약 기반 Agent 실행기 |
| 로컬 추론 | llama.cpp, NVIDIA CUDA, Qwen3.5-4B Q4_K_M GGUF |
| 검색 | multilingual-e5-small, PyTorch, Transformers, 문자열 유사도 |
| 플랫폼 데이터 | PostgreSQL 카탈로그 또는 개발 DDL, Psycopg 3, 기존 인증·자산 분석 API |
| 테스트·평가 | Python `unittest`, JSONL 개발·회귀 데이터와 잠금 매니페스트 |
