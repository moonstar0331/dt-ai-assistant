# 지도 AI Assistant 지식 카드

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

`--review`가 만든 [감수 목록](REVIEW.md)에서 질문을 확인한다. 근거를 확인한 뒤 카드의 한·영 설명에 반영하고 해결한 TODO를 지운다. 감수가 끝나면 `reviewed_by`와 `reviewed_at`을 적고 `reviewed`를 `true`로 바꾼다. 날짜 형식은 `YYYY-MM-DD`다. 처리한 뒤 검사와 감수 목록 생성을 다시 실행한다.

E-25.3의 모델 답변에는 `reviewed: true`인 카드만 사용한다. 감수 목록은 생성 파일이어서 Git에서 제외하고 카드와 이 안내서는 버전 관리한다.

## E-26 공원 데이터 설명

[스키마 메타데이터](schema/parks.json)는 [플랫폼 DB 개발 DDL](../../KSA-MSA/ksa-platform-db/schema/dev/platform.sql#L239)의 `ncdt.asset_park`에서 확인한 공원 항목을 설명한다. [시맨틱 정의](semantics/park-count.json)는 자산 분석 통계 매퍼와 개발 스키마를 근거로 집계 단위와 차원 후보를 설명한다.

서버 시작 시 개발 DDL에서 컬럼, 제약, `COMMENT ON` 내용을 자동 수집한다. 수집한 정의로 사용자 설명의 필드와 집계 키를 대조한다. 원본 코멘트는 내부 메타데이터에서 확인할 수 있고, 모델 입력에는 정리한 한·영 설명을 사용한다. 저장소를 함께 복제하지 않은 환경에서는 기존 설명 파일을 읽는다. 실제 통계 건수 조회의 시작 옵션은 [README](../README.md#공원-통계-건수-조회까지-연결하기)에 있다.
