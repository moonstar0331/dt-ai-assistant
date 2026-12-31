# SESSION.md — 공유 작업 기록

세션이 바뀌어도 이어서 일하기 위한 기억이다. 규칙은 [AGENTS.md](AGENTS.md)에 있다. **지금 필요한 것만 남긴다.** 로그는 최근 10개까지 두고, 오래된 것은 지운다(Git 이력에서 볼 수 있다).

## 현재 상태 (2026-12-31)

- **구현된 것.** 지도 명령, 사용법 답변, DB 설명, 공원 통계, 시설 유형별·지자체별 집계, "그중 학교만 표시" 후속 질문, 공원 주변 영역 표시, 건물 인허가 현황(BVD)과 같은 도시의 NCBM 대시보드 열기, Red Zone 건물 수(BVD), 선언만으로 조회 기능 추가, 관리 화면, 위치를 고정한 대화창 크기 조절. [기능 목록](README.md#주요-기능)
- **Knowledge Layer.** 허용 범위와 민감 컬럼을 필터링하고 SQLite에 구조·변경 요약·색인을 저장한다. 작성 도구에서 로컬 모델로 검토용 JSON 초안을 만든다. [업무 정의 초안 생성](docs/architecture.md#업무-정의-초안-생성) 초안을 검사해 개정본으로 저장한다. 공원과 건물 외곽선 초안이 `REVIEW_REQUIRED` 상태로 저장돼 있다. 관리 화면에서 수정·승인·반려하는 기능을 만들었고 답변에는 연결하지 않았다. [관리자 검토](docs/architecture.md#업무-정의의-관리자-검토) [검증과 저장](docs/architecture.md#업무-정의-초안의-검증과-저장)
- **검증 상태.** 서버 테스트 234개와 정의 검사가 통과한다. `/agent/*`는 가짜 플랫폼으로 고정했다. [성능 기준선](docs/baseline.md)의 네 기준을 충족한다(2026-12-31에 다시 쟀다). 브라우저 확인은 R-2~R-4, S-1, S-2, S-7, M-1, F-1, F-2, G-1, G-2, L-1, L-2, L-7, L-8, V-1~V-3, V-6(2026-12-31, 정상)이 보고됐다.
- **프런트의 기존 실패.** 지도 앱 `503a2e1`에서 `pnpm lint`는 오류 300개·경고 9개로 실패한다. AI 화면 파일에는 오류가 없고, 이 브랜치가 고친 파일의 오류 수는 `develop`과 같다. `pnpm build`, map-sdk 타입 검사, 테스트 4종은 통과한다.
- **연동한 앱.** 자산 분석(asset)과 BVD의 건물 인허가 현황(NCBM), Red Zone 건물 수(위반 통계)다. BVD는 숫자에 답하고 이어서 같은 도시의 대시보드를 연다. 화면 연동은 임시 스크립트로만 확인했다.
- **하네스.** 도구 관문, Skill별 한도, 제한 시간 전파, ACK 수락 확인까지 적용했다. 프로젝트 권한, 취소 경로, Agent 평가셋은 없다. 개발용 하네스는 문서 규칙만 있다. [자세히](docs/architecture.md#하네스-적용-상태)
- **지도 앱.** `KSA-MFA/ksa-platform-front-map`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`을 병합했다(`503a2e1`). AI 기능은 `map-sdk` `1.3.20-ai-poc.0`에 있고 아직 게시하지 않아 `VITE_USE_LOCAL_SDK=true`로 실행해야 보인다.
- **BVD 앱.** `dt-partner-front/ksa-platform-front-bvd`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`(`621783e`)에서 만들었고 원격에는 없다. `pnpm lint`는 원래 오류 21개·경고 2개로 실패하며 이번 변경으로 늘지 않았다.
- **로컬 확인 환경.** 2026-12-30에 `D:\dt-cloud\local-stack`(Docker Compose, `http://localhost:5100/map`)을 만들었다. 리모트 5개의 로딩과 CSS, 자산·BVD API 응답은 확인했다. 로그인 후 전체 화면은 사용자가 확인하는 중이다. 고친 뒤 다시 빌드하는 방법은 [AGENTS.md](AGENTS.md#로컬-화면-확인-환경)에 있다.

## 진행 중

없음. 단계 8 관리 화면은 코드까지 끝났고 실제 관리자 계정으로 화면을 확인하는 일이 남았다.

## 다음 할 일

- **승인 대기.** [단계 10 사용 현황과 모니터링](docs/roadmap.md#단계-10-사용-현황과-모니터링)의 결정 3가지를 정한다.
- **보류.** [Knowledge Layer 6단계 이후](docs/roadmap.md#knowledge-layer-6단계-이후--보류). 다시 시작할 조건을 적어 두었다.

1. **새 지식 카드를 감수한다.** [카드](knowledge/cards/building-license-status.md)를 읽고 남은 질문 하나를 확인한 뒤 `reviewed`를 `true`로 바꾼다. 그 전에는 답변에 쓰이지 않는다.
2. **인터넷 차단을 확인하면 로드맵 단계 6이 끝난다.** 로그인한 상태에서 인터넷을 끊고 `일조 분석이 뭐야?`에 답변과 출처가 나오는지 본다. [내용](docs/roadmap.md#단계-6-실제-환경-확인)
3. **[단계 9 MCP 시험](docs/roadmap.md#단계-9-mcp-서버-시험)의 결정 4가지를 승인받는다.** 설계안만 있고 코드는 없다.
4. 메디나 공원 목록의 첫 조회가 11초 안에 끝나는지 실제 자산 서버로 확인한다. 전에는 15초까지 기다렸지만 브라우저는 12초에 끊는다.
5. [브라우저 확인 가이드](docs/browser-check-guide.md)의 나머지 항목을 확인한다.

## 확인하지 못한 것

- 지자체별 집계에 쓰는 `municipality1`, `municipality2`가 각각 어떤 이름인지
- 공원 주변 영역 버퍼의 업무상 의미가 도보 이용권인지
- 서비스 패널 닫기의 브라우저 동작과 아랍어 문구
- `/agent/*` 관련 코드 전체의 코드 리뷰
- 전체 화면 NCBM 대시보드 위에서 채팅을 계속 쓸 수 있는지(L-9)

## 발견 사항 (고치지 않고 기록만)

- NCBM 화면 왼쪽 패널의 "Updated"는 고정된 값 `100`이다(`NcbmLicenseLeftPanel.tsx`). 집계 시각이 아니므로 Assistant의 기준 시각과 비교하면 안 된다. BVD 저장소의 일이라 고치지 않았다.
- BVD 백엔드의 `risk-ratio`는 고정된 숫자를, `correction-deadline-risk`는 2025-05-03 기준 값을 돌려준다. BVD 담당 저장소의 일이라 고치지 않았다.
- 로컬 BVD API는 로그인 쿠키 없이도 200으로 답한다(2026-12-31, `/api/building/statistics/resource`). 로컬에서 권한은 Assistant만 막는다.
- BVD 백엔드에는 권한 검사 코드가 없고 `ncbm/get`은 전체 도시를 돌려준다. 앞단 게이트웨이의 검사 범위는 확인하지 않았다.
- 프런트 `assistantTargets.ts`의 도시·위성영상 별칭이 코드에 고정되어 있다.
- `D:\dt-cloud\.ai-pocenv`는 쓰지 않는 옛 가상환경이다. 필요 없으면 사용자가 지운다.
- 초기 v3 체크포인트의 `adapter_config.json`에 옛 경로가 남아 있다. 재현 도구가 `--base`를 직접 지정하므로 영향은 없다.

## 작업 로그 (최신이 위)

### 2026-12-31 · Claude · 관리 화면 진단 정보 연결(단계 8)
- 한 일: `/inspect` 응답에 `diagnostics`(기능 상태, 카드 검수, 최근 실행, 검색 미리보기)를 추가해 이미 만든 화면과 연결했다. Knowledge Layer 6단계 이후를 보류로 적었다.
- 고친 것: 화면용 판단이 옛 조건을 써서 AST의 공원 개수가 "제한됨"으로 나올 상태였다. 채팅과 같은 `count_ready`를 쓰게 했다. Red Zone을 추가했다. 관리자 확인에 메뉴 경로를 넘겨 BVD 도시 권한이 비는 문제를 막았다.
- 바꾼 파일: `app/api/assistant_inspector.py`, `app/api/routes.py`, `app/agent/router.py`, `app/main.py`, `tests/test_serve_map_assistant.py`, 문서. 지도 앱 `AssistantDiagnostics.tsx`, `AssistantManagement.tsx`, `assistantDiagnosticsMessages.ts`.
- 검증: `unittest` 234개, SDK 타입 검사, 바꾼 폴더 lint, 지도 앱 빌드 통과. Edge에서 AST DDL과 가짜 관리자로 3개 언어 화면과 검색 미리보기를 확인했다. 코드 리뷰에서 차단은 없었고, 채팅과 다른 이유를 보여 주던 제안 4건을 고쳤다. 고친 뒤 다시 리뷰하지는 않았다.
- 실제 로그인 화면은 확인하지 않았다. 답변 경로의 조건은 같으므로 기준선은 다시 재지 않았다.

### 2026-12-31 · Claude · Knowledge Layer 관리자 검토와 승인(5단계)
- 한 일: 관리자 API `/admin/knowledge/*`와 관리 화면의 업무 정의 검토를 만들었다. 저장소를 형식 2로 올려 검토자 회원 ID와 활성 버전을 추가했다.
- 바꾼 파일: 신규 `app/api/knowledge_admin.py`, `app/retrieval/vocabulary.py`(`semantic_draft.py`에서 이동). 수정 `semantic_repository.py`, `semantic_validator.py`, `routes.py`, `main.py`, `tools/`, 테스트 2개, 문서. 지도 앱 신규 `AssistantKnowledge.tsx`, `assistantKnowledgeMessages.ts`, 수정 `AssistantManagement.tsx`, `AssistantChat.css`.
- 검증: `unittest` 233개, 정의 검사, SDK 타입 검사, 지도 앱 빌드 통과. 전체 lint는 기존과 같은 오류 300개·경고 9개이고 바꾼 파일에는 없다. Edge에서 저장소 복사본과 가짜 관리자로 수정, 충돌, 승인, 늦은 반려 거부, 저장 전 수정 보호를 확인했다. 코드 리뷰의 차단 4건과 제안을 고쳤고, 고친 뒤 다시 리뷰하지는 않았다.
- 실제 저장소를 형식 2로 올렸다. 이전 파일은 `.ai-poc/knowledge/semantic-v1.format1-backup.sqlite3`에 있다. 실제 초안은 승인하지 않았다.
- 프록시 경로를 추가한 뒤 사용자가 5100 화면이 정상임을 확인했다. 채팅 경로를 바꾸지 않아 기준선은 다시 재지 않았다.

### 2026-12-31 · Claude · Knowledge Layer 초안 검증과 저장(4단계)
- 한 일: 초안을 현재 스키마·매퍼·번역 사전과 대조하는 검증기와 개정본·검사·상태 이력 저장소를 추가했다. 이력은 색인과 다른 파일(`semantic-v1.sqlite3`)에 추가만 한다.
- 바꾼 파일: 신규 `app/retrieval/semantic_validator.py`, `app/infrastructure/semantic_repository.py`, `tests/test_semantic_repository.py`. 수정 `tools/semantic_layer.py`, `app/retrieval/semantic_generator.py`와 `schema_indexer.py`(검증기와 함께 쓰는 규칙을 함수로 분리), 문서.
- 확인: 공원 초안은 차단 0·검토 7, 건물 외곽선은 차단 0·검토 5로 저장했다. AST DDL로 검사하면 공원 컬럼의 대소문자 차이를 차단한다. 원본 초안 4개와 색인 파일은 해시가 그대로다.
- 검증: `unittest` 220개, 정의 검사 통과. 코드 리뷰에서 찾은 차단 4건(잘못된 타입의 입력에서 중단, DDL 누락, 추측을 사실로 표시, 검토 질문 삭제)과 제안을 고치고 테스트를 추가했다. 고친 뒤의 코드는 다시 리뷰하지 않았다.
- 채팅 경로는 바꾸지 않아 기준선은 다시 재지 않았다. 실시간 DB에서 만든 초안은 확인하지 않았다.

### 2026-12-31 · Codex · Knowledge Layer 업무 정의 초안 생성
- `tools/authoring/semantic_draft.py --generate`와 로컬 토큰 계산, 프롬프트, 초안 생성기, 테스트 9개를 추가했다. 기존 업무 정의와 분리해 실행별 폴더에 초안을 저장한다.
- 로컬 Qwen3.5 4B와 E5로 공원 116개 컬럼·조인 2개·행 수 지표 1개, 건물 외곽선 65개 컬럼·지표 0개를 확인했다. 서버 테스트 200개와 정의 검사 통과.
- 실제 DB, 다른 모델, 전체 도메인 일괄 생성과 번역 감수는 미검증이다. 채팅 실행 경로 변경 없이 작성 도구를 추가해 성능 기준선은 다시 측정하지 않았다.

### 2026-12-31 · Codex · Knowledge Layer 수집·검색과 SQLite
- DDL과 PostgreSQL 수집, 범위 정책, 스키마 검색과 관리 화면의 입력을 정리했다. `schema_policy.py`, `schema_repository.py`, `schema_indexer.py`, `tests/test_schema_rag.py`를 추가했다.
- 서버 테스트 191개와 정의 검사 통과. 격리한 PostgreSQL 16에서 합성 스키마의 권한, 뷰, nullable, COMMENT와 복합 키를 확인했다. 로컬 E5로 개발 DDL 문서 437개를 색인하고 재사용을 확인했다.
- 실행 중인 로컬 Qwen 서버로 개발용 기준선을 측정했다. 경로 오판 0건, 인용 13/16, 지식 답변 P95 1,870.6ms, 지도 명령 차이 0/61이다.
- 공간 타입은 합성 입력과 개발 DDL에서 확인했다. 실제 PostGIS, 운영 DB, 로그인 화면은 확인하지 않았다. 실행 중인 Assistant는 재시작하지 않았다.

### 2026-12-31 · Codex · Knowledge Layer 개발 계획
- 수집, 검색, 시멘틱 정의, 관리자 화면, 추천과 SQL 미리보기의 소스를 확인했다. 허용 목록 11개 도메인과 데이터셋 89개를 대조했다.
- 문서에 설계 선택지와 단계별 통과 조건을 기록했다. DB 접속, 모델 추론, 테스트와 평가는 수행하지 않았다.

### 2026-12-31 · Claude · 단계 6 확인과 결함 2건 수정
- 사용자 확인: S-2, L-2, V-2, F-1, F-2, L-8, R-4 정상.
- 고친 것 1: 권한이 없을 때(S-7, L-7, V-6) 지도 앱이 로그인 화면으로 이동했다. 공용 요청 코드가 모든 403을 세션 만료로 처리해서다. Assistant 요청만 403을 응답으로 받아 채팅에 안내한다. 401은 그대로 로그인 화면으로 간다.
- 고친 것 2: AST의 `asset_park`는 컬럼 이름의 대소문자가 정의와 달라 공원 통계 정의가 탈락했고, 서버가 공원 개수(R-3)를 답하지 않았다. 개수는 자산 API가 주므로 정의를 검사하지 못해도 답한다. 같은 합계를 S-1이 이미 이 검사 없이 답한다.
- 고치지 않은 것: G-1은 터미널에서 복사한 아랍어의 글자 순서가 뒤집혀 실패했다. 바른 순서로는 실제 API에서 공원 1곳과 영역을 찾는다.
- 바꾼 파일: `app/agent/knowledge_answer.py`, `app/retrieval/schema_knowledge.py`, `app/api/routes.py`, `tests/test_agent_api.py`, `tests/test_knowledge_answer.py`, 문서. 지도 앱 `map-sdk/src/services/mapAssistant.ts`.
- 검증: `unittest` 184개, 정의 검사, SDK 타입 검사, 지도 앱 빌드 통과. 403·401·503·502 처리는 가짜 서버로 확인했다. 코드 리뷰에서 R-3 수정이 `routes.py` 조건에 막히는 것을 찾아 고쳤고, 서버를 지나는 테스트를 추가했다. 기준선은 정의가 맞는 DEV DDL로 재므로 이번 분기를 지나지 않아 다시 재지 않았다.
- 재확인: 사용자가 R-3, S-7, L-7, V-6, G-1, G-2를 정상으로 확인했다.
- 남은 것: 인터넷 차단 확인. 관리 화면의 검색 미리보기는 공원 통계 정의가 탈락하면 R-3을 아직 "통계 없음"(`noMetric`)으로 보여 준다(단계 8에서 맞춘다).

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
