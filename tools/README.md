# 지도 AI Assistant 도구

PowerShell에서 Python 경로를 먼저 설정한다. 서버 실행과 지도 앱 접속은 [루트 README](../README.md#실행-명령-powershell)를 따른다.

```powershell
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
```

## 현재 지도 앱이 쓰는 코드

| 파일 | 역할 |
| --- | --- |
| [serve_map_assistant.py](serve_map_assistant.py) | `/plan` 요청을 받고 세션을 확인한다. 로컬 LLM, 플래너, 지식 카드 검색을 연결한다. |
| [map_planner.py](map_planner.py) | 화면 상태와 카탈로그로 명령의 후보를 좁히고, 모델이 반환한 단계와 인자를 검증한다. |
| [knowledge_answer.py](knowledge_answer.py), [knowledge_retrieval.py](knowledge_retrieval.py) | 명령과 질문을 구분하고, 관련 카드를 검색해서 답과 출처를 검증한다. |
| [schema_knowledge.py](schema_knowledge.py) | 질문에 맞는 공원 설명 근거를 고른다. 도메인 정의는 `semantic_layer.py`에서 읽는다. |
| [semantic_layer.py](semantic_layer.py) | `knowledge/semantics/domains/`의 도메인 파일을 DDL과 대조해 `verified`·`drift` 등 상태를 정한다. |
| [schema_scope.py](schema_scope.py) | 설명 대상 테이블 허용 목록(`knowledge/schema/scope.json`)을 검증하고 DDL 카탈로그를 만든다. |
| [schema_retrieval.py](schema_retrieval.py) | 질문이 가리키는 테이블을 제목·컬럼 라벨로 고른다(항목 질문의 근거 선택). |
| [schema_definitions.py](schema_definitions.py) | DDL 기본 키·유니크 제약으로 테이블의 행·고유 키 정의 문장을 만든다. |
| [schema_catalog.py](schema_catalog.py) | 플랫폼 개발 DDL의 선택된 테이블에서 컬럼, DB 코멘트, 키와 제약 조건을 수집한다. |
| [park_statistics.py](park_statistics.py) | 인증된 도시 범위를 확인하고, 기존 통계 API의 공원 건수와 조회 시각을 검증해 표시한다. |
| [planner_experiment.py](planner_experiment.py), [measure_llama_server.py](measure_llama_server.py) | 플래너가 쓰는 예시와 JSON 형식, 서버가 쓰는 llama.cpp 실행기를 제공한다. |
| [catalog_retrieval.py](catalog_retrieval.py), [score_map_assistant.py](score_map_assistant.py) | 후보 검색과 E5 임베딩을 제공하고, 검색 모듈이 사용하는 읽기·집계 함수도 포함한다. |
| [build_knowledge_cards.py](build_knowledge_cards.py) | 지식 카드의 공통 형식을 정의하고 레지스트리 기반 설명 블록을 검사하거나 갱신한다. |

`planner_experiment.py`, `validate_p4_set.py`, `measure_llama_server.py`, `score_map_assistant.py`는 평가용 명령과 현재 서버가 함께 사용하는 코드가 있어 기존 경로에 둔다. 지도 명령의 예시는 `planner_prompts/`에서 읽는다.

## 시멘틱 도메인 작성

[초안 생성기](authoring/semantic_draft.py)는 [번역 사전](authoring/translations/)을 사용해 DDL 코멘트와 이름 규칙으로 한·영·아랍어 초안을 만든다. 서버가 사용하는 정의는 `knowledge/semantics/domains/`에 있다.

```powershell
& $py tools\authoring\semantic_draft.py --help
```

## 개발 중 먼저 실행할 검사

아래 검사는 로컬 LLM 서버를 띄우지 않아도 된다.

```powershell
& $py -m unittest discover -s tools -p "test_*.py"
& $py tools\build_knowledge_cards.py --check
& $py tools\check_registry.py
& $py tools\validate_p4_set.py verify
```

지식 답변의 개발 평가에는 [검색 평가](evaluation/knowledge_retrieval_eval.py)와 [답변 평가](evaluation/knowledge_answer_eval.py)를 쓴다. 사용할 개발 입력과 결과 위치는 [데이터 안내](../data/README.md)와 각 도구의 `--help`에서 확인한다.

## 과거 실험 재현

- **초기 LoRA 모델.** 아래 명령은 초기 v3가 생성하던 의도와 대상 구절을 확인한다. [초기 PoC 결과](../docs/poc-result.md)

  ```powershell
  & $py tools\train_generative_map_assistant.py predict --checkpoint .ai-poc\checkpoints\t05-llm-v3 --text "메디나 빌딩을 보여줘"
  ```

- **초기 학습 데이터.** `data/archive/v1/`에서 읽는다. 분할과 보강의 기본 출력은 각각 `.ai-poc/v1-split/`, `.ai-poc/train-t05.jsonl`이다. [v1 매니페스트](../data/MANIFEST.md)
- **v3·hybrid 비교.** `hybrid_map_assistant.py`, `score_map_assistant.py`와 `data/v2/`를 사용했다. 학습·분할은 기존 입력이나 결과가 섞이지 않도록 새 출력 경로를 지정한다.
- **개별 플래너 실험.** [experiments/](experiments/)의 `planner_phrase_experiment.py`는 대상 구절을 반환하는 방식의 비교에, `planner_f1_dev.py`는 도시 이름 힌트 실험에 사용했다. 당시 결과와 평가세트는 [데이터 안내](../data/README.md)에서 찾는다.
- **로컬 보관.** 이전 테스트 시트 백업, 문서 검토 자료, T10·T11 빌드 출력은 `.ai-poc/archive/`에 있다. 모델과 체크포인트의 경로는 위의 실행·재현 명령을 따른다.
