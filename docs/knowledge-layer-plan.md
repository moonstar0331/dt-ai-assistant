# Knowledge Layer 고도화 개발 계획

2026-12-31 · 로컬 PoC · [현재 진행 상태](roadmap.md)

## 목표와 첫 단계

관리자가 허용한 DB 구조에서 업무 정의 초안을 만들고, 근거와 검증 결과를 보면서 수정·승인한다. Agent는 질문 시점에 승인된 정의를 검색해 기존 플랫폼 도구를 먼저 선택한다. 승인된 정의와 실행 경로가 모두 있는 질문만 데이터 분석에 추천한다.

첫 검증 대상은 공원 집계와 행정구역 조인이다. 기존 매퍼와 API 결과를 대조할 수 있고, 공원 한 곳이 여러 행으로 집계될 수 있어 업무 판단과 구조 검증을 구분하기 좋다. 두 번째 대상은 건물 도메인이다. 기존 지표가 없는 상태에서 추론을 보류할 수 있는지 확인한다.

## 1. 현재 구현과 차이

소스와 저장소 파일을 확인했다. 허용 목록에는 11개 도메인, 89개 테이블이 있고 도메인 JSON에는 데이터셋 89개가 있다. 명시적 조인 2개와 지표 1개는 모두 공원 도메인에 있다. 실제 연결 DB의 개수나 DB 자체의 FK 개수를 뜻하지 않는다. 감수 표시가 있는 지식 카드는 20개다.

| 영역 | 현재 구현 | 추가할 기능 |
| --- | --- | --- |
| 실행 구조 | Python HTTP 서버의 [routes](../app/api/routes.py) → [AgentRunner](../app/agent/runner.py) → [router](../app/agent/router.py) → Skill별 워크플로. Skill이 도구와 단계·시간 한도를 제한하고 [ToolExecutor](../app/tools/executor.py)가 앱별 권한·입력·응답을 검사한다. 지도 액션은 ACK로 수락을 확인한다. | 단일 Agent와 기존 Skill을 유지한다. 새 분석도 동일한 관문과 결과 검사를 거친다. |
| Local LLM | [ModelGateway](../app/llm/gateway.py)와 [LlamaServer](../app/llm/llama_server.py)가 로컬 llama.cpp의 Qwen3.5 4B 또는 Gemma 4 E4B를 사용한다. JSON Schema 출력, 컨텍스트 4,096토큰, 기본 출력 160토큰, 서버 추론 제한 8초다. | 같은 인터페이스로 별도 작성 작업을 실행한다. 모델별 초안 품질과 처리 시간을 측정한다. |
| 수집 | [DDL 파서](../app/infrastructure/schema_catalog.py) 또는 [PostgreSQL 수집기](../app/infrastructure/postgres_schema.py)가 테이블·뷰, 컬럼, 타입, COMMENT, PK·FK·UNIQUE를 읽는다. PostgreSQL은 허용 목록과 USAGE·SELECT 권한을 확인하고 반복 읽기 전용 트랜잭션을 쓴다. | 객체 종류, nullable, 공간 타입, SRID, 컬럼별 정책과 변경 이력을 추가한다. |
| 동기화 | [LiveSchema](../app/infrastructure/live_schema.py)가 기본 60초마다 전체 허용 범위를 수집해 계획 함수와 관리 화면을 함께 교체한다. 전체 해시를 계산하고 장애 시 마지막 관리 화면을 stale로 표시한다. | 테이블별 차이와 의존성을 기록하고 변경된 항목만 재검증·재색인한다. |
| DB Schema RAG | [SchemaIndex](../app/retrieval/schema_retrieval.py)는 정확한 이름과 드문 컬럼을 우선한다. 최대 2개 테이블을 선택하며 비슷한 테이블의 오인식 때문에 벡터 점수를 제외했다. [SchemaKnowledge](../app/retrieval/schema_knowledge.py)는 도메인·테이블 설명과 키 정보를 제공한다. | 구조 검색을 유지하며 다국어 후보 검색, 관계 경로와 공간 검색을 추가한다. |
| Document RAG | [KnowledgeIndex](../app/retrieval/knowledge_retrieval.py)는 감수된 Markdown 카드의 문자열 검색과 [로컬 multilingual-e5-small](../app/llm/embeddings.py) 임베딩을 결합한다. 벡터는 메모리의 PyTorch 텐서다. [KnowledgeAnswer](../app/agent/knowledge_answer.py)가 인용을 검사한다. | 감수된 카드 중 해당 도메인의 근거만 초안에 연결한다. 스키마 색인은 별도 관리한다. |
| 업무 정의 | [semantic_draft.py](../tools/authoring/semantic_draft.py)는 TSV 사전과 COMMENT로 다국어 설명을 만든다. [SemanticLayer](../app/retrieval/semantic_layer.py)는 JSON 구조, 컬럼, 조인 양쪽 이름과 지표 키를 대조한다. 실시간 모드는 누락된 설명을 이름·COMMENT로 보충하고 일부 지표를 제외해도 도메인을 verified로 표시한다. | 항목별 출처·검증·승인·이력을 도입한다. 검증 상태와 승인 여부를 따로 관리한다. |
| 관리자와 추천 | [AssistantInspector](../app/api/assistant_inspector.py)와 지도 앱 관리 화면이 ERD, 정의, 재수집, 추천, SQL 미리보기를 제공한다. 관리 화면은 진단 데이터를 선택적으로 읽는다. /suggestions는 메타데이터·수량 질문을 종류별 최대 한 개씩 반환하고 화면은 고정 질문도 합친다. | 초안 검토와 변경 이력, 실행 가능성 검사, 추천 편집을 추가한다. |
| Text-to-SQL | 공원 매퍼와 조인 조건을 검사해 도시 코드 $1을 쓰는 SQL을 미리 보여준다. 실제 숫자는 [ParkStatistics](../app/tools/park_statistics.py)가 자산 API에서 받는다. 공원 지표의 query_status는 definition-only다. | 기존 도구 우선 선택, 승인된 집계 명세 기반 SQL 생성, 별도 실행 승인과 검증을 추가한다. |
| 접근 권한 | 인증 API의 사용자·역할·메뉴에서 앱별 허용 도시를 계산한다. 관리자는 ADMIN과 허용 도시가 필요하다. 도구 호출은 도시를 재확인한다. 스키마 설명에는 동일한 앱·프로젝트별 필터가 확인되지 않는다. | 검색·추천·실행에 동일한 권한 판정을 적용한다. 프로젝트 단위 기능은 신뢰할 수 있는 권한 출처를 확인한 뒤 활성화한다. |

## 2. 설계 선택

| 결정 | 권장안 | 다른 선택과 비용 |
| --- | --- | --- |
| 저장 | Python 표준 sqlite3로 로컬 전용 저장소를 만들고 기존 JSON을 읽기 전용 기준으로 가져온다. 트랜잭션으로 승인·이력·활성 버전을 함께 바꿀 수 있다. | 버전별 JSON과 원자적 파일 교체는 검토가 쉽지만 동시 편집, 이력과 색인의 일관성을 직접 관리해야 한다. |
| 관리자 API | 기존 /inspect와 /suggestions 계약을 유지하고 관리자 전용 /admin/knowledge 하위 경로를 추가한다. 읽기 전용 진단은 기존 단계 8과 함께 결정한다. | /inspect에 명령을 추가하면 경로는 줄지만 기존 엄격한 요청 검증과 읽기·쓰기 권한이 섞인다. |
| SQL | 기존 API → 검증된 템플릿 → 제한된 구조화 계획을 SQL로 변환하는 순서로 선택한다. 모델은 등록된 ID와 필터 값만 고른다. | 자유 SQL과 외부 파서는 표현 범위가 넓지만 의존성과 검증 범위가 커진다. 현재 로드맵의 재검토 조건을 충족해야 한다. |
| 생성 실행 | 같은 Python 코드의 로컬 작성 작업을 관리자 요청으로 실행한다. 작업을 한 번에 하나만 처리하고 채팅을 우선한다. 모델·색인 자원 경합을 측정한다. | 동기 HTTP 호출은 간단하지만 여러 테이블을 분석할 때 응답 제한과 채팅 지연에 걸린다. |

권장안은 기존 라이브러리와 로컬 실행 환경을 활용한다. 승인 범위는 단계별로 정한다. 특히 새 데이터 모델, API, 테스트 파일, 지도 요청 필드, 직접 SQL 실행은 해당 단계 전에 결정한다.

## 3. 구축과 질문 처리

**구축 흐름**

1. 수집기가 허용된 스키마·객체를 검사하고 정제한 스냅샷을 저장한다. 스냅샷은 한 시점의 일관된 DB 구조다. DDL과 실시간 소스를 분리한다.
2. 테이블·도메인 문서와 FK 그래프를 구축한다. 관리자가 전체 또는 일부 테이블을 선택해 생성 작업을 요청한다.
3. 사전과 프로그램이 확인한 사실을 먼저 채우고, 모델은 근거가 있는 업무 설명과 후보를 제안한다. 검증 결과와 함께 새 개정본을 저장한다.
4. 관리자가 차이와 근거를 확인하고 수정·반려·승인한다. 승인 직전 최신 스키마와 권한을 확인한다. 승인된 개정본과 검색 색인을 같은 버전으로 공개한다.
5. 동기화는 영향받은 정의만 재검증한다. 변경된 업무 의미는 재검토 목록에 올리고, 자동 재생성은 별도의 초안으로 남긴다.

**질문 처리 흐름**

1. 인증된 사용자·앱·도시·프로젝트와 현재 지도 상태에서 가능한 기능을 계산한다. 한 요청은 한 버전의 지식을 읽는다.
2. 승인된 엔티티·지표를 찾고 해당 테이블, 컬럼, 조인, 공간 타입을 현재 스키마로 확인한다. 모호한 용어는 사용자에게 기준을 묻는다.
3. 기존 도구를 먼저 고른다. 대응 도구가 없으면 승인된 템플릿 또는 제한된 SQL 계획의 실행 조건을 검사한다. 실행 직전과 결과 공개 직전에 권한과 버전을 다시 확인한다.
4. 결과의 컬럼, 단위, 행 수, 도시 범위, 좌표를 검증한다. 기존 답변·표·지도 액션을 재사용한다. 차트는 지원 확인 후 집계 차원과 값이 맞는 경우에만 추가한다.

질문이 들어오면 초안 생성과 재색인을 호출하지 않는다. D6 정책에 따라 사용자 질문, 해석 결과, 쿼리 파라미터, 조회 결과는 영속 저장하지 않는다. 관리자가 작성한 업무 정의와 검수 이력만 저장한다.

## 4. 모듈과 인터페이스

아래 함수는 설계안이다. 기존 app/infrastructure, app/retrieval, app/agent, app/tools와 app/api에 배치한다.

| 책임 | 제안 인터페이스 | 처리 규칙 |
| --- | --- | --- |
| 수집 | collect(source, scope, policy) → SchemaSnapshot | pg_catalog에서 스키마·객체 종류·정확한 식별자·타입·nullable·키 순서를 읽는다. PostGIS 설치와 권한을 확인하고 geometry/geography의 선언 타입·SRID를 수집한다. 미지정 값은 unknown으로 둔다. |
| 정책 | allowed_objects(session, source, operation) → Scope | 정적 허용 목록, 강제 차단 목록, 관리자 제외 설정과 DB 권한의 교집합을 적용한다. 컬럼 제외 시 키·관계·문서·색인·관리 화면에서도 제거한다. |
| 인덱싱 | index(snapshot, delta) → IndexVersion | 테이블별 설명과 도메인 요약을 만든다. 긴 테이블은 컬럼 묶음으로 나누고 문서 해시와 모델 버전이 동일하면 벡터를 재사용한다. |
| 검색 | retrieve(query, scope, version) → EvidenceSet | 이름·별칭·컬럼 일치를 우선하고 E5로 후보를 보강한다. 구조와 권한으로 재정렬한다. FK 그래프에서 짧은 경로를 탐색하고 복합 키를 순서대로 보존한다. 동률 경로는 선택을 보류한다. |
| 생성 | generate(snapshot, table_ids, evidence) → Draft | 사전, 승인된 카드, 구조 검색 결과를 작은 묶음으로 제공한다. 모델 출력의 ID·근거·길이·언어를 검증한다. 원문 전체나 모델의 내부 추론을 저장하지 않는다. |
| 검증 | validate(draft, snapshot, policy) → ValidationReport | 항목마다 차단 오류, 검토 질문, 검사한 근거를 반환한다. 관계와 지표의 의존성도 검사한다. |
| 저장·승인 | save_revision(draft, expected_revision), approve(id, revision, schema_version, reviewer) | 이전 버전을 유지하고 편집 충돌을 감지한다. 승인과 활성 버전 전환을 한 트랜잭션으로 처리한다. |
| 동기화 | diff(previous, current) → ChangeSet, revalidate(changes) → ImpactReport | 변경된 테이블과 연결된 지표·조인·추천을 역추적한다. 삭제와 수집 장애, 권한 변경을 구분한다. |
| 추천 | suggest(approved, capabilities, session, map_state) → Questions | 실행 가능성을 검사한 다국어 질문만 반환한다. 관리자는 표현·순서·노출을 수정한다. |
| 실행 | resolve(question, context) → QueryPlan, execute(plan, session) → Result | 기존 Skill과 도구 허용 목록을 확인한다. 구조화된 계획을 검증한 후 API 또는 승인된 조회 경로를 호출한다. |

**수집 범위와 민감정보**

허용된 스키마 안에서 새 객체를 발견하면 관리자의 검토 대상으로 표시한다. 이름 공개도 허용된 범위에 한정한다. 신규 테이블과 컬럼은 자동으로 모델에 전달하지 않는다. DDL 모드의 ERD에도 허용 범위 필터를 적용한다. 테이블·컬럼 COMMENT는 외부 입력으로 취급해 민감 값과 지시문을 걸러 내고 근거 텍스트로만 전달한다. 원본 행 샘플은 기본적으로 수집하지 않는다. 필요하면 별도 승인을 받은 비식별 뷰의 지정 컬럼과 행 수 한도만 사용한다.

**소형 모델의 입력 한도**

한 번에 한 테이블과 직접 관계, 관련 카드 일부를 제공한다. 모델의 토크나이저로 지시문·자료·출력 예산을 합산해 4,096토큰 안에서 분할한다. 필드 설명, 용어, 지표 후보를 나눠 처리하고 중단 시 완료한 묶음부터 이어간다. 사전에 없는 표현은 추론으로 표시한다. 모델이 잘못된 ID를 반환하거나 출력이 잘리면 해당 묶음을 검토 대상으로 돌린다.

## 5. 데이터 모델과 승인

로컬 저장 위치는 .ai-poc/knowledge/ 아래 신규 파일을 제안한다. 기존 도메인 JSON은 가져오기 원본으로 보존한다. 저장소는 소스 ID, 권한 범위, 스키마 버전으로 분리한다. 프로젝트 공용으로 확인된 정의와 프로젝트 전용 정의를 구분한다.

| 저장 단위 | 주요 필드 |
| --- | --- |
| schema_snapshot, schema_object | source_id, scope_id, version, collected_at, object_id, kind, qualified_name, columns, constraints, spatial, content_hash, policy_version |
| semantic_revision | definition_id, revision, parent_revision, domain_id, kind, payload, source_id, schema_version, created_at, model_id, model_version, prompt_version, validation_status, approval_status |
| evidence, dependency | 정의·필드 ID, 근거 유형, 원본 ID·버전·위치, 확인 사실 또는 추론 구분, 참조 테이블·컬럼·키·매퍼·카드 해시 |
| validation, review_event | 개정본, 검사 항목과 결과, 검토 질문, 조치, 관리자 식별자, 시각, 사유, 이전·이후 상태 |
| active_revision, suggestion | 활성 정의와 검증된 스키마 버전, 질문 템플릿·언어·도구·필수 입력·권한·노출 상태 |
| index_entry, generation_job | 문서 ID·해시·모델 버전·벡터, 작업 대상·진행률·기준 버전·오류 유형 |

업무 정의의 payload는 기존 데이터셋·필드·별칭·조인·지표 형식을 재사용한다. 엔티티와 업무 용어에는 한국어·영어·아랍어 명칭과 동의어, 컬럼 매핑을 둔다. 관계에는 키 쌍, 방향, 카디널리티와 근거를 둔다. 지표에는 집계 함수, 대상, 집계 단위, 중복 제거 키, 포함·제외 조건, 차원, 단위와 실행 경로를 둔다. 공간 필드에는 타입, SRID, 단위와 허용 연산을 둔다. 값이 확인되지 않으면 미정으로 표시한다.

**상태 전이**

- DRAFT → REVIEW_REQUIRED → APPROVED. 승인에는 자동 검사 통과, 업무 판단 기록, 최신 버전 확인이 필요하다.
- 자동 검사 실패나 호환되지 않는 스키마 변경은 INVALID로 기록하고 해당 정의의 실행과 추천을 중단한다.
- 반려는 사유와 함께 DRAFT로 돌린다. 수정할 때는 새 개정본을 만들고 승인된 이전 개정본은 유효한 동안 유지한다.
- 대체되거나 사용 중단된 개정본은 DEPRECATED로 보관한다. 과거 버전 복구도 현재 스키마 재검증과 승인을 거친다.

기존 JSON은 출처가 있는 후보로 가져온다. verified는 구조 대조 결과다. 기존 API 기능은 현행 계약으로 계속 제공하고 신규 분석에는 명시적으로 승인된 개정본만 연결한다. 기존 설명 검색은 관리자가 가져온 정의를 검토할 때까지 기존 경로로 유지한다. 전환 전에 승인 누락과 답변 차이를 확인한다. 전환한 도메인은 승인본이 무효화돼도 이전 JSON으로 자동 복귀하지 않는다.

**공원 집계 예시**

도시 코드와 공원 식별자의 유일 제약은 DB에서 확인할 수 있다. 행정구역과 조인한 결과의 행 수, 계획 공원 포함 여부는 매퍼와 기존 정의에서 확인한다. 고유 공원 수를 별도 지표로 만들려면 조인 중복과 분류 기준을 다시 검토한다. 건물의 삭제 상태, 건물 유형 분류, 시설 유형별 단위도 근거가 없으면 검토 질문을 남긴다.

## 6. 검증과 실행 제한

| 검사 | 자동 처리 | 관리자 판단 |
| --- | --- | --- |
| 구조 | 실제 식별자와 대소문자, 타입, nullable, 키 조합, 권한, 제외 설정 확인 | 업무상 동일한 대상인지 확인 |
| 관계 | FK 전체 쌍 또는 승인된 매퍼의 정확한 조인 조건, 양쪽 타입, 키 유일성 확인 | 행 증가, 누락, 다대다 관계의 집계 의미 |
| 지표 | 허용 집계 함수와 대상 타입, 차원, 필터 연산자, 단위, 중복 ID 확인 | 포함·제외 조건, 중복 기준, 집계 기준 시점 |
| 용어 | 언어별 정규화 후 중복·충돌 검사, 출처와 매핑 존재 확인 | 동음이의어, 다국어 번역, 도메인별 의미 |
| 공간 | geometry/geography, 타입·SRID·거리 단위, 연산 지원 확인 | 분석에 사용할 좌표계와 거리의 업무적 의미 |
| 실행 | 도구 계약, 파라미터, 허용 SQL 구조, 결과 형식과 권한 확인 | 신규 템플릿의 의미와 데이터 접근 범위 승인 |

SQL은 승인된 식별자 목록과 제한된 연산으로 단일 SELECT를 구성하고 값은 바인딩한다. 모델이 작성한 SQL 문자열은 실행하지 않는다. 승인된 뷰와 별도 읽기 전용 역할, 사용자·프로젝트·도시의 행 범위가 확인돼야 직접 조회를 켠다. 메타데이터 수집 계정은 그대로 분리한다. 격리된 로컬 테스트 DB에서 구문·타입·권한과 결과를 검증하고, 실행 시 읽기 전용 트랜잭션과 시간·행·응답 크기 한도를 적용한다. 운영 DB 변경은 별도 승인 사항이다.

## 7. 관리자 화면과 추천

기존 지도 앱 AssistantManagement의 소스·ERD·시멘틱 영역에 선택한 테이블의 초안, 비교, 검토와 이력 패널을 연결한다. 기존 번역과 스타일, 아랍어 오른쪽에서 왼쪽으로 읽는 레이아웃을 유지한다. 관리자가 용어·동의어·매핑·관계·지표·차원·제외 범위와 추천 문구를 수정한다. 근거, 추론, 검사 실패와 승인 기록을 항목별로 표시한다.

관리자 API 제안은 /admin/knowledge 아래 catalog, jobs, revisions, review, exclusions, suggestions다. 조회와 변경 모두 서버가 세션 및 대상 범위를 확인한다. 변경은 요청 출처와 기준 개정본을 검증한다. 다른 관리자가 먼저 저장했다면 409를 반환해 차이를 보여준다. 제외 처리는 즉시 적용하고 관련 색인과 캐시를 폐기한다. 기존 /inspect의 재수집은 같은 동기화 함수를 호출한다.

추천 생성은 승인된 지표와 차원, 실행 도구의 조합을 다국어 템플릿으로 표현한다. 생성 시 실제 라우터로 세 언어의 도구·인자를 확인하고, 표시와 클릭 시 사용자 권한·모델 준비 상태·도구 활성화·필수 입력을 다시 확인한다. 기존 고정 질문도 동일한 기능 조건을 적용한다. 사용자 질문은 저장하지 않는다.

| 질문 예시 | 표시 조건 |
| --- | --- |
| 행정구역별 건물 수 | 승인된 건물 수 기준, 행정구역 관계, 도시 권한과 집계 경로 |
| 건물 유형별 분포 | 건물 유형 차원과 분류 기준, 집계 경로 |
| 현재 지도 범위의 건물 | 검증된 범위 입력, 좌표계, 공간 조회 도구 |
| 선택 객체 주변 500m 시설 | 실제 선택 객체, 거리 단위, 범위 제한, 거리 조회 도구 |

현재 mapContext는 revision과 previousResultId만 허용한다. 공간 질문에는 별도 승인 후 선택적 지도 입력 계약이 필요하다. 객체는 서버에서 접근 권한을 확인하고 좌표계가 알려진 경우에만 변환한다. 경위도 좌표의 도 단위를 미터로 해석하지 않는다. 기존 공원 주변 영역 기능은 기존 자산 API를 그대로 활용한다.

## 8. 변경 감지와 복구

기존 주기 수집을 유지하고 정렬된 객체별 해시를 비교한다. 수집 시각은 해시에서 제외한다. 내용이 같으면 기존 색인과 계획 함수를 재사용한다. 초기에는 허용 범위의 카탈로그를 읽고, 모델 분석과 임베딩은 바뀐 부분에만 수행한다.

- 추가된 객체는 승인 범위 확인 후 색인한다. 관련 없는 기존 개정본은 이전 승인 기록을 보존하며 현재 버전에 대한 검증 기록만 추가한다.
- 컬럼 삭제, 타입·키·관계·SRID 변경은 참조하는 정의와 추천을 즉시 차단한다. 관계 양쪽과 연결 지표까지 검사한다.
- COMMENT 변경은 해당 설명과 출처를 재검토한다. 집계의 근거가 바뀌면 해당 지표도 재검토한다.
- 수집 실패 시 마지막 검증본은 관리자에게 stale로 표시하고 신규 스키마 기반 추천·실행을 보류한다. 권한 회수 시 이전 데이터도 숨긴다.
- 생성 중 스키마가 바뀌면 원래 버전의 초안을 보존하고 최신 버전에서 다시 검증한다. 변경 중단이나 재시작 시 마지막으로 완전히 공개된 버전을 복구한다.

## 9. 단계별 구현과 예상 변경 파일

**6단계 이후는 보류했다.** [이유와 다시 시작할 조건](roadmap.md#knowledge-layer-6단계-이후--보류)

아래 번호는 이번 과제의 순서다. 기존 로드맵의 단계 8 관리 화면과 겹치는 부분은 그 작업에 연결한다. 각 단계는 승인 후 시작한다.

| 단계 | 작업과 예상 파일 | 통과 조건 |
| --- | --- | --- |
| 1. 분석 | 이 계획과 로드맵, 학습 가이드, 세션 기록 | 현재 구현과 미확인 사항, 설계 선택지 확인 |
| 2. 수집·검색 | app/infrastructure/{postgres_schema,schema_catalog,schema_scope,live_schema}.py, app/retrieval/{schema_retrieval,schema_knowledge}.py, 신규 schema_repository.py, schema_indexer.py | DDL·로컬 DB 구조 대조, 민감 컬럼 제외, 복합 FK 검색, 기존 이름 검색 회귀 통과 |
| 3. 생성 | tools/authoring/semantic_draft.py, app/llm/gateway.py, 신규 app/retrieval/semantic_generator.py, app/prompts/semantic.py | 공원·건물의 근거가 있는 초안 작성, 잘못된 참조와 누락된 근거 차단 |
| 4. 검증·저장 | 신규 app/retrieval/semantic_validator.py, app/infrastructure/semantic_repository.py, tools/semantic_layer.py. [구현한 구조](architecture.md#업무-정의-초안의-검증과-저장) | 재시작 후 이력 복구, 승인 전 격리, 동시 수정 충돌과 자동 덮어쓰기 방지 |
| 5. 관리자 | app/api/routes.py, 신규 knowledge_admin.py, app/main.py, semantic_repository.py, 지도 앱 AssistantManagement.tsx, 신규 AssistantKnowledge.tsx, assistantKnowledgeMessages.ts, AssistantChat.css. [구현한 구조](architecture.md#업무-정의의-관리자-검토) | 관리자만 범위 내에서 수정·승인·반려 가능, 이력과 검증 오류 표시 |
| 6. 추천 | 신규 app/retrieval/question_generator.py, app/api/assistant_inspector.py, 지도 앱 AssistantChat.tsx, assistantSuggestions.ts | 추천한 모든 질문이 기대 경로에 연결되고 권한·기능 부족 시 숨김 |
| 7. Text-to-SQL | app/agent/{router,workflow,knowledge_answer}.py, app/tools/{contracts,executor}.py, 신규 query_plan.py, sql_templates.py, 필요 시 agent-skills/data-info/manifest.json | 기존 API 우선, 제한된 SQL의 구문·권한·결과 검증, 미승인 실행 0건 |
| 8. 공간 | app/agent/runner.py, app/agent/workflows/, app/tools/, 지도 앱 assistantRun.ts와 관련 지도 입력·결과 처리 | 범위·거리 결과를 기준 데이터와 대조하고 좌표계 불명·권한 부족을 차단 |
| 9. 동기화 | app/infrastructure/live_schema.py, 신규 schema_sync.py, 저장소·색인·관리 화면의 영향 표시 | 변경된 항목만 재분석, 승인본 보존, 삭제·권한 회수·중단 복구 확인 |
| 10. 통합 검증 | tests/test_serve_map_assistant.py, test_knowledge_answer.py, test_agent_api.py, 승인된 신규 테스트와 개발용 평가 자료, docs/architecture.md, docs/learning-guide.md, SESSION.md | 실제 지원 기능과 추천 일치, 기존 회귀 기준 충족, 미검증 항목 기록 |

지도 앱 경로는 KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/ 기준이다. 별도 관리 페이지 CSS와 지도 SDK 외부 파일이 필요하면 변경 전 범위를 확인한다. 단계별로 기능 설정을 끄고 이전 읽기 경로로 복구할 수 있게 한다. 권한 회수와 제외 정책은 복구 후에도 적용한다.

## 10. 테스트와 평가

| 검증 | 방법과 기준 |
| --- | --- |
| 수집 | 합성 DDL과 로컬 PostgreSQL·PostGIS에서 뷰, quoted identifier, 복합 키, nullable, COMMENT, geometry/geography, 미지정 SRID, 권한 회수를 비교한다. |
| 검색 | 한국어·영어·아랍어 개발 질문에서 정답 테이블·컬럼·경로의 상위 후보 포함률과 오인식률을 기존 검색과 비교한다. 이름이 비슷한 공원 테이블과 공통 컬럼을 따로 확인한다. |
| 생성 | 근거 연결률, 잘못된 참조 비율, 검토 필요 항목의 탐지율, 관리자 수정량, 모델별 소요 시간을 측정한다. 없는 테이블·컬럼·조인이 승인된 사례는 0건이어야 한다. |
| 권한·승인 | 비관리자, 다른 프로젝트·도시, 제외 컬럼, 만료 세션, 검토 중 스키마 변경, 동시 승인, 재시작을 시험한다. 미승인 정의 사용과 범위 밖 노출은 0건이어야 한다. |
| 실행 | 동일한 합성 데이터에서 기존 API·기준 SQL·생성 결과를 비교한다. 조인 중복, NULL, 삭제 상태, 빈 결과, 차원 합계, 시간 초과와 위험한 입력을 확인한다. |
| 추천·공간 | 추천을 실제 라우터로 재생해 기대 도구와 인자를 확인한다. 실행 불가 추천은 0건이어야 한다. 경계 객체, 500m 안팎, 잘못된 SRID와 선택 해제를 검사한다. |
| 회귀 | 기존 unittest와 check_registry.py, build_knowledge_cards.py --check, semantic_layer.py를 실행한다. 지도 앱 변경 시 pnpm lint의 기존 오류 대비 증감과 pnpm build를 확인한다. |
| 성능 | [기준선](baseline.md)의 경로 오판 0건, 카드 인용 13/16 이상, 지식 답변 P95 6초 이하, 지도 명령 61건 동일을 확인한다. 생성 중 채팅 지연과 변경당 재색인 건수도 측정한다. |

개발용 입력과 합성 데이터로 시작한다. 잠긴 평가셋은 별도 지시가 있을 때만 평가에 사용한다. 새 테스트 파일은 승인 후 작성한다. 단계별 보고에는 변경 파일, 실행한 검증과 결과, 미검증 항목, 다음 단계와 필요한 결정을 기록한다.

## 11. 확인이 필요한 사항

- 실제 연결 DB의 허용 테이블·컬럼, PostGIS 설치와 버전, 공간 타입·SRID, 데이터 품질, 수집 계정의 권한은 확인하지 않았다. [기존 AST 비교](roadmap.md#ast-스키마-상태)는 저장소 DDL 기준이다.
- 프로젝트 식별자와 권한의 공식 출처, 사용자별 행 접근 정책, 관리자의 승인 범위, 민감 컬럼 분류 기준은 확인이 필요하다. 확인 전에는 신규 프로젝트 데이터 검색과 직접 SQL 실행을 보류한다.
- 건물 수·유형·삭제 기준, 행정구역 조인의 중복 처리, 거리 조회 API, 지도 범위·선택 객체 전달과 차트 출력 계약은 확인이 필요하다.
- 실제 활성 모델과 버전, 생성 작업의 GPU 여유, 로컬 PostgreSQL 테스트 환경, 새 관리자 경로의 로컬 프록시 지원을 확인해야 한다.
- 이번 분석은 코드와 문서 검토다. DB 접속, 모델 추론, 테스트, 평가와 화면 실행은 수행하지 않았다.

각 단계의 결과를 확인한 후 다음 단계를 승인한다. 적용된 수집·검색 설계는 [구조와 설계 이유](architecture.md#스키마-수집과-검색)에 있다.
