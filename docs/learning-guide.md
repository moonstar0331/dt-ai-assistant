# 학습 가이드 — AI Platform · Backend Engineer 준비

이 프로젝트의 코드를 교재로 삼아 직무에 필요한 개념을 순서대로 익히는 문서다. 처음 준비하는 사람을 기준으로 쓴다. 단계마다 **무엇인지 → 왜 필요한지 → 코드 위치 → 직접 해 보기 → 스스로 확인할 질문** 순서로 구성했다.

- 서버를 띄우는 방법은 [README](../README.md#실행-명령-powershell), 요청 하나가 지나가는 길은 [구조와 설계 이유](architecture.md), 다음에 만들 것은 [로드맵](roadmap.md)에 있다.
- "직접 해 보기" 중 `🖥 모델 불필요` 표시가 있는 것은 GPU와 로그인 없이 몇 초 안에 실행된다. PowerShell에서 먼저 아래 두 줄을 실행한다.

```powershell
Set-Location D:\dt-cloud\dt-ai-assistant
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
```

## 두 직무가 하는 일

- **AI Backend Engineer**는 모델을 제품 기능으로 만든다. 요청을 받아 모델·검색·도구를 엮고, 틀린 출력을 걸러 내고, 권한을 지킨다.
- **AI Platform Engineer**는 그 기능이 안정적으로 돌아가는 바탕을 만든다. 모델 실행, 자원과 동시성, 평가, 관측, 배포를 맡는다.

회사마다 경계는 다르고 둘은 많이 겹친다. 이 프로젝트에서 경험한 것과 비어 있는 것은 다음과 같다.

| 역량 | 이 프로젝트에서 한 것 | 아직 비어 있는 것 |
| --- | --- | --- |
| 모델 서빙 | 양자화한 4B 모델을 8GB GPU에서 실행, 두 모델의 지연·메모리 비교 | 여러 요청 동시 처리, 서빙 엔진 비교, 장애 시 자동 복구 |
| 백엔드 API | 인증, 입력 검증, 오류 코드, 제한 시간, 기존 API 연동 | 비동기 처리, 스트리밍, 다중 인스턴스 |
| 도구 호출과 Agent | JSON Schema 강제 출력, Skill·도구 계약, 실행 한도, ACK | 남은 시간의 도구 전달, 프로젝트 단위 권한 |
| 검색(RAG) | 문자열과 임베딩 결합 검색, 인용 검증, 스키마 검색 | 대량 문서, 벡터 DB, 재순위 모델 |
| 평가 | 개발셋과 잠긴 평가셋 분리, 사전 등록, 회귀 비교 | Agent 평가셋, 변경마다 자동 실행 |
| 관측과 운영 | 문장 없는 단계별 trace | 지표 수집, 대시보드, 알림, 배포 |

면접이나 이력서에는 왼쪽 칸만 "했다"고 말할 수 있다. 오른쪽 칸은 [로드맵](roadmap.md)에서 채운다.

## 먼저 알아 둘 용어

| 용어 | 뜻 |
| --- | --- |
| LLM | 글을 읽고 다음에 올 글을 예측해 만드는 큰 언어 모델 |
| 가중치 · 추론 | 가중치는 모델이 학습한 숫자 묶음이고, 추론은 그 숫자로 새 입력에 답하는 계산이다 |
| 토큰 | 모델이 글을 읽고 쓰는 단위. 단어보다 작을 수 있다 |
| 컨텍스트 | 모델이 한 번에 볼 수 있는 토큰 수. 여기서는 4,096 |
| 양자화 | 가중치의 정밀도를 낮춰 메모리를 줄이는 방법. `Q4_K_M`은 약 4비트 방식의 하나다 |
| 임베딩 | 문장을 숫자 배열로 바꾼 것. 뜻이 비슷한 문장끼리 값이 가깝다 |
| RAG | 관련 자료를 먼저 찾아 모델 입력에 넣고 답하게 하는 방식 |
| 도구 호출 | 모델이 "어떤 기능을 어떤 값으로 실행할지" 제안하고, 코드가 검증한 뒤 실행하는 방식 |
| Agent | 모델·검색·도구를 여러 단계로 엮어 요청을 처리하는 프로그램 |
| 하네스(harness) | Agent를 감싸 단계 수·시간·권한을 통제하는 실행 틀 |
| P50 · P95 | 요청의 50%, 95%가 그 시간 안에 끝난다는 뜻. P95가 "느린 편인 사용자"의 체감에 가깝다 |
| 회귀 | 전에 되던 것이 변경 뒤에 안 되는 것 |

"스키마"는 세 가지 뜻으로 나온다. **JSON Schema**는 응답 JSON의 모양, **DB 스키마**는 테이블과 컬럼의 구조, **시맨틱 레이어**는 "공원 수를 무엇으로 세는가" 같은 업무 의미다.

## 학습 순서

### 1. 로컬 모델 실행

**무엇인가.** 모델 파일(GGUF)을 `llama.cpp`라는 실행 프로그램이 GPU에 올리고, Python이 HTTP로 호출한다. 모델과 실행 프로그램은 별개다.

**왜 필요한가.** 외부 AI API를 쓰지 않으므로 플랫폼 데이터가 PC 밖으로 나가지 않는다. 대신 GPU 메모리, 컨텍스트 길이, 동시 요청 수를 직접 책임져야 한다. 이것이 플랫폼 엔지니어의 핵심 업무다.

**코드.** [모델 실행](../app/llm/llama_server.py)에서 실행 인자를 읽는다. `-ngl 99`는 계산을 GPU에 맡기는 층 수, `-c`는 컨텍스트, `-np 1`은 동시 처리 1건이다. `temperature 0`과 고정된 `seed`는 같은 입력에 같은 답이 나오게 하려는 설정이다.

**직접 해 보기.** 서버를 띄운 뒤 `nvidia-smi`로 메모리 사용량을 보고, `Invoke-RestMethod http://127.0.0.1:8012/health`로 상태를 확인한다.

**확인 질문.** 컨텍스트를 두 배로 늘리면 GPU 메모리는 왜 늘어날까? 모델 파일보다 실제 사용량이 큰 이유는 무엇일까?

### 2. HTTP API와 인증

**무엇인가.** 지도 앱이 질문과 화면 상태를 JSON으로 보내면 서버가 로그인 세션을 확인하고 답을 JSON으로 돌려준다.

**왜 필요한가.** "답이 안 나온다"의 원인은 연결, 로그인, 요청 형식, 모델, 자료 부족으로 갈린다. 오류 코드를 나눠 두면 어디가 문제인지 바로 안다.

**코드.** [HTTP 처리](../app/api/routes.py)의 `session_verifier`와 `do_POST`. 모델이나 요청 본문이 말하는 권한은 믿지 않고, 인증 서비스가 돌려준 값만 쓴다. `BoundedSemaphore(1)`이 추론을 한 번에 하나로 제한하고, 넘치면 기다리게 하지 않고 `503 busy`로 바로 거절한다.

**직접 해 보기.** [서버 테스트](../tests/test_serve_map_assistant.py)의 `ModelApiTest`에서 401, 400, 503이 각각 어떤 상황인지 찾아본다.

**확인 질문.** 요청이 몰릴 때 줄을 세우는 것과 바로 거절하는 것은 각각 언제 유리할까?

### 3. 구조화 출력과 도구 호출

**무엇인가.** 모델에게 자유로운 글 대신 정해진 모양의 JSON만 쓰게 하고, 그 안의 도구 이름과 값을 코드가 검사한다.

**왜 필요한가.** JSON Schema는 **모양**만 보장한다. 존재하지 않는 레이어를 고르거나 요청하지 않은 도시를 덧붙이는 **내용** 오류는 막지 못한다. 그래서 서버가 한 번, 지도 앱이 실행 직전에 한 번 더 검사한다.

**코드.** [플래너](../app/agent/map_planner.py)의 `reply_schema`(모양)와 `Planner.plan`(내용 검증), [기능 목록](../registry/features.json), 앱의 [단계 검증](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantPlan.ts).

**직접 해 보기.** 지도 앱에서 "토공량 분석 열고 기준고를 120으로 설정해 줘"를 보내고, 개발자 도구 Network에서 응답의 `steps`와 화면의 미리보기를 비교한다.

**확인 질문.** 모델이 낸 JSON이 스키마를 통과했는데도 실행하면 안 되는 예를 두 개 들 수 있는가?

### 4. RAG — 근거를 찾아 답하기

**무엇인가.** 사용법 질문이 오면 감수한 [지식 카드](../knowledge/cards/) 20장에서 가까운 3장을 찾아 모델에 주고, 답이 인용한 카드를 출처로 보여 준다.

**왜 필요한가.** 모델은 이 플랫폼의 사용법을 배운 적이 없다. 근거를 주고 인용을 검증해야 지어낸 답을 줄일 수 있다. 근거가 없으면 답하지 않는 것도 기능이다.

**코드.** [검색](../app/retrieval/knowledge_retrieval.py)은 문자열 점수 25%와 E5 임베딩 점수를 합친다. [답변](../app/agent/knowledge_answer.py)의 `route_normalized`(질문 분기), `E5_FLOOR`(이보다 멀면 답하지 않는 하한), `validate_completion`(인용·숫자 검사)을 차례로 읽는다.

**직접 해 보기.** 🖥 모델 불필요

```powershell
& $py -c "from app.agent.knowledge_answer import routing_text, route_normalized as r; [print(q, '->', r(routing_text(q))) for q in ['메디나 빌딩 보여줘', '일조 분석은 뭘 알려줘?', '일조 분석은 뭘 보여줘?']]"
```

세 번째 문장은 사용법 질문인데도 "보여줘" 때문에 `plan`(지도 명령)으로 간다. 규칙 기반 분기의 한계를 보여 주는 실제 사례다.

**확인 질문.** 답이 틀렸을 때 "검색이 카드를 못 찾은 것"과 "찾았는데 모델이 잘못 쓴 것"을 어떻게 구분할까?

### 5. 스키마 RAG와 시맨틱 레이어

**무엇인가.** DB의 테이블·컬럼 설명을 수집해 검색 자료로 쓰는 것이 스키마 RAG다. 그 위에 "한 행이 무엇을 뜻하고 무엇을 세는가"를 사람이 적어 둔 것이 시맨틱 레이어다.

**왜 필요한가.** 공원 하나가 행정구역 두 곳에 걸치면 조인 결과는 두 행이 된다. 행 수와 공원 수는 다른 숫자다. SQL이 문법상 맞아도 의미가 틀릴 수 있고, 이 기준은 DB 구조에 적혀 있지 않다.

**코드.** [DDL 수집](../app/infrastructure/schema_catalog.py) → [PostgreSQL 수집](../app/infrastructure/postgres_schema.py) → [업무 정의](../knowledge/semantics/domains/asset-park.json) → [정의와 DDL 대조](../app/retrieval/semantic_layer.py). 정의가 DDL과 어긋나면 `drift`로 표시하고 그 도메인의 답변을 막는다. [허용 목록](../knowledge/schema/scope.json)에 없는 테이블은 처음부터 다루지 않는다.

**직접 해 보기.** 🖥 모델 불필요. 11개 도메인의 검증 상태를 본다.

```powershell
& $py tools\semantic_layer.py
```

**확인 질문.** 공원 테이블이 있어도 SQL 미리보기가 비활성화되는 이유는 무엇일까? [집계 정의](../knowledge/semantics/domains/asset-park.json)의 `DISTRICTBALADI`와 실제 스키마의 `districtbaladi`를 비교해 보자. PostgreSQL은 큰따옴표로 감싼 이름의 대소문자를 구분한다. [검증 코드](../app/retrieval/semantic_layer.py)는 조인 컬럼과 집계 차원, 키 제약을 확인한다.

**직접 해 보기.** [스키마 검색 테스트](../tests/test_schema_rag.py)는 임시 SQLite와 고정 벡터로 재색인 범위를 확인한다. 로컬 모델 실행은 필요 없다.

```powershell
& $py -m unittest discover -s tests -p test_schema_rag.py
```

**확인 질문.** 공원 컬럼의 COMMENT 한 줄을 바꿨을 때 [색인 작성기](../app/retrieval/schema_indexer.py)가 어떤 문서만 다시 임베딩하는지 설명해 보자. 복합 FK의 컬럼 하나를 제외하면 왜 [조인 경로](../app/retrieval/schema_retrieval.py) 전체를 빼야 할까?

**설계 연습.** [Knowledge Layer 계획](knowledge-layer-plan.md)에서 검증은 DB 구조와 정의의 일치 여부를 확인하는 절차이고, 승인은 사람이 업무 기준을 결정하는 절차다. [공원 정의](../knowledge/semantics/domains/asset-park.json)에서 `entity_key_candidate`와 `definition`을 비교해 보자. 공원 한 곳이 두 구역에 걸치면 행 수와 고유 공원 수는 각각 몇 개일까? 어느 값을 화면에 표시할지는 누가 정해야 할까?

**구조화 출력과 근거 추적.** [생성기](../app/retrieval/semantic_generator.py)는 모델이 고를 수 있는 컬럼과 지표를 미리 정한다. JSON Schema는 응답 구조와 선택 범위를 제한한다. 코드도 응답에서 같은 제한을 확인한다. 이 과정을 통해 실제 DB에 없는 키를 모델이 만들어도 초안에 들어가지 않게 한다.

```powershell
& $py -m unittest discover -s tests -p test_semantic_generator.py
```

**검증과 변경 이력.** [검증기](../app/retrieval/semantic_validator.py)는 초안에 적힌 값을 믿지 않고 원본에서 다시 계산한다. [저장소](../app/infrastructure/semantic_repository.py)는 상태를 고쳐 쓰지 않고 바뀐 기록을 한 줄씩 추가하며, 현재 상태는 마지막 기록에서 읽는다. 저장할 때 "내가 본 최신 번호"를 함께 보내 다른 사람의 수정을 덮어쓰지 않게 하는 방법을 **낙관적 동시성 제어**라고 한다. 편집하는 동안 잠그지 않고 저장하는 순간에만 확인한다.

```powershell
& $py -m unittest discover -s tests -p test_semantic_repository.py
```

**확인 질문.** 두 사람이 개정본 1을 보고 각각 고쳐 저장하면 [테스트](../tests/test_semantic_repository.py)에서 무슨 일이 일어나는가? 검사에서 차단이 0건인데도 상태가 승인이 아니라 `REVIEW_REQUIRED`인 이유는 무엇인가? 이력을 색인과 같은 파일에 두면 색인을 다시 만들 때 무엇을 잃는가?

**진단 화면과 실제 조건.** 상태를 보여 주는 화면이 판단 조건을 따로 가지면 시간이 지나며 실제 동작과 어긋난다. [관리 화면의 진단 정보](architecture.md#관리-화면의-진단-정보)는 채팅과 같은 `count_ready`를 쓴다.

**확인 질문.** `test_diagnostics_follow_the_conditions_that_answers_use`에서 스키마 수집이 실패하면 공원 개수와 시설 집계 중 어느 것이 제한되는가? 이유는 무엇인가?

**승인 절차와 오래된 화면.** 관리자가 화면을 연 뒤에도 서버의 상태는 바뀐다. 번호만 비교하면 부족하다. 두 관리자가 같은 개정본 2를 보다가 한 명이 승인하고 다른 한 명이 반려를 누르면 번호는 같지만 뜻은 "승인 취소"가 된다. 그래서 [저장소](../app/infrastructure/semantic_repository.py)의 `send_back`은 관리자가 본 상태를, `approve`는 [관리자 API](../app/api/knowledge_admin.py)에서 관리자가 본 검사 결과의 해시를 함께 확인한다.

**확인 질문.** `test_a_late_rejection_does_not_undo_an_approval`에서 `before != seen` 조건을 빼면 활성 버전은 어떻게 되는가? 승인 기록과 `active` 변경을 두 트랜잭션으로 나누면 중간에 실패했을 때 어떤 모순이 생기는가?

**확인 질문.** 건물 유형은 분석 기준 후보인데 건물 수는 왜 보류될까? [테스트](../tests/test_semantic_generator.py)의 건물 사례에서 식별 기준과 집계 근거를 찾아보자.

### 6. Agent 하네스와 Skill

**무엇인가.** `AgentRunner`가 요청을 단계로 나누어 실행하면서 단계 6개, 도구 4회, 30초를 넘지 못하게 한다. Skill은 "이 종류의 일에는 이 도구만 쓴다"는 선언이다.

**하네스라는 말.** 모델을 둘러싸고 실행을 통제하는 코드 전체를 하네스(harness, 안전띠)라고 부른다. 이 서버 안에서 사용자 요청을 통제하는 것은 **제품 하네스**, Claude Code나 Codex가 이 저장소를 고칠 때 규칙과 검사를 강제하는 것은 **개발용 하네스**다. 둘의 현재 상태는 [하네스 적용 상태](architecture.md#하네스-적용-상태)에 있다.

**왜 필요한가.** 여러 단계를 도는 Agent는 끝없이 반복하거나 엉뚱한 도구를 부를 수 있다. 프롬프트로 부탁하는 것이 아니라 코드로 막아야 한다.

**코드.** [실행기](../app/agent/runner.py)의 `RunContext.step`과 `call_tool`, [Skill 등록](../app/agent/skills.py), [도구 계약](../app/tools/contracts.py), [Skill 선언](../agent-skills/asset-analysis/manifest.json).

**직접 해 보기.** 🖥 모델 불필요. 7단계를 시도하면 6단계 뒤에 멈춘다.

```powershell
& $py -c "from app.agent.runner import AgentRunner; print(AgentRunner().run('demo', lambda ctx: [ctx.step('s' + str(i), lambda: i) for i in range(7)]))"
```

출력의 `trace`에는 단계 이름과 시간만 있다. 사용자 문장을 남기지 않는 것도 설계다.

**제한 시간은 왜 넘겨줘야 할까.** 전체가 11초인데 도구마다 "나는 15초까지 기다린다"고 정해 두면 전체 약속이 깨진다. 그래서 실행기가 **남은 시간**을 계산해 도구에 넘긴다. 이것을 제한 시간 전파(deadline propagation)라고 한다. 다음 명령은 앞 단계에서 1초를 쓰면 도구가 받는 시간이 줄어드는 것을 보여 준다.

```powershell
& $py -c "import time; from app.agent.runner import AgentRunner; from app.agent.skills import SkillRegistry; from app.tools.contracts import builtin_tools; s = SkillRegistry.load(builtin_tools()).get('asset-analysis'); print(AgentRunner().run('demo', lambda c: (c.set_skill(s), c.step('wait', lambda: time.sleep(1)), c.call_tool('aggregate_assets', lambda left: round(left, 1), city='003001'))[2], cities={'003001'}))"
```

`cities={'003001'}`을 `cities={'002001'}`로 바꿔 다시 실행하면 도구가 불리지 않고 `forbidden`으로 끝난다. 권한 확인을 도구마다 두지 않고 관문 한곳에 두면, 새 도구를 만들 때 확인을 빠뜨릴 수 없다.

**확인 질문.** 소켓에 3초 제한을 걸었는데도 응답을 10초 넘게 기다릴 수 있는 이유는 무엇일까? (읽을 때마다 3초가 새로 시작하기 때문이다. [`fetch_data`](../app/tools/platform_api.py)가 어떻게 막는지 읽어 보자.)

**도구 레지스트리.** 도구의 이름, 설명, 입력 형식, 호출할 API를 코드 밖의 파일로 모아 둔 목록이다. [`registry/apps/`](../registry/apps/)에 앱별로 있고, [`app_registry.py`](../app/tools/app_registry.py)가 시작할 때 검사한다. 앱이 늘 때마다 환경 변수와 코드를 고치지 않으려는 구조다. [공통 실행기](../app/tools/executor.py)가 이 목록을 읽어 API를 부른다.

- **왜 엄격하게 검사할까.** 선언의 경로로 로그인 쿠키가 전달된다. 다른 호스트나 `..`가 들어가면 쿠키가 엉뚱한 곳으로 갈 수 있어 시작 전에 막는다.
- **왜 Swagger를 그대로 읽지 않을까.** `GET`이어도 배치를 실행하는 API가 있다. 어떤 API를 AI에 열지는 사람이 정한다.
- **왜 변환 함수(adapter)는 따로 있을까.** 어디로, 무엇을, 얼마나 오래 요청할지는 값이라 파일에 적을 수 있다. 정착지를 뺀 숫자를 고르는 것 같은 판단은 코드가 필요하다. 파일에는 등록된 함수의 이름만 적게 해, 선언으로 임의의 코드를 실행할 수 없다.
- **변환 함수도 없앨 수 있을까.** 도시 한 곳의 숫자 몇 개를 읽어 보여 주는 일은 판단이 필요 없다. 그래서 선언에 `read`(어느 행의 어느 필드)와 `answer`(문장 틀)를 적으면 [공통 코드](../app/agent/workflows/declared.py)가 답을 만든다. [`bvd-statistics.json`](../registry/apps/bvd-statistics.json)은 `app/`을 고치지 않고 추가했다. 문장 틀은 `{이름}`만 허용한다. `{city.__class__}` 같은 표현을 막지 않으면 파일의 글자가 코드처럼 동작한다.
- **조건을 빠뜨린 답이 왜 위험할까.** "레드존 안에 인허가 없는 건물"을 기존 정규식은 "인허가 없는 건물"로 읽고 도시 전체의 숫자를 답했다. 그럴듯해서 사용자가 알아채기 어렵다. 기능을 더할 때는 새 질문을 맞히는지뿐 아니라 **기존 규칙이 그 질문을 잘못 가져가는지**도 확인한다.
- **캐시와 권한의 순서.** 공원 목록은 30분 동안 다시 쓴다. 저장된 값을 돌려줄 때도 권한을 먼저 확인한다. 순서가 바뀌면 권한 없는 사용자가 다른 사람이 불러온 자료를 볼 수 있다. 사용자마다 답이 다른 API에는 캐시를 쓰면 안 된다.
- **옮긴 뒤 답이 같은지 어떻게 확인할까.** 옮기기 전 코드를 따로 두고, 같은 응답 2,484건(깨진 응답 포함)을 두 코드에 넣어 답과 보낸 요청이 같은지 비교했다. 이런 방법을 차등 테스트(differential testing)라고 한다. 첫 실행은 9건에서 멈췄는데도 "같음"으로 나왔다. **몇 건을 비교했는지 함께 확인해야 한다.**
- **직접 해 보기.** `registry/apps/bvd.json`의 `path`를 `/api/../admin`으로 바꾸고 `python -m unittest tests.test_app_registry`를 실행한다. 어떤 메시지로 멈추는지 보고 되돌린다.
- **확인 질문.** `ksa_service.remote_url`로는 왜 메뉴 권한을 확인할 수 없을까? 로그인 정보에 어떤 값이 오는지 생각해 본다.

**도구를 고르는 방법은 맞힌 수만으로 비교할 수 없다.** 정규식과 임베딩 검색을 같은 문항으로 쟀다. 임베딩은 처음 보는 표현을 2배 이상 알아들었지만, 병상 수를 묻는 질문을 병원 수 도구로 보냈다. 못 알아들으면 다른 안내를 받지만, 잘못 고르면 **틀린 숫자를 맞는 답처럼** 보여 준다. 그래서 "맞힌 수"와 "가로챈 수"를 따로 세고 가로챔 0건을 조건으로 뒀다. [측정 결과](baseline.md#도구-선택-측정)

- **모델에게 무엇을 답하게 할까.** 로컬 LLM에 도구 이름만 고르게 하니 "2025년 인허가 현황"에서 연도를 무시했다. 도구와 함께 기간 조건과 구분 기준을 적게 하고, 지원하지 않는 조건은 코드가 거절하게 했다. 모델은 문장을 읽고, 허용 여부는 코드가 정한다. 모델이 조건 자체를 빠뜨릴 수도 있어서, 숫자의 뜻을 바꾸는 말은 코드가 문장에서 한 번 더 찾는다. [tool_choice.py](../app/agent/tool_choice.py)와 `router.py`의 `chosen_request`를 이어서 읽어 보자.
- **문항을 나누는 이유.** 정규식은 자신을 다듬을 때 쓴 57건에서 100%였지만 처음 보는 표현에서는 30%였다. 개발에 쓴 문항의 점수로는 실제 성능을 알 수 없다.
- **확인 질문.** 처음 보는 표현 62건에서 가장 좋은 기준값을 골라 보고하면 왜 안 될까? (그 문항에 맞춘 값이라 다음 새 문장에서는 더 나쁘다.)

**연결 실패가 시간 초과로 보일 수 있다.** 아무것도 없는 `localhost:9090`을 부르면 Windows는 IPv6와 IPv4를 차례로 약 2초씩 시도한다. 제한 시간이 3초라 "연결 거부"가 아니라 504로 끝났다. 원인은 느린 서버가 아니라 틀린 주소였다. 시간 초과를 보면 요청이 상대 서버의 로그에 있는지부터 확인한다.

### 7. 워크플로, 후속 질문, ACK

**무엇인가.** 시설 집계처럼 정답이 정해진 일은 모델 없이 코드로 순서를 고정한다(결정론적 워크플로). 결과는 잠시 저장해 "그중 학교만 표시해 줘"에 쓰고, 지도에 실제로 표시됐는지는 브라우저가 알려 준다(ACK).

**왜 필요한가.** 모델이 숫자를 쓰면 그럴듯하게 틀린다. 또 서버는 브라우저 화면을 볼 수 없으므로 "준비했다"까지만 말할 수 있다. 분산 시스템에서 "보냈다"와 "처리됐다"는 다르다.

**코드.** [집계](../app/agent/workflows/asset_aggregate.py) → [후속 질문](../app/agent/workflows/asset_followup.py) → [결과 저장소와 ACK 기록](../app/agent/results.py).

**직접 해 보기.** 🖥 모델 불필요. 첫 줄은 본인만 결과를 읽는지, 둘째 줄은 같은 ACK를 두 번 보내면 어떻게 되는지 보여 준다.

```powershell
& $py -c "from app.agent.results import MemoryResultStore; s = MemoryResultStore(); i = s.put(1, '003001', {'n': 3}); print(s.get(1, i, {'003001'}), s.get(2, i, {'003001'}), s.get(1, i, {'002001'}))"
& $py -c "from app.agent.results import ActionLedger; a = ActionLedger(); a.register(1, 'r-1', ['act-1']); print(a.ack(1, 'r-1', 'act-1', 'ok'), a.ack(1, 'r-1', 'act-1', 'ok'), a.ack(2, 'r-1', 'act-1', 'ok'))"
```

**응답이 사라지면 무엇을 믿을까.** 지도를 바꾼 뒤 보낸 ACK의 응답이 오지 않았다고 하자. 요청이 가다가 사라졌을 수도 있고, 서버는 기록했는데 답이 오다가 사라졌을 수도 있다. 보낸 쪽에서는 둘을 구별할 수 없다. 이것을 **부분 실패**라고 한다.

그래서 [`sendActionAck`](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/services/mapAssistant.ts)는 보고만 한 번 더 보낸다. 서버는 첫 보고만 기록하므로 두 번 받아도 기록은 한 번과 같다. 이런 성질을 **멱등성**이라고 한다. 지도 동작은 멱등하다는 보장이 없어 다시 실행하지 않는다. "확대"를 두 번 하면 두 단계 확대된다.

재시도는 내 코드만 하는 것이 아니다. 이 기능을 시험할 때 재시도 코드를 꺼도 보고가 두 번 도착했다. 재사용하던 연결이 끊기자 브라우저가 스스로 다시 보낸 것이다. 그래서 서버는 언제나 같은 요청이 두 번 올 수 있다고 보고 만들어야 한다.

**확인 질문.** 다시 보낸 보고에 `409`가 왔다. "이미 기록됐으니 성공"이라고 표시해도 될까? (안 된다. 기록된 것이 `ok`인지 `failed`인지 `409`는 알려 주지 않는다.)

**두 번째 도메인 붙이기.** [건물 인허가 변환](../app/tools/bvd.py)와 [워크플로](../app/agent/workflows/bvd_license.py)는 자산 기능과 같은 하네스 위에 얹었다. 권한 관문, 시간 한도, 응답 검사는 다시 만들지 않았다. 새로 정한 것은 **업무 의미**다. 어떤 도시의 행을 읽을지, 정착지를 뺀 값인지, "미연결"을 어떻게 말할지가 여기에 해당한다.

규칙으로 질문을 알아들을 때는 **알아듣지 말아야 할 문장**이 더 중요하다. 처음 만든 규칙은 "인허가 안 받은 건물"을 거꾸로 알아듣고 "화면 열어줘"까지 가로챘다. 코드 리뷰에서 찾은 문장을 [질문 목록](../evaluation/agent-routing/bvd-license.jsonl)에 넣어 다시 틀리지 않게 했다. 문장을 바꿔 가며 시험해 보자. `None`은 기존 경로로 보낸다는 뜻이다.

```powershell
& $py -X utf8 -c "from app.agent.router import license_request as r; [print(t, r({'text': t})) for t in ('메디나 건물 인허가 현황 알려줘', '메디나 인허가 안 받은 건물 용도별로 보여줘', '메디나 건물 인허가 현황 화면 열어줘')]"
```

**금지 목록보다 허용 목록.** "NCBM 열어줘"를 알아듣는 규칙도 처음에는 빼야 할 단어를 나열했다. 그러자 "Open NCBM for Taif"에 메디나 화면을 준비했다. 세상의 모든 도시 이름을 금지 목록에 넣을 수는 없다. 그래서 반대로 [아는 단어만으로 된 문장](../app/agent/router.py)(`SCREEN_WORD`)일 때만 받아들이고, 모르는 단어가 하나라도 남으면 기존 경로로 보낸다. 입력 검증과 보안에서도 같은 원칙을 쓴다.

**앱 사이의 약속(계약).** 지도 앱과 BVD는 따로 배포되는 별개의 앱이다. 지도 앱은 `registerServiceControls`라는 함수를 건네고, BVD는 "도시를 골라 달라고 하면 이 함수를 불러라"라고 등록한다([ncbmPanel.tsx](../../dt-partner-front/ksa-platform-front-bvd/src/components/ncbm/ncbmPanel.tsx)). 서로의 내부는 모르고 이 약속만 안다.

따로 배포되면 **버전이 어긋나는 순간**이 반드시 온다. 그래서 네 조합을 모두 생각한다. 옛 지도 앱은 함수를 건네지 않으므로 BVD는 함수가 없어도 돌아야 한다. 옛 BVD는 등록하지 않으므로 지도 앱은 메뉴 열기까지는 성공으로 보고 도시 선택에서만 멈춘다.

**무엇을 "완료"로 볼까.** 화면을 여는 함수가 끝났다고 화면이 준비된 것은 아니다. BVD는 통계 자료가 도착해야 `done`이라고 답한다. 기다리는 동안 사용자가 화면을 닫거나, 다른 도시를 고르거나, 로그아웃할 수 있으므로 그때마다 "아직 내가 연 그 화면인가"를 다시 확인한다.

**확인 질문.** 도시 선택은 성공했는데 "실패"로 보고되는 일이 왜 생길 수 있을까? (NCBM이 패널을 새로 열어 번호가 바뀐다. 번호로 비교하면 다른 화면으로 보인다. 연결 객체는 그대로 넘어가므로 그것으로 비교한다.)

**확인 질문.** API가 모든 도시의 숫자를 돌려주는데 화면에서만 다른 도시를 숨기면 왜 부족할까? (응답과 로그에는 이미 들어 있기 때문이다. 서버에서 버려야 한다.)

**확인 질문.** 다른 사용자의 결과를 요청했을 때 "권한 없음" 대신 "없음"으로 답하는 이유는 무엇일까? 서버가 두 대가 되면 이 저장소는 왜 깨질까?

### 8. 평가

**무엇인가.** 바꾸기 전과 후를 같은 문제로 재는 일이다. 고치면서 보는 **개발셋**과 마지막에 한 번만 여는 **잠긴 평가셋**을 나눈다.

**왜 필요한가.** 개발셋을 보며 고치면 점수는 오르지만 새 문장에도 통한다는 뜻은 아니다. 이 프로젝트의 플래너도 개발셋에서는 잘못된 실행이 0건이었지만 잠긴 평가셋에서는 3건이었다.

**코드와 자료.** [평가 자료](../evaluation/README.md), [현재 기준선](baseline.md), 잠긴 평가 보고서 [플래너](../evaluation/map-planner/reports/p4-finalists.md).

**직접 해 보기.** 🖥 모델 불필요. 평가셋이 바뀌지 않았는지 해시로 확인한다.

```powershell
& $py tools\validate_p4_set.py verify
```

모델이 필요한 [기준선 측정](baseline.md#다시-재는-방법)은 코드를 바꾸기 전과 후에 한 번씩 돌린다. 저장된 결과를 판정만 하는 것은 모델 없이 된다.

```powershell
& $py tools\evaluation\baseline.py --rows docs\baseline-rows-20261230.json
```

**두 가지 검사의 차이.** [자동 테스트](../tests/test_agent_api.py)는 가짜 모델을 써서 "코드의 약속"(권한, 상태 코드, ACK)을 몇 초 만에 확인한다. 기준선은 진짜 모델로 "답의 품질"을 잰다. 이렇게 지금 동작을 그대로 고정해 두는 테스트를 특성화 테스트(characterization test)라고 한다. 통과하는 테스트가 정말 잘못을 잡는지는 **코드를 일부러 망가뜨려** 확인한다(변이 테스트). 이 테스트를 만들 때도 도시 검사를 지웠는데 통과하는 빈틈을 이 방법으로 찾아 고쳤다.

**확인 질문.** 40문제 중 36개를 맞혔다. "정확도 90% 달성"이라고 말해도 될까? (표본이 작으면 실제 값의 범위가 넓다. 이 경우 95% 구간은 77~96%다.)

### 9. 운영 (앞으로 배울 부분)

동시 요청 한계 측정, 지표 수집, 저장소 분리(Redis/Valkey), 컨테이너와 배포가 여기에 든다. 지금은 로컬 PC에서만 돌므로 **경험했다고 말할 수 없는 영역**이다. [로드맵의 다음 후보](roadmap.md#다음-후보)에서 하나씩 다룬다.

## 실험에서 배운 것

숫자는 이 프로젝트의 작은 평가셋에서 얻은 것이라 일반적인 모델 순위로 읽으면 안 된다.

| 배운 것 | 근거 |
| --- | --- |
| **큰 모델이 항상 답은 아니다.** 단순한 단일 명령에서는 규칙과 작은 모델의 결합이 4B 모델과 구별되지 않았다 | 한국어 40문제 중 28 대 29. [보고서](../evaluation/legacy-intent/reports/p2-finalists.md) |
| **구조가 문제에 맞아야 한다.** 한 문장에서 명령 하나만 뽑는 방식은 복합 요청을 하나도 처리하지 못했다. 계획을 만드는 플래너로 바꾼 이유다 | 복합 요청 24행 중 0 대 17. [보고서](../evaluation/map-planner/reports/p4-finalists.md) |
| **개발셋 점수는 낙관적이다.** 합격 기준을 미리 정해 두지 않았다면 기준 미달을 놓쳤을 것이다 | 잘못된 실행이 개발셋 0건 → 잠긴 평가셋 3건 |
| **모델이 못 막는 것은 코드가 막는다.** 위 결과 때문에 서버 검증, 미리보기, 앱의 재검증을 유지한다 | [구조와 설계 이유](architecture.md#왜-이렇게-만들었나) |
| **학습보다 검색과 규칙이 먼저다.** 초기에는 0.6B 모델을 LoRA로 추가 학습했지만, 현재는 학습 없이 후보 목록을 주는 방식을 쓴다. 레이어가 바뀌어도 다시 학습할 필요가 없다 | [초기 모델 재현](../tools/README.md#과거-실험-재현) |

## 더 읽을 자료

[llama.cpp](https://github.com/ggml-org/llama.cpp) · [Qwen3.5-4B 모델 카드](https://huggingface.co/Qwen/Qwen3.5-4B) · [multilingual-e5-small 모델 카드](https://huggingface.co/intfloat/multilingual-e5-small) · [JSON Schema](https://json-schema.org/understanding-json-schema/reference) · [RAG 원 논문](https://papers.nips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) · [dbt 시맨틱 레이어](https://docs.getdbt.com/guides/sl-qs) · [PostgreSQL 시스템 정보 함수](https://www.postgresql.org/docs/18/functions-info.html) · [LoRA](https://huggingface.co/docs/peft/task_guides/lora_based_methods)
