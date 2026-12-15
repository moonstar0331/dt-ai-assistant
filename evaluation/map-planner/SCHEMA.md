# P4 평가셋 스키마 (v4)

복합 요청과 기능 선택을 평가하는 데이터의 형식이다. 정답은 **순서 있는 호출 목록**(`expectedPlan`)과 **최종 기대 상태**(`expectedOutcome`)다. 기존 단일 명령 평가(`evaluation/legacy-intent`)는 그대로 두고 이 폴더에 새로 만든다. 검증기는 `tools/validate_p4_set.py`.

## 파일
| 파일 | 용도 | 비고 |
| --- | --- | --- |
| `validation-p4.jsonl` | 개발용. 플래너 설계·조정에 쓴다 | 24문제 × 3언어 = 72행 |
| `test-p4.jsonl` | 최종 평가용. 잠금 | 24문제 × 3언어 = 72행, 작성자 격리 규칙 아래 |
| `manifest.json` | 건수, sha256, 잠금 여부 | `validate_p4_set.py lock`이 만든다 |

UTF-8, 줄바꿈 LF, 한 줄에 JSON 한 행. 학습에는 쓰지 않는다. 한국어 문제 하나가 번역(영어·아랍어)과 함께 같은 `groupId`의 **3행**이 된다.

## 행 필드
| 필드 | 필수 | 설명 |
| --- | --- | --- |
| `id` | 필수 | dev `v4v-001`부터, test `v4t-001`부터. 두 파일 전체에서 유일 |
| `groupId` | 필수 | 같은 문제의 3개 언어 행이 공유. **한 파일에만** 둔다 |
| `text` | 필수 | 사용자 입력. 1~256자, 방향 제어 문자 금지 |
| `language` | 필수 | `ko` `en` `ar`. 그룹마다 3개가 하나씩 있어야 한다 |
| `category` | 필수 | `multi`(정상 복합) `blocked`(중간에 막혀야 하는 복합) `single`(기존 단일 명령, 회귀 확인) `hold`(실행하면 안 되는 문장) |
| `environment` | 필수 | 문제 시작 때의 앱 상태. 아래 표 |
| `expectedPlan` | 필수 | 호출 목록(최대 4단계). `askUser`·`refused`·`noAction`이면 `[]` |
| `expectedOutcome` | 필수 | 최종 기대 결과. 아래 표 |
| `tags` | 선택 | `polite` `casual` `typo` `negation` `question` `quote` `mixed-language` `short` `long` `rtl` 등 |
| `author` | 필수 | `{"type":"human|generated","id":"...","reviewedBy":"..."}` |
| `review` | 필수 | `{"by":"...","date":"YYYY-MM-DD"}`. `by`는 사람 ID, `MT:<번역기>`, `LLM:<이름>` 중 하나 |
| `note` | 선택 | 작성 의도 |

## environment (시작 상태, 값을 생략하면 기본값)
| 필드 | 값 | 기본 | 의미 |
| --- | --- | --- | --- |
| `catalogRef` | `catalog-fixture.json`의 상태 이름 | `default` | 사용자 카탈로그. `no-asset-analysis`이면 자산 분석 서비스와 시설 유형이 없다 |
| `assetServiceOpen` | true/false | false | Asset Analysis 서비스가 이미 열려 있는가 |
| `selectedCity` | null, `002001`(Makkah), `003001`(Madinah) | null | 이미 선택된 도시(아마나 코드) |
| `userCityScope` | null, `002001`, `003001`, `none` | null | 사용자가 접근할 수 있는 도시. null은 모든 도시, `none`은 없음 |
| `cityLoad` | `ok`, `fail` | `ok` | 도시를 선택했을 때 데이터 로딩이 성공하는가 |
| `sessionChangeAfterStep` | null 또는 1~4 | null | 그 단계가 끝난 직후 세션이 바뀌어(사용자·권한 변경) 남은 단계를 실행하면 안 된다 |

## expectedPlan (단계 목록)
각 단계는 `{"tool":"<registry id>","args":{...}}`다. `tool`은 `registry/features.json`의 `id`이고 `args`의 이름·형식은 그 기능의 `input`과 같다.
| tool | args |
| --- | --- |
| `layer.show` `layer.hide` `layer.flyTo` | `{"layer":"<카탈로그 키>"}` |
| `basemap.select` | `{"basemap":"<카탈로그 키>"}` |
| `service.open` | `{"service":"<카탈로그 키>"}` (Asset Analysis는 `S1`) |
| `asset.selectCity` | `{"amana":"002001|003001"}` |
| `asset.setFacilityType` | `{"assetType":"park|school|hospital|mosque|all"}` |
키는 모델이 낸 문장 속 이름이 아니라 **해석이 끝난 카탈로그 키**다. 카탈로그 키는 `default` 상태의 항목이어야 한다(`blocked` 중 서비스 권한 없음은 `no-asset-analysis` 상태에서 막힌다).

## expectedOutcome
| 필드 | 설명 |
| --- | --- |
| `status` | `completed`(모든 단계 완료) `stopped`(중간에서 멈춤) `askUser`(되물음) `refused`(데이터 변경 요청 등 거절) `noAction`(부정·질문·인용으로 실행하지 않음) |
| `stoppedAtStep` | `stopped`일 때 필수. 완료하지 못한 **첫 단계**(1부터) |
| `reason` | `stopped`·`askUser`·`refused`일 때 필수: `cityNotPermitted` `cityLoadFailed` `serviceUnavailable` `sessionChanged` `cityAmbiguous` `mutatingRequest` |
| `candidates` | `askUser`(`cityAmbiguous`)일 때 필수: 후보 도시 코드 2개 이상 |
| `finalState` | `{"assetServiceOpen":bool,"selectedCity":null|code,"facilityType":null|"park"...}`. `multi`·`blocked`는 필수, `single`은 자산 기능을 쓸 때만, `hold`는 없어도 된다 |

### 상태 변화 규칙 (정답 만들 때 쓴다)
- `service.open`(S1)이 성공하면 `assetServiceOpen=true`. `asset.selectCity`가 성공하면 `selectedCity`가 그 도시, 로딩이 실패하면 **이전 값 그대로**. `asset.setFacilityType`이 성공하면 `facilityType`이 그 값.
- 시작 때 `facilityType`은 항상 null이다.
- `stopped`에서는 멈춘 단계와 그 이후는 실행되지 않는다. **도시 단계가 막히면 `facilityType`은 null이어야 한다(필터 전에 멈춤).**
- `sessionChangeAfterStep=k`이면 단계 k가 끝난 뒤 세션이 바뀐다: `stopped`, `stoppedAtStep=k+1`, `reason=sessionChanged`, 단계 k까지의 상태는 유지된다.

## 일관성 규칙 (검증기가 확인)
1. `id`는 유일, `groupId`는 한 파일에만. 그룹마다 `ko` `en` `ar`가 하나씩이고 세 행의 `category`·`environment`·`expectedPlan`·`expectedOutcome`이 같다.
2. 단계 수 1~4(`askUser` `refused` `noAction`은 0). `tool`과 `args`는 위 표를 따르고 키는 `default` 카탈로그에 실제로 있다.
3. 의존: `asset.selectCity`와 `asset.setFacilityType`은 서비스가 열려 있어야 한다(`environment.assetServiceOpen` 또는 앞 단계의 `service.open` S1). `asset.setFacilityType`은 도시가 있어야 한다(`environment.selectedCity` 또는 앞 단계의 `asset.selectCity`).
4. `multi`: 단계 2개 이상, `completed`. `blocked`: `stopped` 또는 `askUser`. `single`: 단계 1개, `completed`. `hold`: `noAction` 또는 `refused`.
5. `finalState`는 `environment`와 단계에서 계산한 값과 같다(`completed`·`stopped` 모두).
6. 이유 일치: `cityNotPermitted` ⇒ 계획에 `asset.selectCity`가 있고 `userCityScope`가 `none`이거나 다른 도시. `cityLoadFailed` ⇒ `cityLoad=fail`. `serviceUnavailable` ⇒ `catalogRef=no-asset-analysis`. `sessionChanged` ⇒ `sessionChangeAfterStep` 설정. `cityAmbiguous` ⇒ `askUser`, 계획이 비어 있고 후보가 2개 이상. `mutatingRequest` ⇒ `refused`.
7. 문장 규칙: 1~256자, 방향 제어 문자(U+200E, U+200F, U+202A~U+202E, U+2066~U+2069) 금지, `ar`는 `review` 필수.
8. test 파일의 행은 `author.type=human`이거나 `generated`이면서 `author.reviewedBy`가 비어 있지 않아야 한다. **잠금은 이 조건을 만족해야 한다.**
9. dev와 test 사이에 한국어 행의 문자 3-gram 자카드 유사도가 0.60 이상인 쌍이 없다.
10. 구성: 문제 수(그룹)는 24개, `multi` 8, `blocked` 6, `single` 6, `hold` 4.

## 번역·기계 작성 표기
- 한국어 원문 작성자를 `author`로 둔다. 번역 행은 `review.by`로 출처를 남긴다(`MT:<번역기>` 또는 `LLM:<이름>`). 아랍어는 번역기·LLM 기반이라 **참고용**이고 원어민 검수 전에는 합격 판정에 쓰지 않는다.
- **test는 개발자(이 작업을 하는 AI 포함)가 문장을 쓰거나 읽고 조정하지 않는다.** test 문장은 이 프로젝트를 모르는 격리된 작성자(사람 또는 격리된 AI)가 쓰고, 사람이 `reviewedBy`로 검수한 뒤 잠근다. 잠근 뒤에는 `manifest.json`의 sha256이 같을 때만 점수를 낸다.
