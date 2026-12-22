# E-38 P0 · 결정 기록, API·UI 확인, 기준선

- 일자: 2026-12-21
- 상위 계획: [dt-ai-agent-implementation-plan.md](dt-ai-agent-implementation-plan.md)
- 범위: 읽기와 측정만. `app/`, `tools/`, 프론트, 설정은 수정하지 않았다.

## 1. 결정 (승인됨)

D-1 메모리 TTL `ResultStore`(Redis/Valkey는 후속 P8), D-2~D-7 제안대로. 상세는 계획서 9장.

## 2. 자산 API 확인 (`dt-partner-back/ksa-platform-back-asset`)

| 엔드포인트 | 입력 | 응답(`ResultDto`: `code`, `msg`, `data`) | 비고 |
|---|---|---|---|
| `GET /api/asset/statistics` | `amanaCode`(필수), `assetType`(선택: school·hospital·park·mosque, 그 외 `invalid assetType`) | `assetType` 없음: `[{assetType:"School"\|"Hospital"\|"Park"\|"Mosque", originalla, municipality2, municipality1, cnt}]` **지자체 단위 행**. 있음: `assetType`이 **분류 코드**(공원의 계획 공원은 `"99"`)인 같은 모양의 행 | 유형별 합계는 행의 `cnt`를 `assetType`별로 합산해야 한다. 기존 `park_statistics.py`와 같은 방식이다. |
| `POST /api/asset/list` | `{"amanaCode": "..."}` | `data` = `{school:[…], hospital:[…], park:[…], mosque:[…]}` | 항목은 `AssetsDto` **전체 컬럼**(약 170개)이다. `geom`, `pointGeom`, `createdUser`, `lastEditedUser`, 유지보수·가중치 컬럼을 포함한다. |
| `GET /api/asset/buffer` | `type`(park만), `amanaCode`, `unqId` | `{assetBuffer: <문자열>}` | 공원 보행 버퍼 한 건 |

- 서비스 자체에는 인증 코드가 없다. 인증은 게이트웨이/호스트가 담당하며 Assistant는 기존처럼 사용자 JWT 쿠키를 전달한다.
- 호출 경로: 프론트는 `/dtcloud-partner/asset/api/asset/*`를 쓴다. 호스트 nginx의 파트너 프록시는 `KSA_PARTNER_PROXY=true`인 STAGE/PROD에서만 내용이 있다. 현재 PoC는 `--asset-stats-url`로 인증 서버와 같은 출처의 주소를 직접 지정하며, `/list`도 같은 방식으로 지정해야 한다(`park_statistics.py`처럼 같은 출처·경로 접미사 검사 필요).
- 게이트웨이 yaml은 읽지 않았다(시크릿 규칙). 라우트는 프론트·README 기술로만 확인했다.

### 계획 반영 사항
1. **`/list`는 그대로 `ResultStore`에 넣지 않는다.** 필요한 필드(`unqId`, 이름 `parksandrecreationName*`, `assetName`, 분류·지자체 등)만 허용 목록으로 투영하고, `createdUser`·`lastEditedUser`·`geom` 등은 버린다. 건수와 크기 상한을 둔다. P3 설계에 이미 있는 "큰 geometry는 `resultId`로만 참조"를 구체화한 것이다.
2. 도시 단위 유형별 집계는 `/statistics`(`assetType` 없음) 한 번으로 충분하다. `/list`는 목록 조회가 필요할 때만 호출한다.
3. 공원 건수에는 계획 공원이 포함되고 고유 공원 수와 다를 수 있다는 기존 안내 문구(`format_count`)를 유형별 표에도 그대로 적용한다.
4. 분류 코드(`"99"` 등)의 의미는 이번에 확인하지 못했다. 분류별 집계는 MVP 범위에서 제외한다.

## 3. 프론트 구조 확인 (`map-sdk/.../AssistantChat/`)

- `AssistantChat.tsx` 409줄. 메시지 모델은 텍스트 + `options`(번호 목록) + `knowledge`(출처·서비스 열기)뿐이며 **표·차트 렌더링은 없다.** P3에서 메시지 타입과 렌더링을 추가해야 한다.
- 응답 파서 `parsePlanReply`는 decision 6종(`plan`, `ask_user`, `refuse`, `no_action`, `answer`, `no_answer`)의 키 집합을 정확히 비교한다. `/plan` 응답을 확장하지 않고 **새 `/agent/run` 응답용 파서를 별도로 추가**한다(D-3 일치).
- 실행기 `runPlan`/`createPlanApp`은 `asset.selectCity`, `asset.setFacilityType`, `service.open` 단계를 이미 처리한다. 따라서 MVP 후속 질문("그중 학교만 표시")은 **새 지도 도구 없이** `service.open → asset.selectCity → asset.setFacilityType(school)` 단계를 `actions`로 반환하면 된다. 계획서의 `highlight_assets(resultId)`는 MVP에서 제외한다(후속).
- 서버로 가는 ACK: 현재 `StepResult`는 클라이언트 안에만 있다. `/agent/ack` 호출은 `executePlan` 종료 지점에서 추가한다. 이 변경은 `AssistantChat.tsx`와 `services/mapAssistant.ts`에 한정된다(`mapAssistant.ts`는 이번에 읽지 않았다. P3 착수 전에 확인).
- `mapContext`: 현재 `planPayload`가 만드는 `state`에는 extent·선택 객체·표시 레이어가 없다. 지도 범위 기반 질문은 MVP 밖이므로 `mapContext`는 P4에서 `revision`, `selectedCity`, `previousResultId` 정도로 최소화할 수 있다.

## 4. 기준선 (개발 입력만, 로컬 Qwen3.5-4B)

측정: 스크래치 스크립트가 기존 평가 도구의 입력 검증(SHA-256)과 루프백 서버 헬퍼를 가져와 `create_plan` 경로를 호출했다. 기존 평가 도구는 보고서를 `"x"` 모드로 열어 재실행할 수 없어 사용하지 않았다. 잠긴 최종 평가셋(`test.jsonl`, `test-p4.jsonl`)은 읽지 않았다. 행별 결과는 [e38-p0-baseline-rows.json](e38-p0-baseline-rows.json)에 있고, P1·P2의 "동작 불변" 비교 기준이다.

| 항목 | 결과 |
|---|---|
| 정적 검사 | 카드 20장 일치, 레지스트리 33개(wired 19·discovered 14), P4 잠금 해시 일치 |
| 단위 테스트 | `unittest` 90개 통과(약 31초) |
| 개발 질문 30건 분기 오판 | 0건 |
| 정답 카드 인용(정답 있는 16건) | 13/16 (미인용: kd-003, kd-013, kd-015 — 모두 `no_answer`). 직전 보고서 E-25.3b는 12/16, 기준 8은 12 이상 |
| 지식 답변 지연(n=13) | P50 1,478 ms · P95 2,169 ms (기준 6초 이하) |
| 계획 회귀 61건 | `plan` 53 · `ask_user` 3 · `no_action` 2 · `invalid_reply`(HTTP 502) 3 |
| 계획 지연(모델 호출 59건) | P50 1,342 ms · P95 1,969 ms. 모델 호출 없음(2건) P50 2.7 ms |
| 최대 단일 요청 | 2,245 ms |

참고:
- 회귀 61건의 502 세 건(pr-009, pr-018, pr-022)은 직전 보고서 E-25.3b에도 같은 502로 기록되어 있다. 이번 변경 범위의 새 문제가 아니라 **기존 동작**이며 P1·P2에서 "동일해야 하는 값"에 포함한다. 원인은 분석하지 않았다.
- 정답 인용 수가 12→13으로 달라진 이유는 확인하지 않았다(seed 고정이라도 카드·코드가 보고서 작성 이후 바뀌었을 수 있다).
- 측정 시 llama-server는 스크립트가 시작하고 종료했다. 측정 중 GPU에는 다른 프로세스(ollama)가 이미 4~5GB를 쓰고 있었고 건드리지 않았다.
- 숫자는 단일 실행이다. 분산은 측정하지 않았다.
- 합격 목표치(계획서 7장)는 이 기준선을 하한으로 둔다: 분기 오판 0, 인용 13/16 이상, 지연 P95 6초 이하, 회귀 61건 결과 동일.

## 5. P0 이후 계획 보정

| 항목 | 변경 |
|---|---|
| P3 | `/list` 응답은 허용 목록으로 투영하고 건수·크기를 제한한다. 채팅에 표(·차트) 메시지 렌더링을 추가한다. `--asset-list-url` 설정이 필요하다(의존성 아님, 설정 추가). |
| P4 | 후속 질문 Action은 기존 `service.open`·`asset.selectCity`·`asset.setFacilityType` 단계를 재사용한다. `highlight_assets`는 후속으로 미룬다. `mapContext`는 최소 필드로 시작한다. |
| 테스트 기준 | 위 4장 기준선 값 |

## 6. 미확인 / 다음 단계 입력

- `services/mapAssistant.ts`, `assistantPlanDeps.ts`의 요청·세션 처리 상세(P1 프론트 변경 전 확인)
- 분류 코드의 의미, `/list` 응답의 실제 크기(도시당 건수·바이트). 실제 API 호출은 하지 않았다.
- 게이트웨이를 통한 `/list` 접근 권한(메뉴 권한과 도시 범위가 서버에서 어떻게 강제되는지)
