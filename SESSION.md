# SESSION.md — 공유 작업 기록

세션이 바뀌어도 이어서 일하기 위한 기억이다. 규칙은 [AGENTS.md](AGENTS.md)에 있다. **지금 필요한 것만 남긴다.** 로그는 최근 10개까지 두고, 오래된 것은 지운다(Git 이력에서 볼 수 있다).

## 현재 상태 (2026-12-31)

- **구현된 것.** 지도 명령, 사용법 답변, DB 설명, 공원 통계, 시설 유형별·지자체별 집계, "그중 학교만 표시" 후속 질문, 공원 주변 영역 표시, 건물 인허가 현황(BVD)과 같은 도시의 NCBM 대시보드 열기, 관리 화면, 위치를 고정한 대화창 크기 조절. [기능 목록](README.md#주요-기능)
- **검증 상태.** 서버 테스트 182개와 정의 검사가 통과한다. `/agent/*`는 가짜 플랫폼으로 고정했다. [성능 기준선](docs/baseline.md)의 네 기준을 충족한다(7-2를 적용한 뒤 2026-12-30에 다시 쟀다). 브라우저 확인은 R-2, R-3, R-4와 S-1, M-1, L-1, L-8(2026-12-31, 답변 정상)이 보고됐다.
- **프런트의 기존 실패.** 지도 앱 `503a2e1`에서 `pnpm lint`는 오류 300개·경고 9개로 실패한다. AI 화면 파일에는 오류가 없고, 이 브랜치가 고친 파일의 오류 수는 `develop`과 같다. `pnpm build`, map-sdk 타입 검사, 테스트 4종은 통과한다.
- **연동한 앱.** 자산 분석(asset)과 BVD의 건물 인허가 현황(NCBM)이다. BVD는 숫자에 답하고 이어서 같은 도시의 대시보드를 연다. 화면 연동은 임시 스크립트로만 확인했다.
- **하네스.** 도구 관문, Skill별 한도, 제한 시간 전파, ACK 수락 확인까지 적용했다. 프로젝트 권한, 취소 경로, Agent 평가셋은 없다. 개발용 하네스는 문서 규칙만 있다. [자세히](docs/architecture.md#하네스-적용-상태)
- **지도 앱.** `KSA-MFA/ksa-platform-front-map`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`을 병합했다(`503a2e1`). AI 기능은 `map-sdk` `1.3.20-ai-poc.0`에 있고 아직 게시하지 않아 `VITE_USE_LOCAL_SDK=true`로 실행해야 보인다.
- **BVD 앱.** `dt-partner-front/ksa-platform-front-bvd`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`(`621783e`)에서 만들었고 원격에는 없다. `pnpm lint`는 원래 오류 21개·경고 2개로 실패하며 이번 변경으로 늘지 않았다.
- **로컬 확인 환경.** 2026-12-30에 `D:\dt-cloud\local-stack`(Docker Compose, `http://localhost:5100/map`)을 만들었다. 리모트 5개의 로딩과 CSS, 자산·BVD API 응답은 확인했다. 로그인 후 전체 화면은 사용자가 확인하는 중이다. 고친 뒤 다시 빌드하는 방법은 [AGENTS.md](AGENTS.md#로컬-화면-확인-환경)에 있다.

## 진행 중

단계 8 관리 화면. ERD와 시맨틱 요약을 변경했다. 기능 상태, 검수 현황, 실행 진단, 검색 미리보기는 서버 내부 함수와 화면을 작성했고 [관리 API 연결 방식](docs/roadmap.md#단계-8-ai-assistant-관리-화면) 결정이 남았다.

로드맵 단계 7-4. 구현과 측정을 마쳤다. 로그인한 화면 확인이 남았다. [결과](docs/roadmap.md#7-4-설계와-구현-2026-12-31)

## 다음 할 일

1. **"가장 많은 지자체" 답변을 화면에서 확인한다.** Assistant를 다시 시작한 뒤 `메디나에서 학교가 제일 많은 지자체 알려줘`를 입력한다. 2026-12-31에 API에서 직접 읽은 값은 Al Aqiq 280건이다.
2. **새 지식 카드를 감수한다.** [카드](knowledge/cards/building-license-status.md)를 읽고 남은 질문 하나를 확인한 뒤 `reviewed`를 `true`로 바꾼다. 그 전에는 답변에 쓰이지 않는다.
3. **로드맵 단계 6(실제 환경 확인)을 진행한다.** 실제 서버와 계정이 필요하다. NCBM 화면 열기는 [가이드](docs/browser-check-guide.md)의 L-8부터 본다. [내용](docs/roadmap.md#단계-6-실제-환경-확인)
4. **로드맵 단계 7-4를 화면에서 확인한다.** [가이드](docs/browser-check-guide.md)의 V-1~V-6을 본 뒤 예전 URL 환경 변수를 지우면 단계 7이 끝난다.
5. 메디나 공원 목록의 첫 조회가 11초 안에 끝나는지 실제 자산 서버로 확인한다. 전에는 15초까지 기다렸지만 브라우저는 12초에 끊는다.
6. 서버를 다시 띄워 공원 질문 R-3, R-4를 재확인한다. AST DDL의 테이블 이름이 바뀌어 결과가 달라질 수 있다. [배경](docs/roadmap.md#ast-스키마-상태)
7. [브라우저 확인 가이드](docs/browser-check-guide.md)의 나머지 항목을 확인한다.

## 확인하지 못한 것

- 실제 계정에서 Assistant의 집계 숫자와 자산 화면 숫자가 같은지
- 지자체별 집계에 쓰는 `municipality1`, `municipality2`가 각각 어떤 이름인지
- 공원 주변 영역 폴리곤이 지형과 3D 위에 제대로 붙는지, 버퍼의 업무상 의미가 도보 이용권인지
- 서비스 패널 닫기의 브라우저 동작과 아랍어 문구
- `/agent/*` 관련 코드 전체의 코드 리뷰
- 실제 지도에서 NCBM 대시보드가 열리는지, 실제 메뉴 이름에 NCBM이 들어 있는지, 전체 화면 대시보드 위에서 채팅을 계속 쓸 수 있는지
- BVD 백엔드가 로컬에서 뜨는지, NCBM 통계 테이블에 데이터가 있는지. 코드와 DDL만 읽었다

## 발견 사항 (고치지 않고 기록만)

- NCBM 화면 왼쪽 패널의 "Updated"는 고정된 값 `100`이다(`NcbmLicenseLeftPanel.tsx`). 집계 시각이 아니므로 Assistant의 기준 시각과 비교하면 안 된다. BVD 저장소의 일이라 고치지 않았다.
- BVD 백엔드의 `risk-ratio`는 고정된 숫자를, `correction-deadline-risk`는 2025-05-03 기준 값을 돌려준다. BVD 담당 저장소의 일이라 고치지 않았다.
- BVD 백엔드에는 권한 검사 코드가 없고 `ncbm/get`은 전체 도시를 돌려준다. 앞단 게이트웨이의 검사 범위는 확인하지 않았다.
- 프런트 `assistantTargets.ts`의 도시·위성영상 별칭이 코드에 고정되어 있다.
- `D:\dt-cloud\.ai-pocenv`는 쓰지 않는 옛 가상환경이다. 필요 없으면 사용자가 지운다.
- 초기 v3 체크포인트의 `adapter_config.json`에 옛 경로가 남아 있다. 재현 도구가 `--base`를 직접 지정하므로 영향은 없다.

## 작업 로그 (최신이 위)

### 2026-12-31 · Codex · AI Assistant 대화창 크기 조절
- 한 일: 시간 버튼 쪽 아래 모서리를 고정하고 반대쪽 위 손잡이로 너비와 높이를 조절한다. 방향키는 20px씩 움직이고, 더블 클릭이나 Enter로 기본 크기로 복원한다.
- 바꾼 파일: 지도 앱의 `AssistantChat/AssistantChat.tsx`, `AssistantChat.css`, `AssistantResizeHandle.tsx`.
- 검증: 실제 손잡이와 하단 패널 CSS를 적용한 임시 Edge 화면에서 LTR·RTL 마우스와 터치, 방향키, 복원, 숨김 후 재표시, 작은 화면을 확인했다. 지도 앱 빌드와 SDK 타입 검사, 변경 파일 lint 통과. 전체 lint는 기존 오류 300개와 경고 9개다. 로그인한 지도는 확인하지 않았다.

### 2026-12-31 · Codex · 관리 화면 ERD 및 스키마 검색
- 한 일: React Flow에서 선택한 테이블의 관계, 컬럼, 키를 확인하도록 바꿨다. 채팅의 근거 선택을 검색 미리보기와 공유한다. 최근 실행은 단계와 시간, 오류 위주로 메모리에 20건까지 보관한다.
- 검증: 서버 테스트 181개, 지도 앱 빌드, Map SDK 타입 검사, 변경 파일 lint 통과. 전체 lint는 기존 오류 300개와 경고 9개다. 서버 내부에서 추천 질문 72개와 도시 제한, 실행 기록 상한을 확인했다. 로그인 화면은 미확인이다.
- 결정 필요: 관리자 API 연결 방식. 현재 빌드에서는 ERD와 도메인별 요약을 볼 수 있다.

### 2026-12-31 · Claude · 단계 7-4 선언만으로 조회 기능 추가
- 한 일: 선언의 `read`·`answer`로 답하는 공통 처리를 만들고, BVD Red Zone 건물 수를 Python 없이 추가했다. "레드존 안에 인허가 없는 건물"에 도시 전체 NCBM 숫자를 답하던 결함도 고쳤다.
- 결정: 문장은 선언의 틀에 코드가 숫자를 넣어 만든다. 인허가 건수는 NCBM과 값이 달라 답하지 않는다(사용자 결정).
- 바꾼 파일: 새 파일 `app/tools/record.py`, `app/agent/workflows/declared.py`, `registry/apps/bvd-statistics.json`, `evaluation/agent-routing/red-zone.jsonl`. 수정 `app/agent/{router,skills,tool_choice}.py`, `app/api/routes.py`, `app/main.py`, `app/tools/{app_registry,executor}.py`, `agent-skills/building-violation/`, `tests/`, `tools/evaluation/tool_choice.py`, 문서.
- 검증: `unittest` 182개와 정의 검사 통과. 코드 리뷰 지적 반영. 실제 API 값으로 세 언어 답변 확인. 도구 선택은 Red Zone 25/25(마지막 값은 이미 본 문항), 기존 문항은 7-4 이전과 같다. 기준선 네 항목 충족.
- 확인하지 않은 것: 로그인한 화면, 실제 사용자 문장.
- 참고: 같은 작업 폴더에 다른 작업의 변경(관리 화면, `app/retrieval/` 등)이 함께 있었다.

### 2026-12-31 · Claude · 가장 많은 지자체를 문장으로 답변, 7-4 설계안
- 한 일: "학교가 제일 많은 지자체"에 표만 나오고 이름을 말하지 않던 답변을 고쳤다. 지자체별 집계 답변에 가장 많은 곳의 이름과 건수를 적고, "계획 공원" 문구는 공원 질문에만 붙인다. 7-4 후보 API를 읽고 설계안을 썼다.
- 바꾼 파일: `app/agent/workflows/asset_query.py`, `tests/test_agent_api.py`, 문서.
- 검증: `unittest` 169개와 정의 검사 통과. 코드 리뷰 지적 반영. 실제 자산 API 값으로 만든 문장은 "가장 많은 지자체는 Al Aqiq(280건)입니다."이다. 문장만 바꿔 기준선은 다시 재지 않았다.
- 결정 필요: 7-4의 답변 방법과 답할 숫자의 범위.

### 2026-12-30 · Claude · 단계 7-3 로컬 LLM 도구 선택 서버 적용
- 한 일: 정규식이 놓친 질문은 로컬 모델이 도구를 고르고, 코드가 조건을 확인한 뒤 기존 워크플로로 답한다. 실패하거나 3초를 넘으면 기존 경로로 간다. "허가 안 난 건물"을 허가받은 건물로 답하던 결함도 고쳤다.
- 더한 설정: `MAP_ASSISTANT_TOOL_CHOICE`, `MAP_ASSISTANT_MODEL`. `building-violation` Skill의 단계 한도를 3에서 4로 늘렸다.
- 바꾼 파일: 새 파일 `app/agent/tool_choice.py`. `tools/experiments/tool_choice_llm.py`는 `tools/evaluation/tool_choice.py`로 옮겨 서버 코드를 쓰게 했다. 수정 `app/`, `registry/apps/`, `agent-skills/building-violation/manifest.json`, `tests/`, 문서.
- 검증: `unittest` 167개와 정의 검사 통과. 코드 리뷰 지적 반영. 도구 선택은 `fresh` 31/32, `unseen` 33/33, `asset` 27/27, 인허가 25/25이고 지도 명령 61건과 사용법 질문 30건은 가로채지 않았다. 기준선 네 항목 충족(지도 명령 차이 0/61, 지식 답변 P95 1,568ms).
- 확인하지 않은 것: 로그인한 화면, 실제 사용자 문장.

### 2026-12-30 · Claude · 단계 7-3 로컬 LLM 도구 선택 측정
- 한 일: 정규식이 놓친 질문만 Qwen3.5-4B에 묻는 방식을 쟀다. 개발용 문항으로 프롬프트를 고정한 뒤 새 문항 64건으로 한 번 확인했다. 서버 코드는 바꾸지 않았다.
- 결과: 맞힘 9/32 → 30/32, 가로챔 0 → 1, 틀림 1 → 1. 지도 명령 61건과 사용법 질문 30건은 가로채지 않았다. 호출당 약 0.55초.
- 바꾼 파일: 새 파일 `tools/experiments/tool_choice_llm.py`, `evaluation/agent-routing/fresh.jsonl`. 문서.
- 찾은 결함(고치지 않음): "허가 안 난 건물들 용도별로"를 허가받은 건물의 숫자로 답한다. 지금 서버에도 있다.
- 결정 필요: 서버 적용 여부, 위 결함 수정.

### 2026-12-30 · Claude · 틀린 숫자를 답하던 결함 2건 수정
- 한 일: 자산 집계 질문에 다른 도시가 나오면 선택된 도시의 숫자를 답하지 않고 도시를 다시 묻는다. 병상·학생·면적처럼 시설 수가 아닌 숫자를 묻는 질문은 집계 도구가 받지 않는다.
- 결정: 도구 선택은 로컬 LLM 방식으로 진행한다(사용자 결정). 아직 만들지 않았다.
- 바꾼 파일: `app/agent/router.py`, `tests/test_agent_api.py`, 문서.
- 검증: `unittest` 158개와 정의 검사 통과. 지도 명령 61건과 사용법 질문 30건은 전처럼 집계 도구가 받지 않는다. 코드 리뷰 지적을 반영했다. 기준선 네 항목 충족(지도 명령 차이 0/61건, 지식 답변 P95 1,572ms).
- 한계: 도시와 단어를 목록으로 막았다. 목록에 없는 도시나 말은 여전히 틀릴 수 있다.

### 2026-12-30 · Claude · 단계 7-3 도구 선택 측정
- 한 일: 정규식과 로컬 E5 검색을 같은 문항으로 비교했다. E5 방식 8가지 모두 통과 조건을 채우지 못했다. 계획대로 정규식을 유지하고 실행 코드는 바꾸지 않았다.
- 결과: 처음 보는 표현 62건에서 정규식은 33건 중 10건을 맞히고 가로챔이 없었다. E5는 25건을 맞히는 기준값에서 5건을 가로채고 3건은 도구를 틀렸다.
- 바꾼 파일: 새 파일 `evaluation/agent-routing/{asset,unseen}.jsonl`. 수정 `tests/test_agent_api.py`(가로챔 0건 확인), `evaluation/README.md`, 문서. 실험 코드는 임시라 저장소에 없다.
- 검증: `unittest` 156개와 정의 검사 통과. E5는 CPU로 돌렸다. 로컬 LLM이 필요한 기준선은 사용자의 Assistant가 GPU를 쓰고 있어 재지 않았다.
- 찾은 결함(고치지 않음): 병상 수·학생 수를 시설 수로 답하고, 메디나를 선택한 상태에서 리야드를 물으면 메디나의 숫자를 답한다.
- 결정 필요: 도구를 고르는 방법(7-4 전), 위 결함 수정.

### 2026-12-30 · Claude · 단계 7-2 공통 실행기
- 한 일: 앱 API 호출을 `app/tools/executor.py`의 `ToolExecutor` 하나로 모았다. 권한은 도구를 가진 앱의 것으로 확인하고, 입력은 선언의 `inputSchema`로 검사한다. 시간·크기 제한, 캐시, 고정값도 선언에서 읽는다. `asset.py`와 `bvd.py`에는 응답 변환만 남았다.
- 더한 것: `MAP_ASSISTANT_DISABLED_APPS`로 앱을 끌 수 있다. 시작 로그는 `App asset: on (주소)` 모양으로 바뀌었다. 선언에 도구를 적으면 도구 계약에도 자동으로 등록된다.
- 바꾼 파일: 새 파일 `app/tools/{executor,adapters}.py`. 수정 `app/main.py`, `app/api/routes.py`, `app/agent/`, `app/tools/`, `registry/apps/`, `agent-skills/asset-analysis/SKILL.md`, `tests/`, 문서.
- 검증: `unittest` 155개와 정의 검사 통과. 코드 리뷰 지적을 반영했다. 옮기기 전 코드와 2,484건을 비교해 답과 보낸 요청이 같았다(깨진 응답 포함, 실제 API 12건 포함). 비교 도구는 임시라 저장소에 없다. 사용자의 Assistant가 GPU를 쓰고 있어 기준선은 재지 않았다. 로그인한 화면도 확인하지 않았다.
- 결정 필요: 단계 7-3 착수.

### 2026-12-30 · Claude · 단계 7-1 도구 선언과 플랫폼 주소
- 한 일: 자산·BVD의 API 도구를 `registry/apps/`에 선언하고, 앱별 URL 대신 `MAP_ASSISTANT_PLATFORM_URL` 하나로 주소를 만든다. 메뉴 권한은 앱 이름별로 확인한다. 시작 로그에 호출할 주소를 표시한다.
- 고친 문제: S-1, M-1의 504. 설정된 주소로 추정되는 `localhost:9090`에는 서버가 없고, Windows가 연결 거부까지 약 4초를 써서 제한 시간 3초를 넘겼다. 같은 호출을 재현했다(`.env.local`은 열지 않았다).
- 정한 것: 적용 순서는 명령줄, 플랫폼 주소, 예전 변수다. `menuPath`는 사용자가 알려 준 메뉴 DB의 `remote_path`(자산 `asset`, NCBM `ncbm`)다. `ksa_service.remote_url`은 로그인 정보에 없어 쓸 수 없다. `examples`, `limits`, `adapter`는 쓰는 코드가 생길 때 추가한다.
- 바꾼 파일: 새 파일 `registry/apps/{asset,bvd}.json`, `app/tools/app_registry.py`, `tests/test_app_registry.py`. 수정 `app/main.py`, `app/api/routes.py`, `tests/{test_agent_api,test_serve_map_assistant}.py`, 문서.
- 검증: `unittest` 148개와 정의 검사 통과. 코드 리뷰 지적을 반영했다. 실제 자산·BVD API를 새 주소로 직접 호출해 숫자를 읽었다(0.2초 이내). 로그인한 화면과 기준선은 확인하지 않았다. 답변 코드는 바꾸지 않았다.
- 결정 필요: 단계 7-2 착수.

## 로그 양식

```markdown
### YYYY-MM-DD · Claude | Codex · 한 줄 제목
- 한 일:
- 바꾼 파일:
- 검증(실행한 것만): 명령 → 결과
- 다음에 할 일:
- 결정 필요:
```
