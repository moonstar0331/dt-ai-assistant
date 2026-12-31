# 지도 AI Assistant 도구

PowerShell에서 Python 경로를 먼저 설정한다. 서버 실행과 지도 앱 접속은 [루트 README](../README.md#실행-명령-powershell)를 따른다.

```powershell
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
```

## 개발에 쓰는 명령

| 명령 파일 | 역할 |
| --- | --- |
| [serve_map_assistant.py](serve_map_assistant.py) | 이전 실행 명령을 위한 진입점. 실제 조립과 시작은 [app/main.py](../app/main.py)에서 담당한다. |
| [schema_catalog.py](schema_catalog.py), [schema_scope.py](schema_scope.py) | 개발 DDL에서 수집한 테이블·컬럼·코멘트·키와 설명 대상 범위를 확인한다. |
| [semantic_layer.py](semantic_layer.py) | 도메인 정의를 DDL과 대조해 검증 상태를 표시한다. 하위 명령으로 [초안을 검사하고 저장한다](#초안-검증과-저장). |
| [build_knowledge_cards.py](build_knowledge_cards.py) | 레지스트리 기반 카드 설명 블록을 검사하고 갱신한다. |
| [evaluation/baseline.py](evaluation/baseline.py) | 로컬 모델로 [성능 기준선](../docs/baseline.md)을 다시 재고 네 합격 기준을 판정한다. |
| [validate_p4_set.py](validate_p4_set.py) | 지도 플래너 평가의 형식과 잠금 해시를 검증한다. |

서버는 [app/](../app/)에서 프롬프트·검색·모델 연결을 로드한다. 평가 스크립트도 같은 모듈을 가져와 검증한다.

## 시멘틱 도메인 작성

[초안 생성기](authoring/semantic_draft.py)는 [번역 사전](authoring/translations/)을 사용해 DDL 코멘트와 이름 규칙으로 한·영·아랍어 초안을 만든다. 서버가 사용하는 정의는 `knowledge/semantics/domains/`에 있다.

```powershell
& $py tools\authoring\semantic_draft.py --help
```

로컬 모델을 사용하는 검토용 초안은 아래처럼 만든다. 기본 모델은 Qwen3.5 4B이고 `--model B`로 Gemma 4 E4B를 선택할 수 있다. 도구가 로컬 모델을 별도로 띄우므로 GPU 여유가 필요하다. `--table`은 반복 지정할 수 있으며 생략하면 그 도메인의 모든 테이블을 처리한다.

```powershell
& $py tools\authoring\semantic_draft.py --generate --domain asset-park --table ncdt.asset_park
& $py tools\authoring\semantic_draft.py --generate --domain building --table ncdt.buBuildingFootPrintS
```

결과는 실행마다 `.ai-poc/knowledge/drafts/` 아래 새 폴더에 테이블별 JSON으로 저장한다. 실패한 테이블은 건너뛰고 종료 코드 1을 반환한다. `--generate`와 `--force`는 함께 쓸 수 없다. 모델 없이 기존 번역 절차를 실행하려면 `--generate`를 생략한다.

### 초안 검증과 저장

모델 없이 실행한다. 초안 파일은 바꾸지 않는다.

```powershell
& $py tools\semantic_layer.py check <초안.json>            # 검사만 한다
& $py tools\semantic_layer.py import <초안.json>           # 검사하고 개정본으로 저장한다
& $py tools\semantic_layer.py list                         # 정의별 최신 개정본과 상태
& $py tools\semantic_layer.py history <정의 ID>            # 개정본, 검사, 상태 변경 이력
& $py tools\semantic_layer.py revalidate                   # 저장된 정의를 현재 스키마로 다시 검사한다
```

이미 저장된 정의의 새 초안은 `import`에 `--expect <최신 개정본 번호>`를 붙인다. 번호가 다르면 저장하지 않고 최신 번호를 알려 준다. 차단 항목이 있으면 종료 코드 1이며 `import`는 `INVALID`로 저장한다. 저장 위치는 `.ai-poc/knowledge/semantic-v1.sqlite3`다. **이력은 다시 만들 수 없으므로 이 파일을 지우지 않는다.** 승인과 반려는 명령이 아니라 [관리 화면](../docs/architecture.md#업무-정의의-관리자-검토)에서 한다. 설명문이 없는 예전 형식(`semantic-v1` 등)의 초안은 거부한다.

## 개발 중 먼저 실행할 검사

아래 검사는 로컬 LLM 서버를 띄우지 않아도 된다.

```powershell
& $py -m unittest discover -s tests -p "test_*.py"
& $py tools\build_knowledge_cards.py --check
& $py tools\check_registry.py
& $py tools\validate_p4_set.py verify
```

지식 답변의 개발 평가에는 [검색 평가](evaluation/knowledge_retrieval_eval.py)와 [답변 평가](evaluation/knowledge_answer_eval.py)를 쓴다. 사용할 입력과 결과는 [평가 자료](../evaluation/README.md)와 각 도구의 `--help`에서 확인한다.

## 과거 실험 재현

- **초기 LoRA 모델.** 아래 명령은 초기 v3가 생성하던 의도와 대상 구절을 확인한다. 당시 결과는 `git show 6d11192:docs/poc-result.md`로 볼 수 있다.

  ```powershell
  & $py tools\train_generative_map_assistant.py predict --checkpoint .ai-poc\checkpoints\t05-llm-v3 --text "메디나 빌딩을 보여줘"
  ```

- **초기 학습 데이터.** `data/archive/v1/`에서 읽는다. 분할과 보강의 기본 출력은 각각 `.ai-poc/v1-split/`, `.ai-poc/train-t05.jsonl`이다. [v1 매니페스트](../data/MANIFEST.md)
- **v3·hybrid 비교.** `hybrid_map_assistant.py`, `score_map_assistant.py`와 [이전 의도 평가 자료](../evaluation/legacy-intent/)를 사용했다. 학습·분할은 새 출력 경로를 지정한다.
- **개별 플래너 실험.** [experiments/](experiments/)의 `planner_phrase_experiment.py`는 대상 구절을 반환하는 방식의 비교에, `planner_f1_dev.py`는 도시 이름 힌트 실험에 사용했다. 당시 결과는 [지도 플래너 평가](../evaluation/map-planner/)에서 찾는다.
- **도구 선택 측정.** [evaluation/tool_choice.py](evaluation/tool_choice.py)는 정규식과 로컬 모델이 도구를 고른 결과를 서버와 같은 코드로 잰다. GPU가 필요하다. [결과](../docs/baseline.md#도구-선택-측정)
- **로컬 보관.** 이전 테스트 시트 백업, 문서 검토 자료, T10·T11 빌드 출력은 `.ai-poc/archive/`에 있다. 모델과 체크포인트의 경로는 위의 실행·재현 명령을 따른다.
