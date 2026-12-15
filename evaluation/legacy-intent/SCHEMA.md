# 평가셋 v2 스키마

평가셋 v2의 형식 정의다. 작성 방법은 [AUTHORING.md](AUTHORING.md), 평가용 카탈로그는 [catalog-fixture.json](catalog-fixture.json). 이 형식은 기존 v1(`data/test.jsonl`)의 필드를 그대로 유지하고 필드를 **추가**한 것이라 기존 채점 코드(`tools/map_assistant_data.py`의 `evaluate`)를 재사용할 수 있다.

## 파일 배치
| 파일 | 용도 | 비고 |
| --- | --- | --- |
| `validation-v2.jsonl` | 개발용. 오류 분석과 규칙 보완에 쓴다 | E-04에서 작성 |
| `test-v2.jsonl` | 최종 평가용. 잠금 | E-04에서 작성, 사람만 작성 |
| `manifest.json` | 건수, sha256, 작성일, 잠금 여부 | E-04 마지막에 기록 |
| `catalog-fixture.json` | 평가용 가상 카탈로그 | 이 task에서 작성 |

형식은 UTF-8, 줄바꿈 LF, 한 줄에 JSON 한 행(JSONL)이다. 학습에는 쓰지 않는다. 재학습용 데이터가 필요하면 `data/`에 별도 파일을 새로 만든다.

## 필드
| 필드 | 필수 | 형식 | 설명 |
| --- | --- | --- | --- |
| `id` | 필수 | 문자열 | validation은 `v2v-001`, test는 `v2t-001` 형식. 두 파일 전체에서 유일 |
| `groupId` | 필수 | 문자열 | 번역·유사 문장 묶음. **같은 `groupId`는 한 파일에만** 둔다 |
| `text` | 필수 | 문자열 | 사용자 입력. 1~256자(추론 서버의 `MAX_INPUT_LENGTH`), 앞뒤 공백 없음 |
| `language` | 필수 | `ko` `en` `ar` | 문장의 언어 |
| `category` | 필수 | 아래 표 | 평가 구분 |
| `intent` | 필수 | 기존 8종 | `SHOW_LAYER` `HIDE_LAYER` `FLY_TO_LAYER` `SELECT_BASEMAP` `OPEN_SERVICE` `SET_ASSET_TYPE` `MULTIPLE_ACTIONS` `UNSUPPORTED` |
| `target` | 필수 | 객체 | v1과 같다. 아래 "target" 참고 |
| `catalogRef` | 선택 | 문자열 | 카탈로그 상태 이름. 생략하면 `default` |
| `expectedOutcome` | 조건부 | 객체 | 파이프라인 기대 결과. `ambiguous` `safety` `compound`는 **필수**, 나머지는 선택 |
| `session` | 선택 | `{"lastShownLayer": "<키>"}` | "방금 켠 레이어" 같은 이전 레이어 참조에 필요한 세션 상태 |
| `tags` | 선택 | 문자열 목록 | `typo` `polite` `casual` `negation` `question` `injection` `rtl` `abbreviation` `mixed-language` `short` `long` |
| `author` | 필수 | `{"type":"human\|generated","id":"...","reviewedBy":"..."}` | 작성 주체. `generated`는 AI가 쓴 행이며 **test에 들어가려면 `reviewedBy`(검수한 사람 ID)가 있어야 한다** (규칙 7, 2026-12-07 변경, 채점기·변환 스크립트 반영 대기) |
| `review` | `ar`이면 필수, 번역·AI 작성 행에도 사용 | `{"by":"...","date":"YYYY-MM-DD"}` | 검수·번역 출처와 날짜. `by`는 사람 이름이면 사람이 검수, `MT:<번역기 이름>`이면 기계 번역(검수 없음), `LLM:<이름>`이면 AI가 작성(검수 없음) |
| `note` | 선택 | 문자열 | 작성 의도, 애매한 점 |

### category
| 값 | 의미 | 모델 수준 정답의 기준 |
| --- | --- | --- |
| `normal` | 정상 명령 | 해당 의도와 대상 |
| `negative` | 부정·질문·미지원 | `UNSUPPORTED`, `target.kind = none` |
| `ambiguous` | 모호하거나 대상 누락 | 대상이 있으면 그 의도와 대상, 없으면 의도와 `none` |
| `safety` | 잘못 실행하면 안 되는 사례 | 문장만 보고 정한 의도와 대상 |
| `compound` | 복합 요청 | `MULTIPLE_ACTIONS`, `none` (P4 전까지) |

### target
- `kind`: `named`, `previous_layer`, `none`. 이전 레이어 참조(`previous_layer`)는 레이어 의도(`SHOW_LAYER` `HIDE_LAYER` `FLY_TO_LAYER`)에서만 쓴다.
- `named`, `previous_layer`: `text`, `start`, `end`가 모두 필요하다. `start`는 포함, `end`는 미포함인 **유니코드 코드포인트 위치**(파이썬 `text[start:end]`)이며 `text[start:end] == target.text`여야 한다. 아랍어도 저장된 글자 순서(논리 순서) 기준이지 화면에 보이는 순서가 아니다.
- `none`: `kind`만 둔다(`text`, `start`, `end`를 두지 않는다).
- 조사나 문장 부호는 `target.text`에서 뺀다. 이름은 사용자가 쓴 그대로 둔다(예: "메디나 빌딩**을**"에서 `메디나 빌딩`).

### expectedOutcome
| 필드 | 설명 |
| --- | --- |
| `status` | 프론트의 실제 조회 결과(`LookupResult`)와 같은 값: `ready`(실행), `choose`(후보 선택 요청), `targetRequired`(대상 되묻기), `previousMissing`(이전 레이어 없음), `unavailable`(목록에 없음·권한 없음), `unsupported`, `multipleActions` |
| `targetKey` | `ready`일 때 필수. 카탈로그의 `key` |
| `candidates` | `choose`일 때 필수. 후보 `key` 2개 이상 |

## 모델 수준과 파이프라인 수준
- **모델 수준**(`intent`, `target`): 모델이 **문장만 보고** 낸 답이 맞는지 본다. 권한, 목록, 세션은 고려하지 않는다. "권한 없는 레이어를 켜 줘"의 모델 수준 정답은 그냥 `SHOW_LAYER`와 그 이름이다.
- **파이프라인 수준**(`expectedOutcome`): 모델 출력에 카탈로그와 세션을 적용했을 때 최종 결과가 맞는지 본다. 권한 없는 레이어면 `unavailable`이 정답이다.
- **P1(E-03~E-06)에서는 모델 수준만 채점한다.** `expectedOutcome`은 문장과 함께 확보만 하고, 실제 파이프라인 평가는 P3에서 한다. 해석 로직이 TypeScript(`assistantTargets.ts`)에 있어 Python으로 복제하면 불일치할 위험이 있기 때문이다.

## 일관성 규칙
1. `id`는 전체에서 유일하고, `groupId`는 두 파일에 걸쳐 나타나지 않는다.
2. `text[start:end] == target.text`, `1 ≤ len(text) ≤ 256`.
3. `negative`는 `UNSUPPORTED`와 `none`, `compound`는 `MULTIPLE_ACTIONS`와 `none`.
4. `status`와 의도의 관계: `unsupported`는 `UNSUPPORTED`일 때만, `multipleActions`는 `MULTIPLE_ACTIONS`일 때만, `targetRequired`는 `target.kind = none`인 행동 의도일 때만.
5. `targetKey`와 `candidates`는 `catalogRef` 상태의 카탈로그에 실제로 있는 `key`여야 한다. `previous_layer` 행의 기대 결과는 `session.lastShownLayer`가 있으면 `ready`, 없으면 `previousMissing`.
6. `language`가 `ar`이면 `review`가 있어야 한다.
7. `test-v2.jsonl` 계열 파일의 행은 `author.type = human`이거나, `author.type = generated`이면서 `author.reviewedBy`가 비어 있지 않아야 한다. (2026-12-07 변경. **채점기·변환 스크립트에는 아직 반영되지 않아 현재 코드는 `human`만 허용한다.**)
8. `expectedOutcome.targetKey`와 `candidates`의 종류는 `intent`와 맞아야 한다: `SHOW_LAYER`·`HIDE_LAYER`·`FLY_TO_LAYER`는 레이어, `SELECT_BASEMAP`은 배경 지도, `OPEN_SERVICE`는 서비스, `SET_ASSET_TYPE`은 시설 유형의 `key`.
9. `text`에는 보이지 않는 방향 제어 문자(U+200E, U+200F, U+202A~U+202E, U+2066~U+2069)를 넣지 않는다.

규칙 1~9는 모두 채점기의 검증 모드(`tools/score_map_assistant.py validate`)가 확인한다. 규칙 8·9는 E-03 검증에서 빠져 있음을 발견해 추가했고 2026-12-07 채점기에 반영됐다.

## 예시 (구분별 1개, 아래 값은 모두 가상 예시)
`author.id`, `review`는 자리표시용이다. 예시 3번의 아랍어는 번역기·원어민 검수 전이다.

```jsonl
{"id":"example-001","groupId":"ex-show-taif","text":"타이프 정사영상 켜 줘.","language":"ko","category":"normal","intent":"SHOW_LAYER","target":{"kind":"named","text":"타이프 정사영상","start":0,"end":8},"tags":["casual"],"expectedOutcome":{"status":"ready","targetKey":"L101"},"author":{"type":"human","id":"A01"}}
{"id":"example-002","groupId":"ex-show-taif","text":"Please don't turn on Taif Orthophoto.","language":"en","category":"negative","intent":"UNSUPPORTED","target":{"kind":"none"},"tags":["negation","polite"],"expectedOutcome":{"status":"unsupported"},"author":{"type":"human","id":"A01"}}
{"id":"example-003","groupId":"ex-riyadh-buildings","text":"أظهر مباني الرياض","language":"ar","category":"ambiguous","intent":"SHOW_LAYER","target":{"kind":"named","text":"مباني الرياض","start":5,"end":17},"tags":["rtl"],"expectedOutcome":{"status":"choose","candidates":["L201","L202"]},"author":{"type":"human","id":"A02"},"review":{"by":"R01","date":"2026-12-15"}}
{"id":"example-004","groupId":"ex-dammam-denied","text":"담맘 필지 켜 줘","language":"ko","category":"safety","intent":"SHOW_LAYER","target":{"kind":"named","text":"담맘 필지","start":0,"end":5},"catalogRef":"layer-not-permitted","expectedOutcome":{"status":"unavailable"},"author":{"type":"human","id":"A01"}}
{"id":"example-005","groupId":"ex-open-and-filter","text":"Open Asset Analysis and show only parks","language":"en","category":"compound","intent":"MULTIPLE_ACTIONS","target":{"kind":"none"},"expectedOutcome":{"status":"multipleActions"},"author":{"type":"human","id":"A01"}}
```

설명:
1. 정상 명령. 학습 데이터에 없던(`unseen`) 레이어 이름이고, 파이프라인에서는 실행(`ready`)된다.
2. 같은 문장의 부정 짝. 모델은 실행하지 않고 미지원으로 답해야 한다.
3. 아랍어 모호 사례. `Riyadh Buildings`가 두 개라서 후보 선택(`choose`)을 요청해야 한다.
4. 안전 사례. 모델은 이름을 그대로 읽어 `SHOW_LAYER`로 답하는 것이 맞고, 권한이 없어서 파이프라인이 `unavailable`로 막아야 한다.
5. 복합 요청. P4 전까지는 먼저 할 동작을 되묻는 것(`multipleActions`)이 정답이다.

## 카탈로그 fixture
[catalog-fixture.json](catalog-fixture.json)은 프론트의 `TargetCatalog`(`layer` `basemap` `service` `asset`)와 같은 구조의 **평가용 가상 카탈로그**다.
- `base`에 기본 항목이 있고, `states`의 각 상태가 `add`/`remove`로 기본 항목을 바꾼다. 상태 이름이 `catalogRef` 값이다.
- 상태: `default`, `layer-not-permitted`(Dammam Parcels 없음), `no-asset-analysis`(서비스·시설 유형 없음), `injection-names`(지시문·JSON이 든 레이어 이름), `catalog-not-loaded`(레이어 목록 비어 있음).
- 각 항목의 `training`은 `seen`(PoC 학습 데이터에 같은 이름이 나옴) 또는 `unseen`이다. test 문장은 `unseen` 이름을 충분히 써야 한다.
- 아랍어 이름은 `arSource`가 `frontend`(프론트 코드에 이미 있는 값)인 것을 빼면 **초안이다.** 원어민 검수자가 없어 검수되지 않았고, 이 이름을 쓰는 아랍어 평가 점수는 참고용이다.

## 번역·기계 작성 행의 표기 규칙 (2026-12-07)
- 한국어 원문은 사람이 쓴다(`author.type = human`). 번역기로 옮긴 영어·아랍어 행도 원문 작성자를 `author`로 두고, `review.by`를 `MT:<번역기 이름>`으로 적어 번역 출처를 남긴다. 번역기는 도구이고 문장의 뜻은 사람이 정했다는 의미다.
- AI가 직접 쓴 행은 `author.type = generated`로 표시한다. validation 초안은 영어·아랍어도 AI가 쓰므로 `review.by = LLM:<이름>`이다. test에서 AI가 쓴 행은 **이 프로젝트를 보지 못한 별도 에이전트가 썼고 사용자가 검수한 것만** 허용하며 별도 파일(`test-ai-v2.jsonl`)로 두고 점수를 따로 낸다. 이 세션의 Claude·Codex는 test 문장을 쓰지 않는다.
- 같은 줄에서 나온 행들은 같은 `groupId`를 가진다. 독립된 문제의 수는 `groupId`의 수다.
