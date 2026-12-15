# dt-ai-assistant

KSA 디지털 트윈 지도에서 사용법을 물어보고 자연어로 기능을 실행하는 **로컬 AI Assistant PoC**다. Python 서버가 `llama.cpp`로 Qwen3.5-4B를 실행하고, 실제 지도 조작은 Map SDK가 맡는다.

## 메시지 한 건이 처리되는 순서

지도 앱은 사용자 문장, 현재 이용할 수 있는 레이어·배경지도·분석 메뉴 목록, 열린 패널 같은 화면 상태를 `/plan`에 보낸다. 서버는 로그인 세션을 확인한 뒤 문장을 처리한다.

| 입력 예시 | 서버가 하는 일 | 지도 앱이 하는 일 |
| --- | --- | --- |
| “메디나 빌딩 보여줘” | 레이어 후보를 좁혀 `layer.show` 계획을 만들고, 도구 이름과 인자, 레이어 키를 검증한다. | 현재 세션과 카탈로그를 다시 확인하고 레이어를 표시한다. 여러 단계면 미리보기를 보여 준다. |
| “일조 분석은 뭘 보여줘?” | 감수된 지식 카드에서 근거를 찾아 짧은 설명과 출처를 만든다. | 답과 출처를 표시한다. 해당 분석 메뉴를 이용할 수 있으면 사용자가 누를 수 있는 열기 버튼도 표시한다. |
| “공원 데이터에는 어떤 항목이 있어?” | 공원 메타데이터를 검색해 항목의 의미와 확인할 수 있는 범위를 설명한다. 공원 통계 용어의 정의도 검색한다. | 답과 출처를 표시한다. |

첫 실행은 아래 PowerShell 안내를 따른다. 처음 보는 사람에게는 [프로젝트와 아키텍처](docs/map-assistant-architecture.html), 구현과 공부를 병행할 때는 [개발자 학습 가이드](docs/llm-agent-concepts.html)에서 시작한다.

지도 사용법은 E-25 지식 RAG가 답한다. E-26은 플랫폼 개발 DDL에서 공원 정보를 수집하고 공원 데이터의 항목과 집계 단위를 설명한다. E-26.5를 설정하면 메카·메디나의 도시별 공원 통계 건수를 기존 자산 분석 API에서 조회한다. [E-26 구현 계획과 단계별 학습 내용](docs/schema-rag-semantic-layer-plan.md)

## 폴더 구조

```text
dt-ai-assistant/
├── app/                  Python 서버의 실행 코드
│   ├── main.py           설정 로딩과 서버 시작
│   ├── api/              /plan, /suggestions, /inspect와 로그인 검증
│   ├── agent/            질문 분기, 답변 생성, 지도 명령 계획
│   ├── llm/              llama.cpp 연결과 E5 임베딩
│   ├── retrieval/        지식 카드·지도 레이어·DB 스키마 검색
│   ├── infrastructure/   PostgreSQL·DDL 메타데이터 수집과 갱신
│   ├── tools/            지도 도구 인자 검증과 공원 통계 API
│   └── prompts/          지도 플래너의 지시문·응답 형식·예시
├── knowledge/            답변 근거가 되는 카드·DB 범위·시멘틱 정의
├── registry/             지원하는 지도 기능·인자 정의
├── tools/                실행 진입점, 데이터 작성·검사·평가 CLI
├── tests/                자동 테스트와 가상 카탈로그
├── evaluation/           지식 답변·지도 플래너·이전 의도 분류 평가 자료
├── data/archive/v1/      초기 LoRA 학습 자료와 분할 기록
└── docs/                 아키텍처·학습 안내와 작업 계획
```

## 어떤 파일을 열면 되는가

| 하고 싶은 일 | 파일과 폴더 |
| --- | --- |
| 서버 시작과 HTTP 처리 확인 | [서버 시작](app/main.py), [HTTP 경로와 인증](app/api/routes.py) |
| 명령의 대상 검색, 실행 계획, 인자 검증 확인 | [지도 플래너](app/agent/map_planner.py), [도구 레지스트리](registry/features.json), [레지스트리 스키마](registry/SCHEMA.md) |
| 사용법이나 분석 설명 수정 | [지식 카드](knowledge/cards/), [카드 작성 안내](knowledge/README.md), [질문 분기·답변](app/agent/knowledge_answer.py), [카드 검색](app/retrieval/knowledge_retrieval.py) |
| 공원 데이터 항목이나 집계 설명 수정 | [공원 도메인 정의](knowledge/semantics/domains/asset-park.json), [수집 범위](knowledge/schema/scope.json), [정의 검증](app/retrieval/semantic_layer.py), [스키마 검색](app/retrieval/schema_knowledge.py) |
| DDL 코멘트에서 도메인 초안 작성 | [초안 생성기](tools/authoring/semantic_draft.py), [번역 사전](tools/authoring/translations/) |
| 레이어·메뉴 목록과 지도 실행기 확인 | [지도 앱의 AssistantChat](../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/) |
| 지식 답변·지도 명령을 검증하거나 이전 결과 찾기 | [평가 자료](evaluation/README.md), [지식 평가 스크립트](tools/evaluation/), [도구 안내](tools/README.md) |
| 초기 LoRA 모델의 학습 자료 찾기 | [초기 학습 자료](data/README.md) |
| 현재 작업 순서와 이전 결정 확인 | [작업 기록](SESSION.md), [작업 계획](docs/plans.md). 완료된 전환·기능 조사 문서는 `docs/history/`에서 찾는다. |

`.ai-poc/`에는 가상환경, 로컬 모델과 실행 파일이 있다. 이 폴더와 `docs/`는 현재 Git 제외 대상이다. 새로 복제한 저장소에서도 이 README와 데이터·도구 안내를 읽을 수 있다.

## 실행 명령 (PowerShell)

서버와 Python 도구는 아래 위치에서 실행한다. 새 PowerShell 창에서는 `$py` 변수를 다시 설정한다. 가상환경 패키지를 다룰 때는 `& $py -m pip`를 사용한다.

```powershell
cd D:\dt-cloud\dt-ai-assistant
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
```

### 1. 서버 테스트
```powershell
& $py -m unittest discover -s tests -p "test_*.py"
```
`Ran … tests … OK`가 나오면 정상이다.

### 2. AI Assistant 실행 (터미널 2개)

**터미널 A: 추론 서버**
기존 서버를 종료하고, 로컬 `.ai-poc\llama-cpp\b13056-cuda-12.4-x64\llama-server.exe`와 `.ai-poc\llm-gguf\Qwen3.5-4B-Q4_K_M.gguf`가 있는 환경에서 실행한다. `--auth-url`에는 지도 앱이 사용하는 인증 게이트웨이의 `user-context` 주소를 지정한다.

```powershell
& $py -m app.main --auth-url http://localhost:8000/dt-back-auth/api/get/user-context
```

기존 `tools\serve_map_assistant.py`도 같은 서버를 시작한다.

`Map assistant ready at http://127.0.0.1:8012 (planner + knowledge)`가 보이면 준비된 것이다. 모델 로드에는 수십 초 걸릴 수 있다. 별도 터미널에서 `Invoke-RestMethod http://127.0.0.1:8012/health`로 상태를 확인한다. 서버는 `Ctrl+C`로 종료한다.

서버는 기본으로 지도 명령을 계획하고 감수 카드에 근거해 사용법 질문에 답한다. 시작하려면 `knowledge/cards/`에 JSON 머리글의 `"reviewed": true`가 설정된 카드가 한 장 이상 있어야 한다.

**서버 코드를 수정하면 반드시 재시작한다.** 서버는 시작할 때 코드를 한 번만 읽는다. 옛 서버가 포트 8012를 계속 잡고 있으면(Windows는 같은 포트에 둘이 붙을 수 있다) 새 서버를 띄워도 요청이 옛 서버로 가서 옛 동작이 나온다. 재시작 전에 확인한다.

```powershell
Get-NetTCPConnection -LocalPort 8012 -State Listen -ErrorAction SilentlyContinue | Select-Object OwningProcess
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Select-Object ProcessId, CreationDate, CommandLine
```

서버를 끈 상태에서는 아무것도 출력되지 않는 것이 정상이다. 새 서버를 띄운 뒤에는 `serve_map_assistant.py`를 실행하는 프로세스가 하나(부모와 자식 쌍)만 보여야 한다. 더 오래된 프로세스가 보이면 종료하고(`Stop-Process -Id <번호>`) 다시 띄운다.

**터미널 B: 지도 프론트**

지도 앱은 `/plan`을 호출한다. 작업 트리의 Map SDK로 개발할 때 `VITE_USE_LOCAL_SDK=true`를 설정한다.

```powershell
cd D:\dt-cloud\KSA-MFA\ksa-platform-front-map
$env:VITE_USE_LOCAL_SDK = "true"
pnpm dev
```

브라우저에서 `http://localhost:5000`에 접속해 로그인한다. Vite는 `/ksa-msa/map-assistant/plan`을 로컬 추론 서버의 `/plan`으로 전달한다. 다른 포트에서 서버를 띄우면 `MAP_ASSISTANT_URL`에 그 주소를 지정한다.

**Time Control → AI Assistant**에서 “타이프 정사영상을 켜고 도로망은 꺼 줘”처럼 현재 레이어 목록에 있는 대상으로 확인한다. 두 단계 이상이면 미리보기에 나온 대상과 동작을 확인한 뒤 실행한다. 레이어 이름은 로그인한 사용자의 카탈로그에 있는 것만 통한다(예: “메디나 빌딩 보여줘”는 `Madinah Buildings`).

| 지도 기능 | 입력 예시 |
| --- | --- |
| 카메라·보기 | “한 단계 확대해 줘”, “2D로 바꾸고 한 단계 축소해 줘” |
| 장소 검색 | “메디나를 찾아서 이동해 줘”. 위치 검색 결과가 여러 개면 먼저 하나를 고른다. |
| 레이어·분할 보기 | “타이프 정사영상의 불투명도를 40%로 바꿔 줘”, “분할 화면 비교를 켜 줘”. 불투명도는 현재 표시 중인 영상 레이어에 적용된다. |
| 시간·그림자 | “지도의 시간을 오후 3시 30분으로 맞추고 그림자를 켜 줘”. 시각은 리야드 기준이다. |
| 지도 도구 | “거리 측정 도구를 열어 줘”, “그리기 도구를 열어 줘”, “스크린샷 설정을 열어 줘”. 점 지정·그리기·다운로드는 열린 도구에서 진행한다. |
| Terrain 분석 | “토공량 분석 열고 기준고 120으로 설정해줘”. 영역은 지도에서 직접 지정한 뒤 “분석 실행해줘”. 영역이 없으면 “영역을 먼저 지정해 주세요” 안내가 나온다. |
| Sunlight 분석 | “일조 분석 열고 내일 10시부터 15시, 격자 5로 설정해줘”. 영역을 그린 뒤 “분석 실행해줘”. |
| Visibility 분석 | “가시권 분석 열고 가시거리 300미터, 수평각 90도로 맞춰줘”, “스카이라인 분석 열고 높이 50미터로 설정해줘”. 관측점은 지도에서 직접 지정한다. |

서비스 문장은 지도 앱이 보내는 서비스 목록에 해당 분석 메뉴가 있어야 통한다. 서비스 이름은 카탈로그 기준이라 화면에서는 `Shadow Analysis`(Sunlight 메뉴)처럼 영어 이름으로 열릴 수 있다. 영역·관측점 지정은 사람이 하고, 어시스턴트는 입력값 설정과 실행만 한다.

설명 경로는 “일조 분석은 뭘 보여줘?”처럼 질문한 뒤 답변 아래 출처를 확인한다. 사용할 수 있는 서비스이면 열기 버튼도 나타날 수 있다.

#### 공원 통계 건수 조회까지 연결하기

Assistant 서버를 시작할 때 기존 인증 서비스와 같은 출처에 있는 자산 통계 API 주소를 `--asset-stats-url`로 지정한다. 일반 구성원으로 검증할 때는 플랫폼 사용자 컨텍스트의 `role.menus`에서 자산 분석 메뉴의 `remotePath`를 확인해 `--asset-menu-path`에 함께 지정한다. 서버는 승인 상태, 실효 도시, 해당 메뉴 읽기 권한을 확인한다. 승인된 관리자는 사용자 컨텍스트의 도시 범위를 따른다.

```powershell
$assetStats = "http://localhost:8000/dtcloud-partner/asset/api/asset/statistics"
& $py -m app.main --auth-url http://localhost:8000/dt-back-auth/api/get/user-context --asset-stats-url $assetStats
```

위 주소는 두 API가 같은 로컬 출처로 연결된 환경의 예다. 해당 환경에서 쓰는 주소를 적용한다. “메디나에 공원이 몇 개야?”처럼 한 도시를 명시하면 계획 공원이 포함된 통계 행의 합계와 조회 시각을 반환한다. 연결 정보가 없으면 수량 조회 안내를 표시한다.

기본 DDL 소스는 공원 메타데이터에 기록한 `KSA-MSA/ksa-platform-db/schema/dev/platform.sql`이다. 플랫폼 DB 저장소가 함께 있으면 서버 시작 시 DDL과 코멘트를 수집해 항목과 복합 키를 검증한다. 다른 개발용 DDL은 `--schema-ddl`로 지정한다. 내부 메타데이터 수집 결과는 `& $py tools\schema_catalog.py`로 확인한다.

#### AI Assistant 추천 질문과 관리 화면

- 공원·시설의 지도 위치나 분포를 확인하려는 질문에는 자산 분석, 건물 주변 일조를 확인하려는 질문에는 일조 분석을 추천한다. 활성 스키마에서 도메인이 확인되고 현재 권한 목록에서 후보가 하나일 때 답변에 **열기** 버튼을 표시한다. 빈 입력창에 초점이 있으면 새 버튼으로 이동한다. Enter 또는 Space로 열고 Esc로 입력창에 돌아갈 수 있다. 앱은 열기 직전에 메뉴 권한을 다시 확인한다.

- 첫 대화 화면에서 거리 측정과 지도 이미지 저장 질문을 선택할 수 있다. 현재 로그인으로 자산 분석 메뉴를 사용할 수 있으면 공원 필터 질문도 표시한다. 질문을 누르면 입력창에 채워지며, 수정하거나 전송할 수 있다.
- 승인된 관리자 계정으로 로컬 지도 앱을 열고 **AI Assistant → 관리**로 이동한다. 추천 문구, 개발 DDL과 대조한 공원 ERD, 집계 정의, 기존 자산 통계 매퍼 SQL을 확인할 수 있다. 관리 정보는 로컬 Python 서버의 `/inspect`에서 관리자 세션을 확인한 후 제공한다.
- Text-to-SQL 미리보기에서 `메카에 공원이 몇 개 있어?` 또는 `메디나에 공원이 몇 개 있어?`를 넣고 **SQL 생성**을 누른다. 서버가 공원 통계 지표와 도시를 찾고, 검증한 매퍼의 그룹별 건수를 합산하는 SQL과 `$1`에 전달할 도시 코드를 보여준다. 이 동작은 미리보기 전용이며 채팅의 실제 통계 조회는 위의 자산 통계 API 설정을 사용한다.

#### PostgreSQL 연결로 스키마 수집하기 (E-35)

개발 DDL 모드는 서버의 기본값이다. 실제 개발 PostgreSQL을 카탈로그 원본으로 사용하려면 로컬 LLM 가상환경에 선택 드라이버를 설치하고, 이 저장소 루트의 `.env.local`을 채운다. 처음 만드는 경우 [`.env.example`](.env.example)을 복사한다.

```powershell
& $py -m pip install -r tools\requirements-postgres.txt
& $py -m app.main
```

- `MAP_ASSISTANT_AUTH_URL`에는 기존 로그인 서비스의 `user-context` 주소를, `MAP_ASSISTANT_SCHEMA_POSTGRES`에는 화면에 표시할 연결 ID(예시 `ksa-dev`)를, `MAP_ASSISTANT_POSTGRES_DSN`에는 읽기 전용 DB의 연결 정보를 적는다. 인증 주소는 기존 실행 인자로 전달해도 된다.
- 설정 적용 순서는 **명령줄 인자 → 프로세스 환경 변수 → `.env.local` → 기본값**이다. 파일은 서버 시작 시 읽으며, 변경 내용을 적용하려면 Python 서버를 다시 시작한다. 각 항목은 `KEY=VALUE`로 한 줄에 적고, 주석은 별도의 `#` 줄에 적는다. 값 전체를 따옴표로 감쌀 수 있으며, 파일 내 변수 치환은 사용하지 않는다. `.env.local`은 Git 제외 대상이다.
- 기본 범위는 [플랫폼의 승인 테이블 목록](knowledge/schema/scope.json)이다. 다른 DB에서는 같은 형식의 범위 파일에 해당 DB의 `스키마.테이블`과 도메인 제목을 적고 `--schema-scope <파일>`을 전달한다. 수집 계정에는 대상 스키마의 `USAGE`와 테이블·뷰의 `SELECT` 권한이 필요하다. 수집은 시스템 카탈로그만 읽는다. [PostgreSQL 제약 카탈로그](https://www.postgresql.org/docs/current/catalog-pg-constraint.html)
- 서버는 기본 60초 간격으로 같은 연결의 스키마를 확인한다. 간격은 `--schema-refresh-seconds`로 조정한다. 연결을 바꿀 때는 서버의 연결 정보, 연결 ID, 수집 범위를 함께 바꾸고 다시 실행한다.
- PostgreSQL 모드의 관리 화면에서 **스키마 다시 수집**을 누르면 바로 재수집한다. 로컬 서버의 `/health` 응답에 수집 상태와 테이블 수가 표시된다.
- **AI Assistant → 관리**에는 활성 소스, 수집 시각, 스키마 버전, 허용된 ERD, 도메인별 시멘틱 정보가 표시된다. 수집 실패 시 마지막 검증본을 표시하고, 새 스키마 답변과 데이터 추천을 일시 중지한다. 채팅의 추천은 현재 카탈로그와 사용자 권한을 사용한다.
- 공원 건수까지 조회하려면 같은 데이터 소스에 연결된 기존 자산 API와 `MAP_ASSISTANT_ASSET_STATS_SOURCE_ID`를 함께 설정한다. 이 값은 `MAP_ASSISTANT_SCHEMA_POSTGRES`와 같아야 한다. 다른 DB의 스키마를 탐색하는 경우 수치 조회용 API 설정은 선택 사항이다.

[구축 단계별 학습 안내](docs/on-prem-data-agent-guide.html)

### 3. 자주 만나는 오류
| 증상 | 원인과 해결 |
| --- | --- |
| `bash: syntax error near unexpected token '&'` | Git Bash에서 PowerShell 명령(`& $py ...`)을 실행했다. PowerShell을 쓰거나 위 안내대로 Bash 형태(`./.ai-poc/llm-venv/Scripts/python.exe ...`)로 바꾼다. |
| `파이프라인 요소의 '&' 뒤에 있는 식이 잘못된 개체를 생성했습니다` | `$py`가 비어 있다. 새 터미널에서 `$py = ".\.ai-poc\llm-venv\Scripts\python.exe"`를 먼저 실행하지 않았다. |
| `.ai-poc\...` 경로를 찾을 수 없다 | 현재 폴더가 프로젝트 루트가 아니다. 위 두 줄(`cd`, `$py`)을 먼저 실행한다. |
| 채팅창에 "서버에 연결할 수 없다" 류의 오류 | 추론 서버가 꺼져 있다. `/health`를 확인하고 터미널 A를 다시 실행한다. |
| 채팅창에 "요청을 처리하지 못했습니다. 같은 요청을 다시 보내 주세요" | 서버가 응답은 했지만 거절했다는 뜻이다(연결 실패는 위 "연결할 수 없다" 문구). 브라우저 F12 → Network → `plan` 요청의 Status와 Response를 본다. `401 unauthorized`는 로그인 또는 `--auth-url`, `400 invalid_input`은 **옛 서버가 8012를 잡고 있는 경우**가 가장 흔하다(위 "서버 코드를 수정하면 반드시 재시작한다" 참고). |
| 로그인했는데 `unauthorized` | 서버는 로그인 세션 쿠키(`JWT-TOKEN`)를 인증 게이트웨이로 검증한다. `--auth-url`이 지도 앱이 쓰는 게이트웨이와 같은지, 게이트웨이가 떠 있는지 확인한다. |
| `busy` (503) | 추론은 한 번에 1건만 처리한다(현재 설계). 잠시 후 다시 보낸다. |
| 플래너 CUDA 오류 또는 GPU 메모리 부족 | 로컬 llama.cpp CUDA 빌드와 모델 실행 환경, 다른 프로세스의 GPU 메모리 사용량을 확인한다. |
| 포트 8012가 이미 사용 중 | `--port 8013`으로 서버를 띄우고 `$env:MAP_ASSISTANT_URL`을 맞춘다. |

### 4. 과거 모델과 평가 기록

초기 Qwen3-0.6B LoRA 모델과 hybrid의 재현 경로는 [도구 안내](tools/README.md)에 정리했다. 지도 앱을 지금의 `/plan` 경로로 옮긴 기록은 [플래너 단일화 기록](docs/history/planner-unification-plan.md)에 있다.

## 이름 규칙
| 대상 | 이름 |
| --- | --- |
| 이 프로젝트(학습·평가·문서) | `dt-ai-assistant` |
| 배포가 결정될 경우의 서빙 서비스(현재 계획 없음) | 소스 `ksa-platform-back-assistant`, 배포 `dt-back-assistant` |
| 화면 메뉴 | AI Assistant |

지도 앱의 API 경로는 `/ksa-msa/map-assistant/plan`이다.
