# 지도 AI Assistant 평가 자료

지도 AI Assistant의 답변과 실행 계획을 검증하는 입력, 기대 결과, 실행 기록을 모아 둔다. 서버가 답변을 만들 때 읽는 자료는 [knowledge/](../knowledge/README.md)에 있다.

| 목적 | 현재 위치 | 이전 위치 |
| --- | --- | --- |
| 사용법 질문의 검색·답변과 지도 명령 회귀 확인 | [knowledge-answers/](knowledge-answers/)의 `dev-questions.jsonl`, `plan-regression.jsonl`, `dev-reports/` | `data/knowledge/` |
| 건물 인허가 질문을 알아듣는지, 다른 질문을 가로채지 않는지 확인 | [agent-routing/](agent-routing/)의 `bvd-license.jsonl`. `expected`가 `null`이면 기존 경로로 가야 한다. 자동 테스트가 읽는다 | 없음 |
| 자산 질문과 처음 보는 표현을 엉뚱한 도구가 가져가지 않는지 확인 | [agent-routing/](agent-routing/)의 `asset.jsonl`(개발용 50건), `unseen.jsonl`(62건). `expected`는 `도구:세부값`이고 `null`은 기존 경로다. `unseen.jsonl`은 단계 7-3 측정에 한 번 썼으므로, 규칙을 이 문항에 맞춰 고친 뒤에는 새 표현의 성능을 재는 데 쓸 수 없다 | 없음 |
| 로컬 LLM이 도구를 고르는 방식의 최종 확인 | [agent-routing/](agent-routing/)의 `fresh.jsonl`(64건). 2026-12-30에 한 번 썼다. 자동 테스트는 읽지 않는다 | 없음 |
| Red Zone 도구를 고르는지, 답할 수 없는 질문을 거절하는지 확인 | [agent-routing/](agent-routing/)의 `red-zone.jsonl`(50건, 답할 질문 25건). 선언과 코드를 보지 않은 별도 AI가 썼다. 프롬프트를 고정한 뒤 한 번 쓴다 | 없음 |
| 단일·복합 지도 명령과 되묻기 검증 | [map-planner/](map-planner/)의 P4 개발·최종 평가셋과 실행 기록 | `data/v4/` |
| 이전 의도 분류와 hybrid 기준선 재현 | [legacy-intent/](legacy-intent/)의 v2 평가셋, 가상 카탈로그와 과거 결과 | `data/v2/` |

잠긴 평가셋의 해시와 이미 작성된 실행 기록은 이동 전 값으로 보존한다. 이전 실행 기록의 경로는 표에서 새 위치를 찾을 수 있다. 보고서가 가리키는 `docs/plans.md`는 2026-12-30에 정리했으며 `git show 6d11192:docs/plans.md`로 볼 수 있다. `E-21` 같은 번호는 그 문서의 작업 번호다. 기능을 개발하는 동안에는 개발·회귀 입력을 사용한다. 검사 명령은 [도구 안내](../tools/README.md#개발-중-먼저-실행할-검사)에 있다.
