# 개발 및 평가 데이터

지도 Assistant를 실행할 때 쓰는 설명 자료는 [지식 카드](../knowledge/cards/)에 있다. 이 폴더의 입력과 결과는 기능을 개발하고 비교할 때 쓴다.

| 확인할 내용 | 어디서 보는가 |
| --- | --- |
| 사용법을 제대로 답하는가 | `knowledge/dev-questions.jsonl`과 [지식 검색·답변 평가 기록](knowledge/dev-reports/) |
| 지식 답변 기능을 고친 뒤에도 지도 명령이 같은가 | `knowledge/plan-regression.jsonl` |
| 단일·복합 지도 명령과 되묻기를 어떻게 검증하는가 | `v4/validation-p4.jsonl`과 [P4 형식](v4/SCHEMA.md). 잠긴 최종 평가와 실행 기록은 `v4/` 안의 파일과 `reports/`에 있다. |
| 현재 플래너 이전의 v3·hybrid 기준선은 어떻게 비교했는가 | `v2/`의 개발·평가 입력, 카탈로그 고정 자료, [과거 보고서](v2/reports/) |
| 초기 LoRA 데이터는 어떻게 만들었는가 | [v1 보관 폴더](archive/v1/)의 분할 원본, 학습·보강 파일, 잠긴 최종 평가셋과 [데이터 매니페스트](MANIFEST.md). |

변경을 반복해서 확인할 때는 개발·회귀 입력을 사용한다. 잠긴 최종 평가셋은 개발 입력이나 프롬프트 예시로 사용하지 않는다. 폴더별 실행 명령은 [도구 안내](../tools/README.md)에 있다.

초기 기록에 나오는 루트의 `map-assistant-training-examples.jsonl`과 `data/` 바로 아래 분할·보강 파일은 이제 `data/archive/v1/`에서 같은 파일명으로 찾을 수 있다. v2와 P4는 기존 매니페스트와 평가 스크립트의 경로를 사용한다.
