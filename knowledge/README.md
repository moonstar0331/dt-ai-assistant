# 지도 AI Assistant 지식 카드

`cards/`는 사용법 답변의 근거다. DB 질문에는 [수집 범위](schema/scope.json)와 [시멘틱 도메인](semantics/domains/)을 쓴다. 도메인 초안을 만드는 번역 사전은 [작성 도구](../tools/authoring/)와 함께 있다.

카드 한 장은 한 주제를 설명한다. [카드 목록](cards/)에서 파일을 열면 맨 위에 `---`로 감싼 JSON 머리글이 있고, 이어서 한국어와 영어 본문이 나온다. 머리글의 `sources`에는 공용 작업 폴더 기준으로 근거 파일의 경로를 적는다. 지도와 분석 서비스 저장소가 같은 작업 폴더에 있어야 출처를 검사할 수 있다.

- **자동으로 만드는 부분** · 각 언어의 입력과 제한 섹션에서 두 `generated` 표지 사이만 레지스트리로부터 갱신한다. 도구 이름, 입력, 허용 범위, 사전 조건이 이곳에 들어간다.
- **사람이 작성하는 부분** · 의미, 사용 순서, 결과 읽기, 한계, 질문 예시를 확인한다. 자료에서 판단할 수 없는 내용은 `TODO(감수): 확인할 질문`으로 남긴다. 수치 범위와 단위는 자동 블록을 사용한다.

프로젝트 루트에서 기존 Python으로 실행한다.

```powershell
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
& $py tools\build_knowledge_cards.py --write
& $py tools\build_knowledge_cards.py --check
& $py tools\build_knowledge_cards.py --review
```

`--review`를 실행해 `knowledge/REVIEW.md`를 생성하고 감수 질문을 확인한다. 근거를 확인한 뒤 카드의 한·영 설명에 반영하고 해결한 TODO를 지운다. 감수가 끝나면 `reviewed_by`와 `reviewed_at`을 적고 `reviewed`를 `true`로 바꾼다. 날짜 형식은 `YYYY-MM-DD`다. 처리한 뒤 검사와 감수 목록 생성을 다시 실행한다.

모델 답변에는 `reviewed: true`인 카드만 사용한다. 감수 목록은 생성 파일이어서 Git에서 제외하고 카드와 이 안내서는 버전 관리한다.

## 공원 데이터 설명

[공원 도메인 정의](semantics/domains/asset-park.json)의 데이터셋 항목은 [플랫폼 DB 개발 DDL](../../KSA-MSA/ksa-platform-db/schema/dev/platform.sql#L239)의 `ncdt.asset_park`에서 확인한 공원 항목을 설명한다. 같은 파일의 지표 정의는 자산 분석 통계 매퍼와 개발 스키마를 근거로 집계 단위와 차원 후보를 설명한다.

서버 시작 시 개발 DDL에서 컬럼, 제약, `COMMENT ON` 내용을 자동 수집한다. 수집한 정의로 사용자 설명의 필드와 집계 키를 대조한다. 원본 코멘트는 내부 메타데이터에서 확인할 수 있고, 모델 입력에는 정리한 한·영 설명을 사용한다. 저장소를 함께 복제하지 않은 환경에서는 기존 설명 파일을 읽는다. 실제 통계 건수 조회의 시작 옵션은 [README](../README.md#자산-통계-연결하기)에 있다.

## 시맨틱 도메인

[범위 허용 목록](schema/scope.json)이 설명 대상 테이블을 정한다. 여기에 없는 테이블은 어떤 답변에도 나오지 않고, 회원·토큰 같은 플랫폼 운영 테이블은 넣을 수 없다. 도메인마다 [`semantics/domains/`](semantics/domains/)에 파일 하나를 둔다. 파일에는 검색 별칭, 데이터셋 항목의 한·영 설명, DDL에 FK가 없는 조인(`sql`은 매퍼에 그대로 있어야 하는 문장), 지표 정의를 적는다.

서버 시작 시 도메인 파일을 DDL 또는 PostgreSQL 카탈로그와 대조한다. DDL 모드에서 항목·조인 컬럼이 없거나 지표의 고유 키가 기본 키·유니크 제약과 다르면 `drift`가 되어 그 도메인의 설명 답변이 막힌다. 확인은 `& $py tools\semantic_layer.py`.

컬럼을 추가로 제외하려면 허용 목록의 최상위에 `"excludedColumns": {"ncdt.asset_park": ["내부_컬럼명"]}`처럼 테이블별 목록을 둔다. 실제 대소문자를 그대로 쓰고 서버를 다시 시작한다. [공통 정책](../app/infrastructure/schema_policy.py)은 이름 패턴으로 민감 컬럼을 추가 차단한다. 이름만으로 식별하기 어려운 컬럼은 관리자가 목록에 명시해야 한다.
