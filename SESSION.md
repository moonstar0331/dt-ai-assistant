# SESSION.md — 공유 작업 기록

세션이 바뀌어도 이어서 일하기 위한 기억이다. 규칙은 [AGENTS.md](AGENTS.md)에 있다. **지금 필요한 것만 남긴다.** 로그는 최근 10개까지 두고, 오래된 것은 지운다(Git 이력에서 볼 수 있다).

## 현재 상태 (2026-12-31)

- **구현된 것.** 지도 명령, 사용법 답변, DB 설명, 공원 통계, 시설 유형별·지자체별 집계, "그중 학교만 표시" 후속 질문, 공원 주변 영역 표시, 건물 인허가 현황(BVD)과 같은 도시의 NCBM 대시보드 열기, Red Zone 건물 수(BVD), 선언만으로 조회 기능 추가, 관리 화면, 위치를 고정한 대화창 크기 조절. [기능 목록](README.md#주요-기능)
- **검증 상태.** 서버 테스트 184개와 정의 검사가 통과한다. `/agent/*`는 가짜 플랫폼으로 고정했다. [성능 기준선](docs/baseline.md)의 네 기준을 충족한다(2026-12-31에 다시 쟀다). 브라우저 확인은 R-2, R-4, S-1, S-2, M-1, F-1, F-2, L-1, L-2, L-8, V-1~V-3(2026-12-31, 정상)이 보고됐다.
- **프런트의 기존 실패.** 지도 앱 `503a2e1`에서 `pnpm lint`는 오류 300개·경고 9개로 실패한다. AI 화면 파일에는 오류가 없고, 이 브랜치가 고친 파일의 오류 수는 `develop`과 같다. `pnpm build`, map-sdk 타입 검사, 테스트 4종은 통과한다.
- **연동한 앱.** 자산 분석(asset)과 BVD의 건물 인허가 현황(NCBM), Red Zone 건물 수(위반 통계)다. BVD는 숫자에 답하고 이어서 같은 도시의 대시보드를 연다. 화면 연동은 임시 스크립트로만 확인했다.
- **하네스.** 도구 관문, Skill별 한도, 제한 시간 전파, ACK 수락 확인까지 적용했다. 프로젝트 권한, 취소 경로, Agent 평가셋은 없다. 개발용 하네스는 문서 규칙만 있다. [자세히](docs/architecture.md#하네스-적용-상태)
- **지도 앱.** `KSA-MFA/ksa-platform-front-map`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`을 병합했다(`503a2e1`). AI 기능은 `map-sdk` `1.3.20-ai-poc.0`에 있고 아직 게시하지 않아 `VITE_USE_LOCAL_SDK=true`로 실행해야 보인다.
- **BVD 앱.** `dt-partner-front/ksa-platform-front-bvd`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`(`621783e`)에서 만들었고 원격에는 없다. `pnpm lint`는 원래 오류 21개·경고 2개로 실패하며 이번 변경으로 늘지 않았다.
- **로컬 확인 환경.** 2026-12-30에 `D:\dt-cloud\local-stack`(Docker Compose, `http://localhost:5100/map`)을 만들었다. 리모트 5개의 로딩과 CSS, 자산·BVD API 응답은 확인했다. 로그인 후 전체 화면은 사용자가 확인하는 중이다. 고친 뒤 다시 빌드하는 방법은 [AGENTS.md](AGENTS.md#로컬-화면-확인-환경)에 있다.

## 진행 중

단계 8 관리 화면. ERD와 시맨틱 요약을 변경했다. 기능 상태, 검수 현황, 실행 진단, 검색 미리보기는 서버 내부 함수와 화면을 작성했고 [관리 API 연결 방식](docs/roadmap.md#단계-8-ai-assistant-관리-화면) 결정이 남았다.

## 다음 할 일

1. **새 지식 카드를 감수한다.** [카드](knowledge/cards/building-license-status.md)를 읽고 남은 질문 하나를 확인한 뒤 `reviewed`를 `true`로 바꾼다. 그 전에는 답변에 쓰이지 않는다.
2. **로드맵 단계 6(실제 환경 확인)을 진행한다.** 실제 서버와 계정이 필요하다. NCBM 화면 열기는 [가이드](docs/browser-check-guide.md)의 L-8부터 본다. [내용](docs/roadmap.md#단계-6-실제-환경-확인)
3. 메디나 공원 목록의 첫 조회가 11초 안에 끝나는지 실제 자산 서버로 확인한다. 전에는 15초까지 기다렸지만 브라우저는 12초에 끊는다.
4. 고친 항목 R-3, S-7, L-7, V-6과 G-1, G-2를 다시 확인한다. Assistant를 재시작하고 지도 화면을 강력 새로고침한 뒤 본다.
5. [브라우저 확인 가이드](docs/browser-check-guide.md)의 나머지 항목을 확인한다.

## 확인하지 못한 것

- 지자체별 집계에 쓰는 `municipality1`, `municipality2`가 각각 어떤 이름인지
- 공원 주변 영역 폴리곤이 지형과 3D 위에 제대로 붙는지, 버퍼의 업무상 의미가 도보 이용권인지
- 서비스 패널 닫기의 브라우저 동작과 아랍어 문구
- `/agent/*` 관련 코드 전체의 코드 리뷰
- 전체 화면 NCBM 대시보드 위에서 채팅을 계속 쓸 수 있는지(L-9)

## 발견 사항 (고치지 않고 기록만)

- NCBM 화면 왼쪽 패널의 "Updated"는 고정된 값 `100`이다(`NcbmLicenseLeftPanel.tsx`). 집계 시각이 아니므로 Assistant의 기준 시각과 비교하면 안 된다. BVD 저장소의 일이라 고치지 않았다.
- BVD 백엔드의 `risk-ratio`는 고정된 숫자를, `correction-deadline-risk`는 2025-05-03 기준 값을 돌려준다. BVD 담당 저장소의 일이라 고치지 않았다.
- BVD 백엔드에는 권한 검사 코드가 없고 `ncbm/get`은 전체 도시를 돌려준다. 앞단 게이트웨이의 검사 범위는 확인하지 않았다.
- 프런트 `assistantTargets.ts`의 도시·위성영상 별칭이 코드에 고정되어 있다.
- `D:\dt-cloud\.ai-pocenv`는 쓰지 않는 옛 가상환경이다. 필요 없으면 사용자가 지운다.
- 초기 v3 체크포인트의 `adapter_config.json`에 옛 경로가 남아 있다. 재현 도구가 `--base`를 직접 지정하므로 영향은 없다.

## 작업 로그 (최신이 위)

### 2026-12-31 · Claude · 단계 6 확인과 결함 2건 수정
- 사용자 확인: S-2, L-2, V-2, F-1, F-2, L-8, R-4 정상.
- 고친 것 1: 권한이 없을 때(S-7, L-7, V-6) 지도 앱이 로그인 화면으로 이동했다. 공용 요청 코드가 모든 403을 세션 만료로 처리해서다. Assistant 요청만 403을 응답으로 받아 채팅에 안내한다. 401은 그대로 로그인 화면으로 간다.
- 고친 것 2: AST의 `asset_park`는 컬럼 이름의 대소문자가 정의와 달라 공원 통계 정의가 탈락했고, 서버가 공원 개수(R-3)를 답하지 않았다. 개수는 자산 API가 주므로 정의를 검사하지 못해도 답한다. 같은 합계를 S-1이 이미 이 검사 없이 답한다.
- 고치지 않은 것: G-1은 터미널에서 복사한 아랍어의 글자 순서가 뒤집혀 실패했다. 바른 순서로는 실제 API에서 공원 1곳과 영역을 찾는다.
- 바꾼 파일: `app/agent/knowledge_answer.py`, `app/retrieval/schema_knowledge.py`, `app/api/routes.py`, `tests/test_agent_api.py`, `tests/test_knowledge_answer.py`, 문서. 지도 앱 `map-sdk/src/services/mapAssistant.ts`.
- 검증: `unittest` 184개, 정의 검사, SDK 타입 검사, 지도 앱 빌드 통과. 403·401·503·502 처리는 가짜 서버로 확인했다. 코드 리뷰에서 R-3 수정이 `routes.py` 조건에 막히는 것을 찾아 고쳤고, 서버를 지나는 테스트를 추가했다. 기준선은 정의가 맞는 DEV DDL로 재므로 이번 분기를 지나지 않아 다시 재지 않았다.
- 남은 것: R-3, S-7, L-7, V-6, G-1, G-2 재확인, 인터넷 차단 확인. 관리 화면의 검색 미리보기는 공원 통계 정의가 탈락하면 R-3을 아직 "통계 없음"(`noMetric`)으로 보여 준다(단계 8에서 맞춘다).

### 2026-12-31 · Codex · Text-to-SQL 미리보기 표시 조건 수정
- 한 일: 관리 화면의 미리보기를 데이터 소스 바로 아래로 옮겼다. 매퍼가 없어도 영역을 표시하고 스키마, 지표, 조인 검증 상태에 따라 SQL 생성을 제한한다. `AssistantManagement.tsx`와 `assistantManagementMessages.ts`를 수정했다.
- 확인: 로컬 서버의 상태 응답은 PostgreSQL 테이블 56개다. AST DDL로 재현한 수집 결과에서 공원 컬럼의 대소문자 불일치로 지표가 제외됐다. 실제 로그인 세션의 응답은 확인하지 않았다.
- 검증: 로컬 지도 빌드와 SDK 타입 검사, 변경 파일 lint 통과. 전체 lint는 기존 오류 300개와 경고 9개다. Edge에서 DEV·AST·PROD DDL로 구성한 관리자 응답과 매퍼·조인 누락, 오래된 스키마, 접근 거부를 확인했다.

### 2026-12-31 · Codex · 아이콘 없이 대화창 크기 조절
- 한 일: 지도 앱의 `AssistantChat.tsx`, `AssistantChat.css`, `AssistantResizeHandle.tsx`에서 크기 조절 아이콘을 없앴다. 위쪽 테두리는 높이, 시간 버튼 반대쪽 테두리는 너비, 두 테두리가 만나는 모서리는 양쪽 크기를 조절한다.
- 검증: 임시 Edge 화면에서 영어·아랍어 배치, 마우스·터치·방향키, 기본 크기 복원, 입력창과 관리·닫기 버튼을 확인했다. 지도 앱 빌드, SDK 타입 검사와 변경 파일 lint 통과. 전체 lint는 기존 오류 300개와 경고 9개다.

### 2026-12-31 · Codex · 관리 화면 로딩 오류와 크기 조절 아이콘
- 한 일: 지도 앱의 Vite 개발 서버에서 React Flow가 공용 Zustand의 `zustand/traditional`을 불러올 때 `use-sync-external-store/shim/with-selector.js`를 찾지 못했다. 지도 앱의 `package.json`과 `pnpm-lock.yaml`에 `use-sync-external-store` 1.7.0을 추가했다. `AssistantChat.css`에서 크기 조절 아이콘을 대각선 양방향 화살표로 바꿨다.
- 검증: Edge에서 오류를 재현하고 수정 후 테스트용 스키마로 관리 화면과 ERD 테이블 선택을 확인했다. 영어·아랍어 손잡이 표시와 마우스·터치·키보드 조작을 확인했다. 로컬 SDK 빌드가 통과했고 전체 lint는 기존 오류 300개와 경고 9개다.

### 2026-12-31 · Claude · 단계 7 마무리
- 한 일: 사용자가 화면을 확인해 단계 7을 끝냈다. 앱 주소는 `MAP_ASSISTANT_PLATFORM_URL` 하나로만 받는다. 예전 변수 `MAP_ASSISTANT_ASSET_STATS_URL`, `MAP_ASSISTANT_BVD_LICENSE_URL`과 인자 `--asset-stats-url`, `--bvd-license-url`을 없앴다.
- 문서: 로드맵에서 단계 7을 지우고 결정은 `docs/architecture.md`, 측정값은 `docs/baseline.md`로 옮겼다.
- 바꾼 파일: `app/main.py`, `app/agent/workflows/asset_aggregate.py`(안내 문구), `tests/test_app_registry.py`, 문서.
- 검증: `unittest` 182개, 정의 검사, 문서 링크 확인 통과. 코드 리뷰 실시. 답변 경로는 바꾸지 않아 기준선은 다시 재지 않았다.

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
