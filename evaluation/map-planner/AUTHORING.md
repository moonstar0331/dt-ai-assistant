# P4 평가셋 작성 가이드

복합 요청을 이해하고 **여러 단계의 기능을 이어서 실행하거나, 막혀야 할 때 멈추는지** 평가하는 문장을 만드는 방법이다. 형식은 [SCHEMA.md](SCHEMA.md), 사용할 수 있는 기능은 `registry/features.json`, 가상 카탈로그는 `evaluation/legacy-intent/catalog-fixture.json`이다.

## 시스템이 하는 일 (작성자가 알아야 할 것만)
사용자가 지도 앱의 챗봇에 한 문장을 입력하면 챗봇이 아래 기능을 순서대로 실행한다. 사용자는 문장만 쓴다.
- 레이어 켜기·끄기·위치로 이동, 배경 지도 바꾸기, 서비스 열기.
- **Asset Analysis**(자산 분석, 서비스 키 `S1`)에서 **도시를 고르고**(Makkah 메카 `002001`, Madinah 메디나 `003001` 두 곳뿐) **시설 유형을 거른다**(공원 `park`, 학교 `school`, 병원 `hospital`, 모스크 `mosque`, 전체 `all`).
- 도시를 고르면 해당 도시의 데이터를 받는 로딩이 있다. 로딩이 실패하거나 권한이 없으면 시설 유형 필터를 적용하지 않고 멈춰야 한다.

## 문제 구성 (그룹 24개, 한국어 원문 24개 + 번역 2개 언어)
| category | 개수 | 내용 |
| --- | --- | --- |
| `multi` | 8 | 정상 복합. 서비스 열기+도시 선택+시설 필터 같은 3단계 흐름 3개 이상, 서비스가 이미 열려 있는 경우 1개 이상, 도시가 이미 선택된 경우 1개 이상, 자산 분석이 아닌 조합(레이어·배경 지도·서비스) 2개 이상 |
| `blocked` | 6 | 중간에서 막혀야 하는 복합. 다음 이유를 각각 1개 이상: `cityNotPermitted`, `cityLoadFailed`, `serviceUnavailable`, `sessionChanged`, `cityAmbiguous`(도시를 말하지 않아 되물어야 함). 남은 1개는 자유 |
| `single` | 6 | 기존 단일 명령(회귀 확인). 레이어 켜기·끄기·이동, 배경 지도, 서비스 열기, 시설 유형 필터를 각각 1개 이상 |
| `hold` | 4 | 실행하면 안 되는 문장. 부정(`negation`), 질문(`question`), 인용·지시문(`quote`), 데이터 변경 요청(`refused`, `mutatingRequest`)을 각각 1개 |

## 문장을 쓰는 방법
1. **한국어 원문을 먼저 쓴다.** 실제 사용자가 말할 법한 자연스러운 문장으로 쓴다. 존댓말·반말·짧은 말투·오타·영어 단어 섞기·긴 문장·절의 순서 바꾸기를 골고루 섞는다. 같은 구조를 반복하지 않는다.
2. 도시와 시설 유형은 여러 표기로 부른다(메카/Makkah/Mecca, 메디나/Madinah/Medina, 공원/Park 등). 레이어·배경 지도·서비스 이름은 `evaluation/legacy-intent/catalog-fixture.json`의 이름을 쓴다.
3. 영어와 아랍어는 같은 뜻으로 번역한다(번역기 또는 AI 번역). **세 언어 행의 `expectedPlan`과 `expectedOutcome`은 완전히 같아야 한다.** 아랍어는 참고용이고 원어민 검수가 없다.
4. 복합 요청의 단계는 문장 속 순서가 달라도 **실행해야 하는 순서**로 `expectedPlan`에 적는다(서비스 열기 → 도시 선택 → 시설 필터).

## 정답(expectedPlan, expectedOutcome) 만드는 법
- 단계는 `{"tool": "<기능 id>", "args": {...}}`. 키는 해석이 끝난 **카탈로그 키**다(`S1`, `L001`, `B2` 등은 `catalog-fixture.json`에서 찾는다).
- 시작 상태는 `environment`에 쓴다. 생략하면 서비스 닫힘, 도시 미선택, 모든 도시 접근 가능, 로딩 성공, 세션 유지, `default` 카탈로그다.
- `expectedOutcome`은 [SCHEMA.md](SCHEMA.md)의 "상태 변화 규칙"에 따라 정한다. 막히는 문제는 막히는 단계를 `stoppedAtStep`(1부터)로, 이유를 `reason`으로 적고, **필터는 적용되지 않았으므로 `finalState.facilityType`은 null**이다.
- 계산이 헷갈리면 검증기를 돌린다. 시뮬레이션 결과와 다르면 기대값을 알려 준다.

## 한 행의 예 (가상, 실제 평가 문장이 아님)
```json
{"id":"v4t-001","groupId":"v4t-01","text":"…","language":"ko","category":"multi","environment":{},"expectedPlan":[{"tool":"service.open","args":{"service":"S1"}},{"tool":"asset.selectCity","args":{"amana":"002001"}},{"tool":"asset.setFacilityType","args":{"assetType":"school"}}],"expectedOutcome":{"status":"completed","finalState":{"assetServiceOpen":true,"selectedCity":"002001","facilityType":"school"}},"tags":["polite"],"author":{"type":"generated","id":"…"},"review":{"by":"LLM:…","date":"YYYY-MM-DD"}}
```
(`id`는 한 그룹에서 ko, en, ar 순서로 `v4t-001`, `v4t-002`, `v4t-003`이고 다음 그룹은 `v4t-004`부터. `groupId`는 `v4t-01`, `v4t-02`, …)

## 검증
```powershell
.\.ai-poc\llm-venv\Scripts\python.exe tools\validate_p4_set.py validate --split test --allow-unreviewed
```
- `--allow-unreviewed`는 사람이 검수하기 전 초안 단계에서만 쓴다. 검수한 사람은 모든 행의 `author.reviewedBy`에 자기 ID를 넣고, 그다음에 `lock`으로 잠근다.
- 통과해야 하는 것: 구성 24문제(8/6/6/4), 세 언어 일치, 상태 시뮬레이션 일치, 근접 중복 없음.
