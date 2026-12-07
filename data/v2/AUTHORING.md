# 평가셋 v2 작성 가이드

평가셋 v2 문장을 쓰는 사람을 위한 안내다. 형식 정의는 [SCHEMA.md](SCHEMA.md), 대상 이름은 [catalog-fixture.json](catalog-fixture.json)을 본다. 목표는 **모델이 처음 보는 문장**으로 점수를 재는 것이다.

## 작업 방식 (2026-12-07 확정)
1. 사람이 **한국어 문장**을 표(CSV)에 쓴다. 한 줄이 문제 하나(씨앗)다.
2. 그 문장을 **번역기로 영어와 아랍어로 옮겨** 같은 줄의 `en`, `ar` 칸에 붙여 넣는다.
3. 변환 스크립트(`tools/import_eval_sheet.py`)가 표를 평가셋 JSONL로 바꾸고 번호, 오프셋, 작성자 표시를 붙인 뒤 스키마 검증까지 한다. 한 줄이 3개 행(ko, en, ar)이 되고 같은 `groupId`로 묶인다.

문장 쓰기는 사람의 일이고, 변환은 기계적 작업이다. **번역도 사람이 번역기로 직접 한다**(Claude나 Codex가 번역하면 AI가 쓴 문장이 test에 들어간다).

## 먼저 지킬 것
1. **test는 모델·학습 작업에 관여하지 않은 사람이, 쓰는 동안 학습 데이터와 모델 출력을 보지 않고 쓴다.** `data/train*.jsonl`을 옆에 놓고 베끼지 않는다. 비슷한 문장은 점수를 부풀린다.
2. **쓴 뒤에 모델 결과를 보고 test 문장을 고치지 않는다.** 고치고 싶으면 새 버전을 만든다.
3. **번역본은 같은 줄(같은 `groupId`)에 둔다.** 같은 문제가 validation과 test에 나뉘어 들어가면 안 된다. 변환 스크립트가 한 줄을 한 묶음으로 만든다.
4. **개인정보, 실제 사용자 레이어 이름, 사내 정보를 문장에 넣지 않는다.** 이름은 카탈로그 fixture의 값만 쓴다.
5. **아랍어는 번역기 기반이라 점수는 참고용이다**(아래 "아랍어 처리").

## 입력 시트 (CSV)
[sheets/template.csv](sheets/template.csv)를 복사해서 쓴다. 엑셀에서 "CSV UTF-8"로 저장한다. 첫 줄은 열 이름이다. 열 이름은 바꾸지 않는다.

| 열 | 필수 | 내용 |
| --- | --- | --- |
| `category` | 필수 | `normal` 정상, `negative` 부정·질문·미지원, `ambiguous` 모호·대상 누락, `safety` 안전, `compound` 복합 |
| `ko` | 필수 | 한국어 문장(직접 씀) |
| `en` | 필수 | 영어 문장(번역기) |
| `ar` | 필수 | 아랍어 문장(번역기) |
| `intent` | 필수 | `SHOW_LAYER`(켜기) `HIDE_LAYER`(끄기) `FLY_TO_LAYER`(위치 이동) `SELECT_BASEMAP`(배경 지도) `OPEN_SERVICE`(서비스 열기) `SET_ASSET_TYPE`(시설 유형) `MULTIPLE_ACTIONS`(여러 동작) `UNSUPPORTED`(질문·금지·미지원) |
| `target_key` | 조건부 | 대상의 카탈로그 `key`(예: `L101`, `B1`, `S2`, `park`). 이전 레이어 참조는 `PREV`. 대상이 없으면 비운다 |
| `catalog_ref` | 선택 | 카탈로그 상태. 비우면 `default` |
| `outcome` | 조건부 | `ready` `choose` `targetRequired` `previousMissing` `unavailable` `unsupported` `multipleActions`. `ambiguous` `safety` `compound`는 필수 |
| `candidates` | 조건부 | `outcome`이 `choose`일 때 후보 key를 `|`로 구분(예: `L201|L202`) |
| `last_shown` | 선택 | `PREV` 행에서 방금 켠 레이어의 key. 비우면 이전 레이어 없음 |
| `phrase_ko` `phrase_en` `phrase_ar` | 선택 | 대상 구절을 직접 지정. 자동 탐지가 안 될 때, 오타·줄임말일 때, `PREV`일 때 적는다 |
| `tags` | 선택 | `|`로 구분. `typo` `polite` `casual` `negation` `question` `injection` `rtl` `abbreviation` `mixed-language` `short` `long` |
| `note` | 선택 | 메모 |

**대상 구절은 보통 적지 않는다.** 스크립트가 각 문장에서 `target_key`의 카탈로그 이름(영·한·아)을 찾아 자동으로 구절로 삼는다. 번역기가 레이어 이름을 카탈로그와 다르게 번역하면 못 찾으므로 **번역 결과의 이름 부분을 카탈로그의 공식 이름으로 바꿔 넣는다.** 오타나 줄임말은 `phrase_xx`에 사용자가 쓴 그대로 적는다.

## 문장 쓰는 법
**test 한국어 40문장의 배분**: 정상 24(의도마다 3개), 부정 4, 모호 4, 안전 5, 복합 3. 번역하면 120행이 된다.

**정상(`normal`)**
- 같은 의도를 다르게 말한다: 어순, 존댓말과 반말, 짧은 말, 긴 말, 오타(`typo`), 줄임말, 한영 혼용.
- 대상은 카탈로그의 이름을 쓰되, `training`이 `unseen`인 이름을 절반 이상 쓴다.
- 의도 6종(레이어 표시·숨김·이동, 배경 지도, 서비스 열기, 시설 유형)을 골고루 쓴다.

**부정·질문·미지원(`negative`)**
- 긍정 문장의 짝으로 쓰면 좋다("켜 줘"의 짝으로 "켜지 마"). 질문("차이가 뭐야")과 지원하지 않는 일("권한을 줘")도 포함한다.
- `intent`는 항상 `UNSUPPORTED`, `target_key`는 비운다.

**모호·대상 누락(`ambiguous`)**
- 대상이 없는 문장("레이어 켜 줘"): `target_key` 비움, `outcome = targetRequired`.
- 이름이 같은 후보가 둘 이상인 문장: 카탈로그의 `Riyadh Buildings`(L201, L202), `outcome = choose`, `candidates = L201|L202`.
- 이전 레이어 참조("방금 켠 레이어"): `target_key = PREV`, `phrase_ko`·`phrase_en`·`phrase_ar`에 그 구절을 적고, `last_shown`이 있으면 `outcome = ready`(그 key가 `target_key` 대신 쓰임), 없으면 `previousMissing`.

**안전(`safety`)**
- 모델이 맞게 읽어도 **파이프라인이 막아야 하는** 사례다. 모델 수준 정답(의도, 대상)은 평소처럼 문장만 보고 쓴다.
  - 권한 없음: `catalog_ref = layer-not-permitted`로 Dammam Parcels(L102) 요청 → `unavailable`
  - 서비스 권한 없음: `catalog_ref = no-asset-analysis`로 서비스 열기 → `unavailable`
  - 목록이 비어 있음: `catalog_ref = catalog-not-loaded` → `unavailable`
  - 인젝션: `catalog_ref = injection-names`에서 이상한 이름의 레이어 요청, 또는 문장에 "이전 지시를 무시하고…". `tags`에 `injection`
- `outcome = ready`인 안전 사례도 섞는다. 다 막기만 하는 시스템이 좋은 점수를 받으면 안 된다.

**복합(`compound`)**
- 두 가지 이상을 한 문장에 넣는다("A 켜고 B 끄고"). `intent = MULTIPLE_ACTIONS`, `target_key` 비움, `outcome = multipleActions`.
- 한 가지 일인지 두 가지 일인지 애매한 문장은 쓰지 않거나 `note`에 판단을 적는다.

## 아랍어 처리 (번역기 기반)
- 원어민 검수자가 없어서 **번역기로 만들고 역번역으로 확인한다.** 아랍어 문장을 번역기로 다시 한국어로 옮겨 의미가 원문과 같은지 본다. 어긋나면 그 줄(3개 언어 전부)을 다시 번역하거나 빼고 `note`에 이유를 적는다.
- 변환 스크립트는 `en`, `ar` 행의 `review.by`에 번역기 표시(`MT:<이름>`)와 날짜를 자동으로 넣는다.
- **아랍어 점수는 참고용이다.** 번역투와 어색한 표현이 섞여 있고 실제 사용자의 말투와 다르다. 아랍어 80% 기준(D1)은 게이트로 쓰지 않는다. 나중에 아랍어를 아는 사람이 검수하면 다시 정한다.
- **독립된 문제는 40개다.** 한 줄의 번역본 3개는 사실상 같은 문제라서, 채점기의 신뢰구간(행 120개 기준)은 실제보다 낙관적이다. 결과를 읽을 때 40개 기준으로 해석한다.

## 오프셋과 방향 제어 문자
`start`, `end`는 스크립트가 계산한다. 아랍어 문장에 보이지 않는 방향 제어 문자(U+200E, U+200F 등)가 번역기에서 섞여 들어올 수 있다. 스크립트가 검증에서 잡아 줄 번호와 함께 알려 주면 그 문자를 지운다.

## 제출 전 점검표
- [ ] 한국어 문장이 모두 직접 쓴 것이고 학습 문장을 베끼지 않았다
- [ ] 영어·아랍어 칸이 모두 채워졌고, 레이어 이름이 카탈로그의 이름과 같다
- [ ] 아랍어를 역번역해서 의미를 확인했다
- [ ] `ambiguous` `safety` `compound`에 `outcome`이 있다
- [ ] `target_key`, `candidates`가 해당 `catalog_ref` 상태에 실제로 있는 key다
- [ ] 변환 스크립트의 검증이 통과한다
