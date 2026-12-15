# dt-ai-assistant

KSA 디지털 트윈 지도에서 자연어로 지도를 조작하고, 사용법과 데이터에 대해 질문할 수 있는 **로컬 AI Assistant PoC**입니다. Python 서버가 질문의 의도를 파악하고 실행 계획이나 답변을 반환합니다. 지도 조작은 로그인한 사용자의 권한과 현재 화면 상태를 확인한 지도 앱이 수행합니다.

처음이라면 [실행 명령](#실행-명령-powershell)에서 시작하세요. 로컬 작업 폴더에는 [아키텍처 안내](docs/map-assistant-architecture.html), [LLM 에이전트 입문](docs/llm-agent-concepts.html), [DB 연결과 학습 가이드](docs/on-prem-data-agent-guide.html)가 있습니다.

## 주요 기능

| 기능 | 처리 방식 | 질문 예시 |
| --- | --- | --- |
| 자연어 지도 조작 | 현재 레이어·배경지도·도구를 찾아 계획을 만들고, 여러 단계면 실행 전 미리보기를 표시합니다. | “타이프 정사영상을 켜고 도로망은 꺼 줘” |
| 분석 도구 제어 | 권한이 있는 지형·일조·가시권 메뉴를 열고 입력값을 설정합니다. 분석 영역이나 관측점은 지도에서 먼저 지정합니다. | “토공량 분석 열고 기준고를 120으로 설정해 줘” |
| 사용법 질문 | 감수된 카드에서 근거를 찾아 답하고, 답변 아래에 출처를 표시합니다. | “일조 분석은 뭘 보여줘?” |
| DB 스키마 설명 | 허용된 테이블·컬럼·코멘트와 시멘틱 정의를 대조해 데이터 항목과 집계 기준을 설명합니다. | “공원 데이터에는 어떤 항목이 있어?” |
| 공원 통계 조회 | 기존 자산 분석 API에서 조회한 도시별 공원 통계와 조회 시각을 표시합니다. | “메디나에 공원이 몇 개야?” |
| 추천과 관리 화면 | 사용자 권한에 맞는 질문과 서비스를 추천합니다. 승인 관리자는 수집한 스키마, ERD, 시멘틱 정의, 공원 집계 SQL을 확인할 수 있습니다. | “건물 주변 일조를 어디서 확인해?” |

## 아키텍처

```text
브라우저의 DT 지도 앱과 Map SDK
    │ 현재 화면 상태·권한 카탈로그·질문
    ▼
Vite 개발 프록시 (5000) ── JSON ── Python Assistant (8012)
                                     ├─ llama.cpp + Qwen3.5-4B   답변·실행 계획 생성
                                     ├─ 로컬 E5                   카드·레이어 후보 검색
                                     ├─ 지식 카드·시멘틱 정의       답변 근거
                                     ├─ 개발 DDL / PostgreSQL     스키마 메타데이터 수집
                                     ├─ 기존 인증 API              로그인·권한 확인
                                     └─ 기존 자산 분석 API         도시별 공원 통계 조회
```

| 구성요소 | 역할 |
| --- | --- |
| [지도 앱](../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/) | 채팅, 추천 질문, 관리 화면과 실행 미리보기를 표시합니다. Map SDK가 검증된 단계를 실행합니다. |
| [Python 서버](app/main.py) / [HTTP 처리](app/api/routes.py) | 인증과 요청 형식을 확인하고, 답변·계획·관리 정보를 JSON으로 반환합니다. |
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
│   ├── llm/                         # llama.cpp 실행과 E5 임베딩
│   ├── retrieval/                   # 지식 카드·지도 카탈로그·DB 검색
│   ├── infrastructure/              # DDL·PostgreSQL 메타데이터 수집
│   ├── tools/                       # 도구 정의 검증과 공원 통계 조회
│   └── prompts/map_planner/          # 모델에 전달하는 지도 명령 예시
├── knowledge/
│   ├── cards/                       # 감수된 사용법 자료
│   ├── schema/scope.json            # 승인된 스키마 수집 범위
│   └── semantics/domains/           # 업무 용어·조인·집계 정의
├── registry/features.json            # 지도 기능과 허용 인자
├── tools/                            # 실행 진입점·작성·검사·평가 명령
├── tests/                            # 자동 테스트와 테스트용 카탈로그
├── evaluation/
│   ├── knowledge-answers/           # 지식 검색·답변 평가
│   ├── map-planner/                 # 지도 실행 계획 평가
│   └── legacy-intent/               # 초기 의도 분류 평가
├── data/archive/v1/                  # 초기 LoRA 자료와 분할 기록
├── docs/                            # 로컬 아키텍처·학습·작업 문서
└── .ai-poc/                         # 로컬 실행기·모델·가상환경
```

구체적인 작성 절차는 [지식 카드 안내](knowledge/README.md)와 [도구 정의 형식](registry/SCHEMA.md)을 참고하세요. [평가 자료](evaluation/README.md), [초기 학습 자료](data/README.md), [개발 도구](tools/README.md)는 각각의 안내에서 찾을 수 있습니다. `docs/`와 `.ai-poc/`는 Git 제외 대상입니다.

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

`http://localhost:5000`에서 로그인한 뒤 **Time Control → AI Assistant**를 엽니다. “메디나 빌딩 보여줘”로 지도 실행을, “일조 분석은 뭘 보여줘?”로 출처가 있는 답변을 확인할 수 있습니다. Vite는 `/ksa-msa/map-assistant/plan`을 Python의 `/plan`으로 전달합니다. Assistant 서버 주소를 바꿨다면 Vite의 `MAP_ASSISTANT_URL`도 맞춥니다.

## 동작 원리

### 지도 명령과 실행 계획

1. 지도 앱이 사용자 문장과 현재 레이어·배경지도·서비스 목록, 열린 분석 패널 등 화면 상태를 보냅니다.
2. 서버가 로그인 세션을 확인하고 대상 후보와 허용 도구를 좁힙니다. [플래너](app/agent/map_planner.py)가 모델 응답의 단계, 도구 이름, 인자, 대상 키를 검증합니다.
3. 앱이 최신 카탈로그와 권한으로 다시 검증합니다. 두 단계 이상이면 미리보기를 보여 준 뒤 사용자가 확인한 계획을 실행합니다.

### 사용법 답변과 DB 질문

- **사용법 질문**은 [지식 카드 검색](app/retrieval/knowledge_retrieval.py)에서 문자열과 E5 점수로 감수된 카드를 찾습니다. 서버는 모델이 인용한 카드 ID와 답변에 사용한 숫자 등을 확인합니다.
- **DB 항목 질문**은 [스키마 검색](app/retrieval/schema_knowledge.py)을 통해 테이블·컬럼과 [시멘틱 정의](knowledge/semantics/domains/)를 찾습니다. 예를 들어 `planned_park`가 계획 공원 여부라는 컬럼 설명과, 계획 공원을 도시 합계에 포함한다는 집계 기준을 함께 설명할 수 있습니다.
- **공원 수량 질문**은 설정된 [통계 조회 도구](app/tools/park_statistics.py)로 처리합니다. 해당 도시의 조회 권한을 확인하고 자산 분석 API가 반환한 그룹별 건수를 합산합니다.

### AI Assistant 추천 질문과 관리 화면

첫 화면에 제안된 질문을 누르면 입력창에 채워집니다. 스키마와 사용자 메뉴 권한이 맞으면 공원·시설의 위치나 분포 질문에 자산 분석을, 건물 주변 일조 질문에 일조 분석을 추천합니다. 추천 버튼에 초점이 있을 때 Enter·Space로 열고 Esc로 입력창에 돌아갑니다.

승인 관리자는 **AI Assistant → 관리**에서 활성 소스, 수집 시각, 스키마 버전, ERD, 추천 질문, 시멘틱 정의를 볼 수 있습니다. “메카에 공원이 몇 개 있어?”의 **SQL 생성**은 기존 매퍼에 근거한 공원 집계 SQL과 `$1`에 전달할 도시 코드를 보여줍니다. 실제 채팅 수치는 [자산 통계 API 설정](#공원-통계-건수-조회까지-연결하기)을 사용합니다.

## API 엔드포인트

| 메서드와 경로 | 용도 | 접근 조건 |
| --- | --- | --- |
| `GET /health` | 서버 상태를 반환합니다. PostgreSQL 모드에서는 수집 상태와 테이블 수도 포함합니다. | 로컬 서버 상태 확인 |
| `POST /plan` | 지도 실행 계획, 사용법 답변, DB 설명 또는 설정된 공원 통계를 반환합니다. | 유효한 플랫폼 세션 |
| `POST /suggestions` | 사용자의 도시 범위와 활성 카탈로그에 맞는 데이터 질문을 반환합니다. 요청 본문은 `{}`입니다. | 유효한 플랫폼 세션 |
| `POST /inspect` | 관리 화면에 필요한 ERD·시멘틱 정의·추천·SQL 미리보기를 반환합니다. `question`으로 미리보기, PostgreSQL 모드의 `refresh`로 재수집을 요청합니다. | 승인 관리자 세션 |

지도 앱은 POST 세 경로를 `/ksa-msa/map-assistant/` 접두사로 호출합니다. 입력과 응답은 [HTTP 처리 코드](app/api/routes.py)에 정의되어 있습니다.

## DB 스키마와 시멘틱 레이어

| 자료 | 수집하거나 정의하는 내용 | 쓰이는 곳 |
| --- | --- | --- |
| 개발 DDL 또는 PostgreSQL 카탈로그 | 테이블·뷰와 컬럼, 자료형, 코멘트, 기본 키, 외래 키, 유일 제약 | DB 항목 설명과 ERD |
| [수집 범위](knowledge/schema/scope.json) | 설명을 허용할 테이블과 도메인 이름 | 연결별 카탈로그 생성 |
| [시멘틱 정의](knowledge/semantics/domains/) | 업무 별칭, 정리한 필드 설명, 조인과 집계 기준 | 시멘틱 설명과 추천 질문 |
| 기존 자산 분석 API | 사용자가 조회할 수 있는 도시의 공원 통계 | 실제 공원 수량 답변 |

### PostgreSQL 연결로 스키마 수집하기 (E-35)

기본 모드는 [플랫폼 개발 DDL](../KSA-MSA/ksa-platform-db/schema/dev/platform.sql)을 읽습니다. 다른 DDL은 `--schema-ddl`로 지정하고, `& $py tools\schema_catalog.py`로 수집 결과를 확인할 수 있습니다.

PostgreSQL 모드는 저장소 루트의 `.env.local`에 인증 주소, 연결 ID, 읽기 전용 DB 연결 정보를 설정한 뒤 실행합니다. 초기 설정 파일이 필요하면 [설정 양식](.env.example)을 참고하세요.

```powershell
& $py -m pip install -r tools\requirements-postgres.txt
& $py -m app.main
```

수집 계정에는 대상 스키마의 `USAGE`와 대상 테이블·뷰의 `SELECT` 권한이 필요합니다. Python 수집기는 읽기 전용 트랜잭션으로 시스템 카탈로그를 조회합니다. 다른 DB의 허용 목록은 `--schema-scope`로 지정합니다.

기본 갱신 간격은 60초입니다. 관리 화면의 **스키마 다시 수집**을 누르면 즉시 갱신을 요청합니다. 수집에 실패하면 관리 화면은 상태와 마지막 검증본을 표시하고, 새로운 스키마 답변과 데이터 추천은 수집이 회복될 때까지 보류됩니다.

### 공원 통계 건수 조회까지 연결하기

기존 인증 서비스와 동일한 출처에 있는 자산 통계 API를 지정합니다. 일반 구성원으로 확인할 때는 사용자 컨텍스트의 `role.menus`에서 자산 분석 메뉴의 `remotePath`를 확인해 `--asset-menu-path`에 지정합니다.

```powershell
$assetStats = "http://localhost:8000/dtcloud-partner/asset/api/asset/statistics"
& $py -m app.main --auth-url http://localhost:8000/dt-back-auth/api/get/user-context --asset-stats-url $assetStats
```

위 주소는 로컬 게이트웨이 예시입니다. PostgreSQL 모드에서 통계를 읽으려면 `MAP_ASSISTANT_ASSET_STATS_SOURCE_ID`를 `MAP_ASSISTANT_SCHEMA_POSTGRES`와 같은 값으로 설정합니다. 다른 DB 연결에서 스키마만 탐색할 때는 통계 API 설정을 생략할 수 있습니다.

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
| `MAP_ASSISTANT_ASSET_STATS_URL` | 공원 건수를 조회할 자산 통계 API 주소 | 설정 시 사용 |
| `MAP_ASSISTANT_ASSET_STATS_SOURCE_ID` | 통계 API가 사용하는 활성 PostgreSQL 연결 ID | PostgreSQL 모드의 수량 조회에 필요 |
| `MAP_ASSISTANT_ASSET_MENU_PATH` | 일반 구성원의 자산 분석 권한을 확인할 `remotePath` | 일반 구성원 통계 조회 시 제공 |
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
| ERD 또는 추천 질문이 비어 있음 | 활성 데이터 소스, `/health`의 스키마 상태, DB 권한, 허용 목록과 재수집 결과를 확인합니다. |
| CUDA 오류 또는 GPU 메모리 부족 | CUDA용 llama.cpp 실행 파일과 드라이버, 다른 프로세스의 GPU 메모리 사용량을 확인합니다. |

## 주요 설계 결정

- **서버가 계획하고 지도 앱이 실행합니다.** 도구 인자와 후보 키, 로그인 상태, 현재 화면 상태를 확인한 뒤 플랫폼의 기존 동작을 호출합니다.
- **답변의 근거와 업무 기준을 따로 관리합니다.** 사용법은 감수 카드, DB 구조는 수집된 메타데이터, 업무 용어와 집계 기준은 시멘틱 정의에 둡니다.
- **스키마 수집과 실제 데이터 조회의 권한을 각각 확인합니다.** 통계는 기존 자산 API를 사용하고, 관리 화면에는 범위가 정해진 공원 집계 SQL 미리보기를 제공합니다.
- **서버는 입력 문장과 해석 결과를 저장하지 않습니다.** 개발 검증은 [테스트](tests/)와 [평가 자료](evaluation/README.md)로 재현합니다. 초기 LoRA·hybrid 비교는 [과거 실험 안내](tools/README.md#과거-실험-재현)에 있습니다.
- 프로젝트 이름은 `dt-ai-assistant`, 지도 화면의 메뉴 이름은 **AI Assistant**입니다. 결정과 작업 상태는 [SESSION.md](SESSION.md)에서 확인할 수 있습니다.

## 기술 스택

| 영역 | 기술 |
| --- | --- |
| 지도 화면 | React, TypeScript, Vite, pnpm, KSA Map SDK |
| Assistant 서버 | Python 표준 라이브러리 `http.server`, JSON HTTP API |
| 로컬 추론 | llama.cpp, NVIDIA CUDA, Qwen3.5-4B Q4_K_M GGUF |
| 검색 | multilingual-e5-small, PyTorch, Transformers, 문자열 유사도 |
| 플랫폼 데이터 | PostgreSQL 카탈로그 또는 개발 DDL, Psycopg 3, 기존 인증·자산 분석 API |
| 테스트·평가 | Python `unittest`, JSONL 개발·회귀 데이터와 잠금 매니페스트 |
