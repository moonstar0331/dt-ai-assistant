# E-38 Digital Twin AI Agent MVP 보완·검증 계획

**상태 · 단계 1 승인 대기.** 2026-12-22 기준 저장소의 코드·API 명세·DDL을 대조했다. 이 계획은 기존 E-38 구현을 검증하고 보완하는 데 쓰며, 구현과 실제 환경 접속은 해당 단계 승인 후 진행한다. [목표 아키텍처와 개발 제약](dt-ai-agent-development-plan.md) · [P0~P6 구현 기록](dt-ai-agent-implementation-plan.md)

## 1. 목표와 범위

승인된 사용자가 “메디나 시설 유형별로 집계해 줘”를 입력하면 기존 자산 통계 API를 이용해 유형별 합계를 표로 보여 준다. 이어 “그중 학교만 표시”라고 하면 같은 범위의 이전 결과를 확인하고 Map SDK에서 학교 필터를 적용한다. SDK 실행 성공과 서버의 성공 ACK 수락을 확인한 뒤 완료를 표시한다.

MVP는 기존 Single Agent + Multiple Skills, 결정론적 자산 워크플로, Python 서버, React·Cesium Map SDK, 로컬 Qwen3.5-4B와 E5를 사용한다. 기존 지도 명령, 사용법 답변·출처, 추천 질문, 스키마 설명과 관리 화면의 회귀를 함께 확인한다. `/plan` 요청·응답과 404 호환 경로, `/suggestions`, `/inspect`, 자산 API 계약을 유지한다. [실행 환경과 API](../README.md)

실행 범위는 로컬 PoC다. Gateway·Helm·배포 변경, 운영 데이터 쓰기, DB 마이그레이션·권한 변경, 신규 의존성, 외부 모델·MCP, 자동 외부 전환, Multi-Agent, 공통 프레임워크, Redis/Valkey는 별도 결정을 거치는 후속 범위다. 런타임 Skill은 `agent-skills/`에서 관리하며 개발용 Skill은 제품에서 로드하지 않는다.

## 2. 현재 구현과 보완 지점

| 책임 | 확인한 코드 | MVP에서 보완할 지점 |
| --- | --- | --- |
| Agent Harness·Run State | `AgentRunner`와 자산 워크플로가 있다. 단계 6개, 도구 호출 4회, 30초 예산을 단계 진입 시 확인한다. 취소는 실행기 내부에 있다. | 기존 단계 구조에 남은 시간을 전달한다. Agent 응답 준비와 브라우저 실행·ACK 완료를 구분한다. [Runner](../app/agent/runner.py) · [워크플로](../app/agent/workflows/) |
| Model Gateway | `ModelGateway.complete()` 인터페이스, `llama.cpp` 루프백 연결, 로컬 E5 인코더가 있다. | 현재 Provider를 유지하고 시간 예산·실패 응답·오프라인 실행을 검증한다. [Gateway](../app/llm/gateway.py) · [로컬 생성](../app/llm/llama_server.py) · [임베딩](../app/llm/embeddings.py) |
| Knowledge Layer | 감수 카드 20장, 개발 DDL 또는 PostgreSQL 카탈로그 수집, 도메인 시맨틱 정의가 있다. 활성 스냅샷을 검색·추천·관리 화면에서 공유한다. | 실제 읽기 소스에서 테이블·컬럼·권한을 확인한 뒤 승인된 도메인을 연결한다. 수집할 수 없는 근거에는 상태에 맞는 안내를 반환한다. [지식 답변](../app/agent/knowledge_answer.py) · [스키마 수집](../app/infrastructure/live_schema.py) · [관리 화면](../app/api/assistant_inspector.py) |
| Skill Registry·Tool Executor·Policy | `map-control`, `platform-guide`, `data-info`, `asset-analysis`가 있다. 자산 도구는 호출 전에 Skill 허용 범위를 검사한다. 기존 플래너 경로는 처리 후 실제 Skill을 식별하고 지도 단계를 검사한다. | Native Tool 실행 전에 등록 여부, Skill의 승인된 도구, 사용자·프로젝트 범위, 입력·크기·시간 한도를 함께 확인한다. 기존 플래너 검증을 재사용한다. [Skill 로딩](../app/agent/skills.py) · [도구 계약](../app/tools/contracts.py) · [기존 경로](../app/agent/router.py) |
| 인증·결과 저장소 | Assistant가 플랫폼 세션의 승인 상태, 도시, 자산 메뉴 읽기 권한을 확인한다. 결과는 사용자·도시에 연결하고 ACK는 사용자·실행·액션에 연결한다. 공원 검색 캐시는 도시 단위다. | 서버가 검증한 프로젝트 범위를 결정하고 결과 재사용·캐시·ACK에도 적용한다. 이 범위를 판정할 신뢰 가능한 권한 API 또는 필드는 확인이 필요하다. [HTTP·세션 검증](../app/api/routes.py) · [도시 권한](../app/tools/park_statistics.py) · [결과 저장소](../app/agent/results.py) · [공원 캐시](../app/tools/asset.py) |
| 지도·채팅 | `/agent/run` 우선 호출, 404 시 `/plan` 전환, JSON 단계 검증·실행이 있다. 자산 후속 액션은 ACK를 보내지만 UI는 수락 응답을 기다리지 않는다. `revision`은 일부 Assistant 지도 변경만 반영한다. | 현재 지도·세션과 액션 전제 조건을 다시 확인한 뒤 실행한다. Agent 액션은 서버가 성공 ACK를 수락한 경우에만 완료로 표시한다. [API 클라이언트](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/services/mapAssistant.ts) · [채팅 실행](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/AssistantChat.tsx) · [SDK 단계 검증](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantPlan.ts) |

## 3. 기존 API와 데이터 재사용

| 계약 | 사용 방식과 확인 범위 |
| --- | --- |
| `GET /api/get/user-context` | Spring Gateway와 인증 서비스의 기존 로그인 경로를 재사용한다. 요청 본문과 모델 출력을 사용자·프로젝트 권한의 근거로 사용하지 않는다. 확인한 Gateway 설정의 Assistant 연결은 미구성 상태이며, 로컬 Vite 프록시에 경로가 있다. [인증 API](../../KSA-MSA/ksa-platform-back-auth/src/main/java/com/api/ksa/authservice/controller/UserController.java) · [Gateway 인증](../../KSA-MSA/ksa-platform-back-gateway/src/main/java/com/api/ksa/apigatewayservice/filter/AuthorizationHeaderFilter.java) · [Vite 프록시](../../KSA-MFA/ksa-platform-front-map/vite.config.ts) |
| `GET /api/asset/statistics` | 시설 유형별 합계와 `by_municipality`에 재사용한다. 도시·시설 유형을 검증하고 지자체별 템플릿의 행은 최대 20개로 제한한다. 실제 계정으로 같은 도시의 자산 화면과 건수를 대조한다. [자산 API](../../asset-analysis/partner-back-asset/src/main/java/com/partner/assetanlsservice/controller/AssetController.java) · [템플릿](../app/tools/asset.py) |
| 조회용 `POST /api/asset/list` 및 `GET /api/asset/buffer` | 공원 목록 응답에서 이름·식별자·분류만 선별한다. 버퍼는 해당 공원의 분류에 따른 300m 또는 800m 고정 GeoJSON으로 검증한다. 임의 반경 집계, 선택한 객체 기반 분석은 별도 검증이 필요한 후보로 둔다. 기존 일조·지형·가시권은 등록된 SDK 도구와 화면 입력 흐름을 유지한다. [자산 매퍼](../../asset-analysis/partner-back-asset/src/main/resources/mapper/AssetMapper.xml) · [지도 레지스트리](../registry/features.json) · [GeoJSON 표시](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/managers/GeoJsonManager.ts) |
| PostgreSQL 카탈로그·시맨틱 정의 | 읽기 전용 메타데이터 수집과 승인된 도메인 정의를 재사용한다. `/inspect`의 SQL은 미리보기다. 실제 건수는 승인된 기존 API·템플릿 경로로 제공한다. [카탈로그](../app/infrastructure/postgres_schema.py) · [시맨틱 정의](../knowledge/semantics/domains/) · [SQL 미리보기](../app/api/assistant_inspector.py) |

저장소 DDL의 `CREATE TABLE` 이름을 수집 허용 목록 89개와 정확히 대조한 결과다. 이는 소스 스냅샷 비교 수치다.

| 스냅샷 | 전체 일치 | 공원 | 시설 |
| --- | ---: | ---: | ---: |
| DEV | 89/89 | 10/10 | 3/3 |
| AST | 32/89 | 0/10 | 0/3 |
| STAGE | 88/89 | 10/10 | 3/3 |
| PROD | 2/89 | 0/10 | 0/3 |

AST 스냅샷에는 `pf_asset_park` 등 `pf_asset_*` 테이블이 있고 Assistant 수집 허용 목록과 두 자산 백엔드 소스의 매퍼에는 `asset_*` 이름이 남아 있다. 이름 불일치는 이전 `no_source` 보고와 일치한다. 실제 환경의 DB 소스, 적용된 마이그레이션, 조회 계정 권한, 자산 서비스의 배포 매퍼 버전은 별도로 확인한다. 해당 환경에서 유효한 관계가 검증되면 승인된 논리 테이블과 물리 테이블을 명시적으로 연결한다. [수집 범위](../knowledge/schema/scope.json) · [AST DDL](../../KSA-MSA/ksa-platform-db/schema/ast/platform.sql) · [테이블 전환](../../KSA-MSA/ksa-platform-db/migrations/20261216_asset_pf_prefix/README.md) · [브라우저 이슈 기록](../SESSION.md)

## 4. 실행 경계와 인터페이스 제안

1. **요청 범위.** `session_verifier`가 얻은 검증된 신원과 도시 권한에 서버에서 확인한 프로젝트 범위를 결합한다. 프로젝트 범위 확인에 실패하면 해당 범위를 필요로 하는 조회·후속 도구를 중단한다. 결과와 ACK는 같은 실행 범위에서만 사용한다. 범위가 갱신되거나 결과가 만료되면 다시 확인한다. 프로젝트 간 가시성이 같다는 근거가 없으면 도시 공용 캐시에 의존하지 않는다.
2. **Native Tool 호출.** 개념상 도구 호출은 `tool ID`, 검증된 `args`, 요청 범위, `remaining time`을 받는다. 기존 `RunContext.call_tool()`과 `ToolContract`를 활용해 등록 도구·Skill 승인·현재 권한의 교집합을 확인한다. 지도 단계는 현재 카탈로그와 등록된 인자 계약을 재검증한다. 스킬 문서와 RAG 결과는 참고 데이터로 취급한다. 모델에게 JavaScript·SQL·Shell 실행 도구를 제공하지 않는다.
3. **지도 실행.** 현재 `/agent/run`의 `result`, `actions`, `runId`와 `/agent/ack`의 `runId`, `actionId`, `status`를 활용한다. 기존 `/plan` 본문과 응답은 그대로 사용한다. Agent가 준비한 지도 동작은 SDK가 처리하며, 동시에 같은 액션이 두 번 적용되지 않도록 실행 식별자를 확인한다. SDK 실패·취소·부분 실행을 그대로 표시하고, ACK 전송 실패 시 완료 확인 대기로 표시한다. ACK 응답 유실을 확인하기 위해 지도 동작을 다시 실행하지 않는다. 기존 중복 ACK의 `409`만으로 성공을 확정하지 않는다.
4. **데이터와 모델.** 결과 저장소에는 후속 처리용 집계값·식별자만 기간을 정해 유지한다. 관측에는 단계, 시간, 오류 유형만 쓰고 입력 문장·추론 원문·인증 정보를 남기지 않는다. 현재 모델과 임베딩은 로컬로 실행한다. 모델 실패는 사용자 안내로 처리하며 외부 모델·MCP 호출이나 외부 자동 전환을 연결하지 않는다.
5. **향후 SQL 실행 검토.** 현 MVP의 정형 조회는 기존 API와 검증된 템플릿으로 제한한다. 별도 승인 후 SQL이 필요한 경우 읽기 전용 계정·트랜잭션, 승인된 뷰·컬럼·함수, 단일 읽기 질의 검사, 파라미터 바인딩, 서버에서 강제한 프로젝트 범위, 시간·행·응답 크기 한도를 함께 설계한다. 실행 기능은 지금의 메타데이터 수집과 분리해 검증한다.

## 5. 승인 후 구현 단계와 파일 계획

| 단계 | 작업 및 변경 후보 | 다음 단계로 넘어갈 조건 |
| --- | --- | --- |
| **1. 기준선 고정** | 현 소스에서 서버·프런트 기존 검증을 실행하고 P0 개발·회귀 결과를 대조한다. `tests/test_serve_map_assistant.py`에서 `/agent/run`, `/agent/ack`, `/plan` 호환성을 고정하는 검증을 필요한 범위에서 추가한다. | 기존 실패와 신규 실패를 구분한 기준선 기록을 남긴다. 대표 입력과 404 호환, JSON 응답과 기존 오류 코드를 재현한다. |
| **2. 권한·도구 실행** | `app/api/routes.py`, `app/tools/contracts.py`, `app/agent/{skills,runner,results,router}.py`, `app/tools/asset.py`의 기존 경계에 프로젝트 검증, 등록 도구·Skill 확인, 남은 실행 시간 전달을 연결한다. 관련 `agent-skills/*/manifest.json`의 승인 범위를 점검한다. | 허용된 호출만 실행한다. 미확인 프로젝트, 다른 범위의 결과·캐시, 만료 결과, 미등록 도구, 범위 밖 인자, 시간·크기 초과를 차단하거나 정해진 오류로 처리한다. |
| **3. 지도 ACK 확인** | `map-sdk/src/components/shell/AssistantChat/{AssistantChat.tsx,assistantRun.ts,assistantPlan.ts}`와 `map-sdk/src/services/mapAssistant.ts`에서 현재 세션·지도와 SDK 실행 결과를 연결한다. 필요할 때만 서버의 기존 ACK 처리와 `ActionLedger`를 보완한다. | 정상 요청은 성공 ACK 뒤 완료로 표시한다. 취소·부분 실패·세션 변경·ACK 유실·중복 요청에서 완료를 잘못 표시하거나 액션을 재실행하지 않는다. `/plan` 호환 동작을 다시 확인한다. |
| **4. 스키마·브라우저 인수** | 실제 읽기 소스와 매퍼를 확인한 뒤 승인 범위에서 `knowledge/schema/scope.json`, `knowledge/semantics/domains/`, `app/infrastructure/{schema_scope,live_schema}.py`, `app/api/assistant_inspector.py`를 보완한다. 검증 결과를 브라우저 가이드와 작업 로그에 기록한다. | 승인된 개발 계정에서 기존 자산 화면의 건수와 Agent 집계가 일치하고, 같은 스키마 버전이 설명·추천·ERD에 반영된다. 미수집·권한 없음은 안내로 처리한다. 오프라인 핵심 AI 기능과 외부 전환 없는 실패를 확인한다. |

표의 프런트 경로는 `KSA-MFA/ksa-platform-front-map/` 기준이다. 단계 3의 `map-sdk/src/services/mapAssistant.ts`는 `AssistantChat/` 밖에 있는 기존 API 클라이언트이므로 변경 전에 해당 파일 범위를 포함해 승인받는다. 나머지 경로는 `dt-ai-assistant/` 기준이다. DB 접근 범위 또는 설정 변경이 필요한 경우 실제 수정 전에 대상 소스와 변경 계획을 승인받는다.

## 6. 테스트, 평가 및 인수

| 검증 | 실행과 합격 기준 |
| --- | --- |
| 서버 회귀 | `python -m unittest discover -s tests -p "test_*.py"`를 기존 프로젝트 가상환경에서 실행한다. 기존 테스트 90개와 승인 후 추가한 단계별 검증이 통과해야 한다. 현 HTTP 오류 코드, 기존 `/plan` 응답, 404 호환 동작을 확인한다. |
| 개발 평가 | P0와 같은 입력으로 분기 오판 **0/30**, 정답 카드 인용 **13/16 이상**, 지식 답변 **P95 6초 이하**, 기존 계획 회귀 **61건의 결과 동일**을 확인한다. P0에 기록된 기존 오류 케이스도 비교에 포함한다. 잠긴 최종 평가셋 사용은 별도 지시를 따른다. [P0 기준선](e38-p0-baseline.md) · [평가 자료 안내](../evaluation/README.md) |
| 권한과 실행 한도 | 모의 세션·자산 API로 허용·거부·권한 변경, 프로젝트 간 결과 격리, 만료, 도구 한도, 로컬 모델 장애를 확인한다. 권한 확인이 실패한 경우 데이터 요청과 지도 액션이 실행되지 않아야 한다. |
| 프런트·브라우저 | 프런트 변경 단계에서 `pnpm lint`, `pnpm build`와 필요한 SDK 검증을 실행한다. 실제 브라우저에서 집계 → 학교 필터 → ACK를 확인하고, 기존 지도 명령·사용법 답변·추천 질문·관리 화면을 재검증한다. 공원 버퍼는 화면 표시와 실패 안내를 확인한다. [브라우저 시나리오](browser-check-guide.md) |
| 실제 환경 인수 | 승인된 개발 계정과 읽기 전용 소스에서 확인한다. 권한 있는 도시의 집계와 자산 화면을 대조하고, 권한 없는 계정에서 도구 실행이 차단되는지 검증한다. 스키마 소스·버전·미수집 여부를 기록한다. 환경 접근이 없으면 해당 조건을 미검증으로 남긴다. |

각 단계가 끝나면 변경 파일, 실행 명령과 실제 결과, 미검증 항목과 이유, 다음 단계, 저장소별 한국어 커밋 메시지 제안을 `SESSION.md`에 기록하고 보고한다. 현재 문서의 기준선 수치는 이전 P0 기록과 이번 정적 조사에서 확인한 값이다. 이번 문서 작성 단계에서는 서버 테스트, 실제 계정·DB와 브라우저 검증을 실행하지 않았다.

## 7. 승인 및 확인이 필요한 사항

| 사항 | 확인 방법과 결정 |
| --- | --- |
| **단계 1 착수** | 사용자가 범위와 인수 기준을 승인하면 기존 테스트부터 실행하고 현재 기준선을 확정한다. 이후 단계도 순서대로 승인받는다. |
| 프로젝트 권한 계약 | 신뢰할 수 있는 프로젝트 식별자, 멤버십·읽기 권한의 공식 조회 출처와 상태 변경 시점을 확인한다. 확인 전에는 프로젝트 범위가 필요한 기능의 인수를 보류한다. |
| AST 소스·매퍼·권한 | 대상 스냅샷과 배포 매퍼, 읽기 계정의 가시 범위, `pf_*` 매핑을 대조한다. 이름 일치만으로 집계 의미나 실제 접근 가능 여부를 확정하지 않는다. |
| ACK 및 지도 상태 | 액션 성공과 ACK 응답을 각각 확인한다. 사용자가 직접 바꾼 도시·레이어 상태가 후속 질문에 영향을 줄 때 SDK 상태를 어떻게 검증할지 확인한다. 프로젝트나 이전 결과의 유효성을 다시 판단할 수 없으면 조회부터 다시 요청한다. |
| 공간 분석 범위 | 고정 공원 버퍼를 별도 시나리오로 검증한다. 임의 반경 집계, 선택 객체 기반 분석, 지형 위 폴리곤 표시 등은 대상 API·SDK 계약과 지리 좌표·단위·경계 테스트를 확인한 뒤 착수 여부를 정한다. |
