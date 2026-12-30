# SESSION.md — 공유 작업 기록

세션이 바뀌어도 이어서 일하기 위한 기억이다. 규칙은 [AGENTS.md](AGENTS.md)에 있다. **지금 필요한 것만 남긴다.** 로그는 최근 10개까지 두고, 오래된 것은 지운다(Git 이력에서 볼 수 있다).

## 현재 상태 (2026-12-30)

- **구현된 것.** 지도 명령, 사용법 답변, DB 설명, 공원 통계, 시설 유형별·지자체별 집계, "그중 학교만 표시" 후속 질문, 공원 주변 영역 표시, 건물 인허가 현황(BVD)과 같은 도시의 NCBM 대시보드 열기, 관리 화면. [기능 목록](README.md#주요-기능)
- **검증 상태.** 서버 테스트 156개와 정의 검사가 통과한다. `/agent/*`는 가짜 플랫폼으로 고정했다. [성능 기준선](docs/baseline.md)의 네 기준은 7-2 전에 충족했고, 그 뒤로는 다시 재지 않았다. 브라우저 확인은 R-2, R-3, R-4만 보고됐다.
- **프런트의 기존 실패.** 지도 앱 `503a2e1`에서 `pnpm lint`는 오류 300개·경고 9개로 실패한다. AI 화면 파일에는 오류가 없고, 이 브랜치가 고친 파일의 오류 수는 `develop`과 같다. `pnpm build`, map-sdk 타입 검사, 테스트 4종은 통과한다.
- **연동한 앱.** 자산 분석(asset)과 BVD의 건물 인허가 현황(NCBM)이다. BVD는 숫자에 답하고 이어서 같은 도시의 대시보드를 연다. 화면 연동은 임시 스크립트로만 확인했다.
- **하네스.** 도구 관문, Skill별 한도, 제한 시간 전파, ACK 수락 확인까지 적용했다. 프로젝트 권한, 취소 경로, Agent 평가셋은 없다. 개발용 하네스는 문서 규칙만 있다. [자세히](docs/architecture.md#하네스-적용-상태)
- **지도 앱.** `KSA-MFA/ksa-platform-front-map`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`을 병합했다(`503a2e1`). AI 기능은 `map-sdk` `1.3.20-ai-poc.0`에 있고 아직 게시하지 않아 `VITE_USE_LOCAL_SDK=true`로 실행해야 보인다.
- **BVD 앱.** `dt-partner-front/ksa-platform-front-bvd`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`(`621783e`)에서 만들었고 원격에는 없다. `pnpm lint`는 원래 오류 21개·경고 2개로 실패하며 이번 변경으로 늘지 않았다.
- **로컬 확인 환경.** 2026-12-30에 `D:\dt-cloud\local-stack`(Docker Compose, `http://localhost:5100/map`)을 만들었다. 리모트 5개의 로딩과 CSS, 자산·BVD API 응답은 확인했다. 로그인 후 전체 화면은 사용자가 확인하는 중이다. 고친 뒤 다시 빌드하는 방법은 [AGENTS.md](AGENTS.md#로컬-화면-확인-환경)에 있다.

## 진행 중

없음.

## 다음 할 일

1. **S-1, M-1, L-1, L-8을 화면에서 다시 확인한다.** Assistant를 다시 시작하고 확인한다(`.env.local`은 2026-12-30에 고쳤다). 2026-12-30에 API에서 직접 읽은 메디나 값은 학교 1,511, 병원 28, 공원 2,459, 모스크 5,126, 건물 전체 603,348(연결 41,829, 미연결 561,519)이다.
2. **새 지식 카드를 감수한다.** [카드](knowledge/cards/building-license-status.md)를 읽고 남은 질문 하나를 확인한 뒤 `reviewed`를 `true`로 바꾼다. 그 전에는 답변에 쓰이지 않는다.
3. **로드맵 단계 6(실제 환경 확인)을 진행한다.** 실제 서버와 계정이 필요하다. NCBM 화면 열기는 [가이드](docs/browser-check-guide.md)의 L-8부터 본다. [내용](docs/roadmap.md#단계-6-실제-환경-확인)
4. **도구를 고르는 방법을 정한다.** E5는 다른 질문을 가로채서 쓰지 않기로 했다. 권장안은 단어 규칙을 선언 파일로 옮기는 것이다. [측정 결과](docs/roadmap.md#7-3-측정-결과-2026-12-30). 코드를 바꾸기 전에 Assistant를 끄고 [기준선](docs/baseline.md#다시-재는-방법)을 한 번 잰다. 7-2 뒤로 아직 재지 않았다.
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

### 2026-12-30 · Claude · 단계 5 BVD 화면 연동
- 한 일: 건물 인허가 답변에 이어 "NCBM 화면에서 보여줘"라고 하면 NCBM을 열고 같은 도시의 대시보드를 연다. BVD는 공용 통로 `registerServiceControls`에 도시 선택을 등록하고, 패널을 새로 열 때 지도 앱의 연결 정보를 넘긴다. 통계 자료가 도착해야 완료로 답한다.
- 정한 것: `ncbm.selectCity`는 서버만 만드는 단계라 `registry/features.json`에 넣지 않았다. 도시는 저장된 결과에서만 가져온다. 문장이 아는 단어로만 되어 있을 때만 받아들인다.
- 달라진 동작: 인허가 답변도 결과로 저장된다. 그래서 시설 집계 → 인허가 → "그중 학교만" 순서로 물으면 시설 집계를 다시 요청하라고 안내한다. NCBM 대시보드는 다른 서비스처럼 로그인 사용자가 바뀌면 닫힌다.
- 바꾼 파일: 이 저장소의 `app/agent/`, `app/api/routes.py`, `app/tools/contracts.py`, `agent-skills/building-violation/`, `tests/test_agent_api.py`, `README.md`, `docs/`. 지도 앱의 `serviceControls.ts`, `AssistantChat/`, `messages.ts`. BVD의 `src/components/ncbm/`(`ncbmPanel.tsx` 추가, `NcbmCityGate`, `NcbmMain`).
- 검증: `unittest` 139개와 정의 검사 통과. 두 앱의 빌드·타입 검사와 바꾼 파일의 lint 통과. 지도 앱과 BVD의 실제 코드를 Edge에 함께 띄워 20개 상황을 확인했고, 일부러 망가뜨린 코드 7종을 모두 잡았다(3D 지도와 대시보드 내용은 가짜). 기준선 네 기준 충족(지도 명령 차이 0/61). 측정 뒤 후속 질문 규칙을 고쳤지만 이전 결과가 있는 요청에만 쓰여 기준선 문항과는 무관하다. 코드 리뷰 지적을 반영했다.
- 결정 필요: 단계 6 진행 방식.

### 2026-12-30 · Claude · 단계 4 지도 ACK 확인
- 한 일: 채팅이 서버가 준비한 지도 동작을 실행한 뒤, `/agent/ack`가 수락된 다음에만 완료로 표시한다. 응답을 잃으면 보고만 한 번 더 보낸다. `409`, 만료, 세션 변경, 무응답은 "완료 확인을 받지 못했다"고 알린다. 서버 코드와 API는 바꾸지 않았다.
- 바꾼 파일: 지도 앱 `feature/ai-poc`의 `map-sdk/src/services/mapAssistant.ts`, `AssistantChat/AssistantChat.tsx`, `i18n/messages.ts`(한·영·아랍어 문구 1개). 이 저장소는 문서만 고쳤다.
- 검증: 실제 채팅 컴포넌트를 Edge에 띄우고 가짜 서버와 가짜 지도 동작으로 18개 상황을 확인했다(수락 대기, 유실, 중복, 만료, 서버 오류, 무응답, 부분 실패, 취소, 닫기, 두 번 누르기, 세션 변경). 일부러 망가뜨린 코드 5종을 모두 잡았다. `pnpm build`, 타입 검사, 바꾼 파일의 lint, 기존 테스트 4종 통과. 코드 리뷰에서 막을 문제는 없었다. 이 검증 도구는 임시라 저장소에 없다. 실제 지도와 자산 앱에서는 확인하지 않았다.
- 결정 필요: 단계 5 착수.

### 2026-12-30 · Claude · 단계 3 BVD 건물 인허가 현황
- 한 일: Skill `building-violation`과 도구 `building_license_status`를 추가했다. 기존 `GET /api/building/ncbm/get`을 읽어 도시 전체와 용도별 건물 수에 한국어·영어·아랍어로 답한다. BVD 메뉴 권한을 자산과 따로 확인한다. 사용법 카드는 감수 대기로 추가했다. 기존 채팅 표를 그대로 써서 지도 앱은 고치지 않았다.
- 정한 것: 용도별 질문은 화면 첫 차트처럼 연결된 건물을 센다. 부정하는 말이 있으면 미연결 건물을 센다. 도시는 질문에 적힌 것만 쓴다. 건수·연도·구역별 질문은 다른 숫자로 답하지 않고 기존 경로로 보낸다.
- 바꾼 파일: `agent-skills/building-violation/`, `app/tools/`, `app/agent/`, `app/api/routes.py`, `app/main.py`, `.env.example`, `knowledge/cards/building-license-status.md`, `evaluation/`, `tests/`, `README.md`, `docs/`, `SESSION.md`.
- 검증: `unittest` 134개 통과. 기준선 네 기준 충족(지도 명령 61건은 인자까지 일치). 실제 모델과 가짜 플랫폼으로 조립한 서버에 질문 11개를 보내 예상대로 끝났다. 코드 리뷰에서 나온 반대 숫자와 가로채기 결함을 고쳤다. 실제 BVD 서버, 실제 계정, 브라우저는 확인하지 않았다.
- 다음에 할 일: 위 "다음 할 일".
- 결정 필요: 새 지식 카드 감수.

### 2026-12-30 · Claude · 단계 2 권한과 도구 실행
- 한 일: 도구 권한 확인을 `RunContext.call_tool` 한곳으로 모으고 Skill의 `limits`와 남은 시간을 실제로 적용했다. 기존 답변 경로도 답을 만들기 전에 Skill을 확정한다. 플랫폼 API 읽기를 `app/tools/platform_api.py`로 합쳤다. `/agent/run`이 추론 자리를 비운 뒤 응답하게 했고, `map-control`이 `map.showGeoJson`을 쓰지 못하게 했다. 프로젝트 권한은 출처가 정해지지 않아 다음 후보로 옮겼다.
- 달라진 동작: 자산 서버가 늦으면 `503` 대신 `504`로 끝난다. 볼 수 없는 도시의 자산 질문은 `failedStep`이 `skill-check`다. 공원 목록은 15초 대신 최대 11초를 기다린다. `/plan` 계약은 그대로다.
- 바꾼 파일: `app/agent/`, `app/api/routes.py`, `app/main.py`, `app/tools/`, `agent-skills/asset-analysis/manifest.json`, `tests/test_agent_api.py`, `README.md`, `docs/`, `SESSION.md`.
- 검증: `unittest` 125개 통과. 기준선 네 기준 충족(지도 명령 61건은 인자까지 일치). 실제 모델과 가짜 플랫폼으로 조립한 서버에 질문 6개를 보내 모두 예상대로 끝났다. 코드 리뷰 지적을 반영했다. 실제 자산 서버, 실제 계정, 브라우저는 확인하지 않았다.
- 다음에 할 일: 위 "다음 할 일".

### 2026-12-30 · Claude · 단계 1 기준선 고정
- 한 일: `/agent/run`·`/agent/ack`·`/plan` 호환 테스트 24개와 기준선 측정 도구를 추가하고 새 기준선을 쟀다. BVD 결정 3건을 로드맵에 적었다. 서버 코드는 바꾸지 않았다.
- 바꾼 파일: 새 파일 `tests/test_agent_api.py`, `tools/evaluation/baseline.py`, `docs/baseline-rows-20261230.json`. 수정 `docs/{baseline,roadmap,architecture,learning-guide}.md`, `tools/README.md`, `AGENTS.md`, `SESSION.md`.
- 검증: `unittest` 114개 통과. 서버 코드를 일부러 망가뜨린 9가지를 테스트가 모두 잡았다. 기준선 3회 측정에서 답과 계획이 같았다. 프런트 lint는 기존 오류로 실패, 빌드·타입 검사·테스트 4종은 통과. 코드 리뷰 지적은 서버의 기존 동작 1건(발견 사항)을 빼고 반영했다. 실제 계정과 브라우저는 확인하지 않았다.
- 다음에 할 일: 위 "다음 할 일".
- 결정 필요: 단계 2 착수.

### 2026-12-30 · Claude · 지속 발전 로드맵, BVD 연동 계획, 하네스 점검
- 한 일: 로드맵에서 MVP 구분을 없애고 단계 6개와 다음 후보로 다시 썼다. BVD 프런트·백엔드 코드를 읽고 데이터 연동(단계 3)과 화면 연동(단계 5) 계획을 넣었다. 제품·개발용 하네스의 적용 상태를 정리했다. 코드는 바꾸지 않았다.
- 바꾼 파일: `docs/{roadmap,architecture,learning-guide,browser-check-guide}.md`, `AGENTS.md`, `SESSION.md`.
- 검증: `unittest` 90개 통과. 레지스트리·지식 카드·업무 정의·잠긴 평가셋 해시 통과. Markdown 59개의 로컬 링크와 앵커 184개 이상 없음. BVD는 코드와 DDL만 읽었고 서버·브라우저·실제 DB는 실행하지 않았다. 코드 리뷰도 하지 않았다.
- 다음에 할 일: 위 "다음 할 일".
- 결정 필요: 단계 1 착수, BVD 첫 범위·도시 권한·지원 도시.

### 2026-12-30 · Claude · 문서를 현재 기준으로 정리
- 한 일: 끝난 작업 기록과 낡은 설계 문서를 지우고 학습 가이드, 구조와 설계 이유, 로드맵, 기준선으로 다시 썼다. AGENTS.md에 "공부와 사업을 함께 하는 프로젝트" 원칙을 넣었다.
- 바꾼 파일: `AGENTS.md`, `SESSION.md`, `README.md`, `docs/`, `knowledge/README.md`, `tools/README.md`, `evaluation/README.md`, `data/README.md`, `data/MANIFEST.md`, `app/retrieval/schema_retrieval.py`(주석만).
- 검증: `unittest` 90개 통과. 레지스트리·지식 카드·업무 정의·잠긴 평가셋 해시 검사 통과. Markdown 59개의 로컬 링크와 앵커 177개 이상 없음. 학습 가이드의 모델 불필요 실습 명령을 PowerShell에서 실행했다. 모델 서버, 실제 계정, 브라우저는 실행하지 않았다.
- 다음에 할 일: 위 "다음 할 일".
- 결정 필요: 로드맵 단계 1 착수.

## 로그 양식

```markdown
### YYYY-MM-DD · Claude | Codex · 한 줄 제목
- 한 일:
- 바꾼 파일:
- 검증(실행한 것만): 명령 → 결과
- 다음에 할 일:
- 결정 필요:
```
