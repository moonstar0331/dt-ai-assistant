# archive: PoC 당시 상세 기록

> 이 문서는 PoC 당시 상세 기록 9개를 한 파일로 합친 것이다. 아래 표의 파일명은 합치기 전 원본 파일명이다. 본문은 헤더 단계와 링크 경로만 바꾸고 그대로 두었다.

**수정하지 않는 기록이다.** 현재 유효한 내용은 [../docs/](poc-result.md)에 있다. 아래 표는 각 파일이 무엇을 담고 있고 언제 볼 필요가 있는지 정리한 색인이다. 이 저장소는 아직 git으로 관리되지 않으므로 이 파일들을 삭제하지 않는다.

| 파일 | task | 담고 있는 내용 | 이럴 때 본다 |
| --- | --- | --- | --- |
| [map-assistant-intents.md](archive.md#t01-지도-챗봇의-의도대상-라벨과-명령-형식) | T01 | 의도 8종, 대상 라벨 형식, 모델 출력에서 지도 실행 명령을 만드는 규칙, 대표 문장 | 의도나 JSON 형식을 바꿀 때 |
| [map-assistant-training-data.md](archive.md#t02-한국어영어-명령-학습-예문) | T02 | 예문에 붙인 정답과 파일 읽는 법 | 학습 데이터를 직접 쓸 때 |
| [map-assistant-evaluation.md](archive.md#t03-데이터-분할과-모델-평가-도구) | T03 | 데이터 분할, 채점 항목, 키워드 기준선 | 평가 도구 동작이 궁금할 때 (E-05 참고) |
| [map-assistant-first-model.md](archive.md#t04-지도-명령을-이해하는-첫-모델) | T04 | 첫 모델이 입력을 받는 과정과 학습 결과 | 첫 모델이 왜 바뀌었는지 볼 때 |
| [map-assistant-model-review.md](archive.md#t05-모델-오류-분석과-명령-확인-기준) | T05 | 오류 유형, 예문 보강, 되묻는 경우의 기준 | 오류 분석 방식을 참고할 때 |
| [map-assistant-generative.md](archive.md#t04t05-로컬-생성형-llm의-학습과-확인-기준) | T04–T05 | 생성형 LoRA 학습, 같은 검증 22문장 비교 표, 로컬 재현 방법, 기능·예문 추가법 | 모델을 다시 학습하거나 점수 출처를 확인할 때 |
| [map-assistant-inference.md](archive.md#t12-학습-모델을-지도-대화창에-연결) | T12 | 추론 서버 실행, 요청에서 실행까지 흐름, 사내 연결 시 주의, 통합 검증 기록 | 서버·프론트 연결을 고칠 때 |
| [map-assistant-poc.md](archive.md#지도-플랫폼-공통-ai-챗봇-poc-설계) | 전체 | 최초 설계와 T01~T13 작업 목록·검증 시나리오 | 완료 기준 원문을 볼 때 |
| [map-assistant-poc-guide.md](archive.md#지도-ai-assistant-poc-구현-설명서) | 전체 | 초기 입문 설명서 | [guide-llm-beginners.md](guide-llm-beginners.md)로 대체됨 |

## 어디를 먼저 볼까
- 점수의 출처: `map-assistant-generative.md`의 "같은 검증 문장 22개로 비교".
- 모델 재학습 명령: 같은 파일의 "로컬에서 따라 해보기".
- 서버·프록시 설정: `map-assistant-inference.md`의 "로컬에서 실행"과 "사내 환경에 연결할 때".

## 참고
- 이 기록의 명령은 프로젝트 루트(`dt-ai-assistant`)에서 실행하도록 경로를 바꿔 두었다. 기록 속 `.ai-pocenv`(T04용 구형 환경)는 현재 `D:\dt-cloud\.ai-pocenv`에 남아 있다. 그 외 내용은 작성 당시 그대로다.
- `map-assistant-poc.md`(약 47KB)와 `poc-guide`는 현재 문서와 내용이 겹친다. 새 작업 근거로는 `docs/`를 우선한다.

---

## T01. 지도 챗봇의 의도·대상 라벨과 명령 형식

“메디나 빌딩을 보여줘”의 정답은 **의도 `SHOW_LAYER`**와 **대상 `메디나 빌딩`**이다. AI가 이 두 값을 배우면, 앱은 현재 사용자의 Layer Management 목록에서 실제 레이어를 찾아 켠다. 이 문서는 T02에서 예문에 정답을 붙일 때 쓰는 기준과, 이후 앱이 모델 결과를 실행 명령으로 바꿀 때 쓰는 형식을 정한다. [PoC 설계서](archive.md#지도-플랫폼-공통-ai-챗봇-poc-설계)

### 1. 의도 정답 고르기

문장 전체를 읽고 사용자가 실제로 요청한 화면 동작을 찾는다. 동작이 하나면 해당 의도를 고른다. 두 번 이상의 실행을 요청하면 `MULTIPLE_ACTIONS`, 지원 범위에서 실행할 동작을 정할 수 없으면 `UNSUPPORTED`로 적는다.

| 의도 라벨 | 어떤 문장에 붙이나 | 대표 입력 |
| --- | --- | --- |
| `SHOW_LAYER` | 지도 레이어를 표시해 달라고 한다. | 메디나 빌딩을 띄워 줘 |
| `HIDE_LAYER` | 지도 레이어를 숨겨 달라고 한다. | 메디나 빌딩 레이어 꺼 줘 |
| `FLY_TO_LAYER` | 레이어 위치로 카메라를 옮겨 달라고 한다. | 메디나 빌딩 위치로 이동해 줘 |
| `SELECT_BASEMAP` | 지도의 배경을 바꿔 달라고 한다. | 배경지도를 위성영상으로 바꿔 줘 |
| `OPEN_SERVICE` | 지도 플랫폼의 서비스 화면을 열어 달라고 한다. | Asset Analysis를 열어 줘 |
| `SET_ASSET_TYPE` | Asset Analysis에서 시설 유형을 골라 달라고 한다. | 공원만 보여줘 |
| `MULTIPLE_ACTIONS` | 서로 다른 동작이나 서로 다른 대상에 대한 실행을 한 문장에 함께 요청한다. | Asset Analysis 열고 공원만 보여줘 |
| `UNSUPPORTED` | 지원 외 기능, 일반 질문, 순수 금지 표현, 동작을 특정할 수 없는 입력이다. | 메디나 빌딩을 켜지 마 |

- **부정 표현** “켜지 마”는 켜기를 금지하는 말이므로 앱의 현재 표시 상태를 유지한다. “꺼 줘”나 “안 보이게 해 줘”는 숨기는 동작을 요청하므로 `HIDE_LAYER`로 적는다.
- **대상과 동작이 각각 몇 개인지** “메디나 빌딩이랑 제다 빌딩을 보여줘”는 레이어 표시를 두 대상에 요청했으므로 `MULTIPLE_ACTIONS`다. “메디나 빌딩 좀 보여줄 수 있어?”는 질문 형태의 단일 표시 요청이다.
- **‘보여줘’의 대상** “공원만 보여줘”는 시설 유형 필터, “공원 레이어를 켜 줘”는 지도 레이어 표시다. “공원이 몇 개야?”는 시설 수를 묻는 질문이므로 현재 지원 범위에서는 `UNSUPPORTED`다.
- **대상 생략** “레이어를 켜 줘”는 `SHOW_LAYER` 의도가 있고 대상 이름이 없다. “보여줘”처럼 레이어 표시인지 시설 필터인지 동작을 특정할 단서도 없다면 `UNSUPPORTED`로 적고 앱에서 지원하는 요청을 안내한다.

### 2. 대상 정답 표시하기

| 대상 유형 | 무엇을 표시하나 | 예시 |
| --- | --- | --- |
| `named` | 대상 이름이나 대상 후보를 찾는 데 필요한 구절을 원문에서 고른다. | `메디나 빌딩`, `위성영상`, `건물 레이어`, `공원` |
| `previous_layer` | 같은 대화에서 앞서 켠 레이어를 가리키는 구절을 표시한다. | `방금 켠 레이어`, `방금 켠 거`, `the layer you just showed` |
| `none` | 실행할 대상 구절이 없거나, 이 라벨에서 단일 대상을 정하지 않는다. | `레이어를 켜 줘`, `MULTIPLE_ACTIONS`, `UNSUPPORTED` |

- 이름 뒤의 한국어 조사와 요청 표현은 구절에서 뺀다. “메디나 빌딩을 보여줘”에서는 `메디나 빌딩`을 고른다. “메디나 빌딩 레이어를 켜 줘”처럼 `레이어`가 기능 종류를 설명하면 `메디나 빌딩`을 고른다. “건물 레이어 보여줘”처럼 대상 이름이 없고 유형 자체가 대상을 좁힐 단서라면 `건물 레이어`를 통째로 고른다.
- 이름의 띄어쓰기와 오타는 원문 그대로 기록한다. “메디나빌딩 띄워 줘”의 구절은 `메디나빌딩`이다. 필요하면 이후 앱에서 별칭과 실제 후보를 연결한다.
- 대상 구절이 있어도 현재 앱 목록에서 하나로 좁혀지지 않을 수 있다. “건물 레이어 보여줘”는 `SHOW_LAYER`와 `named`로 라벨링하고, 실제 후보가 여러 개라면 앱에서 되묻는다. 접근 가능한 후보가 없는 경우에도 문장의 의도와 대상 라벨은 그대로다.
- 이전 레이어를 가리키는 문장은 대화 이력의 유무와 관계없이 `previous_layer`로 적는다. 앱은 현재 지도 세션의 마지막 표시 성공 레이어를 확인하고, 기록이 없거나 현재 목록에서 접근할 수 없으면 실행을 보류한다.

#### 정답 기록 예시

학습용 정답의 `start`는 대상 구절 첫 문자의 위치이고, `end`는 구절 바로 뒤 문자 위치다. 원문 맨 앞을 0으로 세고 유니코드 문자 단위로 기록한다. 대상이 `none`이면 `kind`만 기록한다.

```json
{
  "text": "메디나 빌딩을 보여줘",
  "language": "ko",
  "intent": "SHOW_LAYER",
  "target": { "kind": "named", "text": "메디나 빌딩", "start": 0, "end": 6 }
}
```

이 예에서는 Python에서 `text[0:6]`으로 문장을 잘랐을 때 대상 구절 `메디나 빌딩`이 나온다. T02에서 `named`와 `previous_layer`에 붙인 모든 위치를 같은 방법으로 확인할 수 있다.

### 3. 모델 출력에서 지도 실행 명령 만들기

생성형 모델은 `intent`와 `target`이 담긴 JSON을 반환한다. `target`은 `named` 또는 `previous_layer`일 때 `kind`와 원문의 `text`를 포함하고, `none`은 `kind`만 포함한다. 기존 인코더 비교 모델은 여기에 0과 1 사이의 의도 판단 점수 `confidence`도 반환한다. 생성형 응답은 형식과 원문 대상 구절을 확인한 뒤 조회한다. [생성형 응답 확인 기준](archive.md#지도에서-대상을-조회하기-전-확인할-내용)

| 모델 의도 | 지도 실행 명령 | 모델 결과를 어떻게 연결하나 |
| --- | --- | --- |
| `SHOW_LAYER` | `set_layer_visibility` | `targetKey`에 조회된 레이어 후보 키를 넣고 `visible`을 `true`로 설정한다. |
| `HIDE_LAYER` | `set_layer_visibility` | `targetKey`에 조회된 레이어 후보 키를 넣고 `visible`을 `false`로 설정한다. |
| `FLY_TO_LAYER` | `fly_to_layer` | 조회된 레이어 후보 키를 `targetKey`에 넣는다. 카메라만 이동한다. |
| `SELECT_BASEMAP` | `select_basemap` | 조회된 배경지도 후보 키를 `targetKey`에 넣는다. |
| `OPEN_SERVICE` | `open_service` | 조회된 서비스 메뉴 후보 키를 `targetKey`에 넣는다. |
| `SET_ASSET_TYPE` | `set_asset_type` | `assetType`에 `park`, `school`, `hospital`, `mosque`, `all` 중 확인한 값을 넣는다. |
| `MULTIPLE_ACTIONS` | 확인 질문 | 한 번에 할 동작을 고르도록 되묻는다. |
| `UNSUPPORTED` | 미지원 안내 | 요청을 적용하지 않고 챗봇에서 지원하는 동작을 안내한다. |

예를 들어 모델에서 `{ "intent": "HIDE_LAYER", "target": { "kind": "named", "text": "메디나 빌딩" } }`을 받으면, 앱은 현재 목록에서 `Madinah Buildings`를 찾는다. 이 요청에 할당한 후보 키가 `layer-1`이라면 실행 명령은 다음과 같다.

```json
{
  "kind": "command",
  "action": "set_layer_visibility",
  "targetKey": "layer-1",
  "visible": false
}
```

앱은 후보가 하나이고 현재 화면에서 실행할 수 있을 때만 명령을 만든다. 이름이 빠졌거나 후보가 여러 개면 되묻는다. 후보가 없거나 필요한 서비스가 준비되지 않았다면 사용할 수 없거나 먼저 서비스를 열어야 한다고 안내한다. 레이어 표시는 기존 SDK의 켜기·끄기 함수로 처리하므로, 같은 `visible` 값이 반복돼도 표시 상태가 뒤집히지 않는다. [레이어 표시 함수](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/state/layerStore.ts#L357) · [카메라 이동 함수](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/flyToLayer.ts#L18) · [시설 유형 변경 함수](../../asset-analysis/partner-front-asset/src/components/AssetMonitoring/panels/RightPanel.tsx#L569)

### 4. 정답을 붙여 본 대표 문장

| 사용자 문장 | 의도 정답 | 대상 유형과 구절 | 예상 동작 |
| --- | --- | --- | --- |
| 메디나 빌딩을 보여줘 | `SHOW_LAYER` | `named` · 메디나 빌딩 | 현재 목록의 메디나 건물 레이어를 켠다. |
| Could you show Madinah Buildings? | `SHOW_LAYER` | `named` · Madinah Buildings | 부탁하는 표현도 레이어를 켜는 요청이다. |
| 메디나빌딩 띄워 줘 | `SHOW_LAYER` | `named` · 메디나빌딩 | 원문 구절을 기록하고 앱에서 이름을 찾는다. |
| Hide Madinah Buildings | `HIDE_LAYER` | `named` · Madinah Buildings | 레이어를 끈다. |
| 메디나 빌딩 안 보이게 해 줘 | `HIDE_LAYER` | `named` · 메디나 빌딩 | 레이어를 끈다. |
| 메디나 빌딩을 켜지 마 | `UNSUPPORTED` | `none` | 표시 상태를 유지한다. |
| 메디나 빌딩 위치로 이동해 줘 | `FLY_TO_LAYER` | `named` · 메디나 빌딩 | 카메라만 이동한다. |
| Switch the basemap to satellite | `SELECT_BASEMAP` | `named` · satellite | 현재 목록의 위성 배경지도를 선택한다. |
| Asset Analysis를 열어 줘 | `OPEN_SERVICE` | `named` · Asset Analysis | 현재 사용자 메뉴에서 서비스를 연다. |
| 공원만 보여줘 | `SET_ASSET_TYPE` | `named` · 공원 | Asset Analysis의 Park 탭 동작을 실행한다. |
| Show all facility types in Asset Analysis | `SET_ASSET_TYPE` | `named` · all facility types | Asset Analysis의 시설 유형을 `all`로 적용한다. |
| 공원 레이어를 켜 줘 | `SHOW_LAYER` | `named` · 공원 | 일치하는 지도 레이어가 있을 때 켠다. |
| 방금 켠 레이어 다시 꺼 줘 | `HIDE_LAYER` | `previous_layer` · 방금 켠 레이어 | 이전 대상이 유효하면 끄고, 기록이 없으면 레이어 이름을 묻는다. |
| 건물 레이어 보여줘 | `SHOW_LAYER` | `named` · 건물 레이어 | 일치하는 도시 후보가 여러 개면 고르도록 묻는다. |
| 레이어를 켜 줘 | `SHOW_LAYER` | `none` | 어떤 레이어인지 묻는다. |
| Asset Analysis 열고 공원만 보여줘 | `MULTIPLE_ACTIONS` | `none` | 두 동작 중 무엇을 먼저 할지 묻는다. |
| 메디나 빌딩이랑 제다 빌딩을 보여줘 | `MULTIPLE_ACTIONS` | `none` | 어느 레이어를 먼저 표시할지 묻는다. |
| How many parks are there? | `UNSUPPORTED` | `none` | 통계 조회는 현재 PoC에서 미지원이라고 안내한다. |

T02에서는 위 표처럼 문장마다 `문장`, `언어`, `의도`, `대상 유형`을 적고, 원문 구절이 있는 대상에 `text`, `start`, `end`를 추가한다. “어느 메뉴가 현재 보이는가”나 “이전에 레이어를 켰는가”처럼 문장 밖의 상태는 예상 동작을 검토할 때 사용한다.


---

## T02. 한국어·영어 명령 학습 예문

지도 챗봇 PoC 시나리오를 바탕으로 **한국어 64개와 영어 64개, 총 128개**의 예문을 작성했다. 메디나 빌딩 표시와 숨김, 위치 이동, 배경지도 변경, 서비스 열기, 시설 유형 필터 외에도 복합 요청과 미지원 요청을 포함한다. 각 의도에 한국어와 영어를 8개씩 배정했다. [학습 예문 JSONL](../map-assistant-training-examples.jsonl) · [T01 라벨링 기준](archive.md#t01-지도-챗봇의-의도대상-라벨과-명령-형식)

### 예문에 붙인 정답

| 문장 | 의도 | 대상 유형과 구절 |
| --- | --- | --- |
| 메디나 빌딩을 보여줘 | `SHOW_LAYER` | `named` · 메디나 빌딩 |
| 방금 켠 레이어 다시 꺼 줘 | `HIDE_LAYER` | `previous_layer` · 방금 켠 레이어 |
| 레이어를 켜 줘 | `SHOW_LAYER` | `none` · 실행 전에 이름을 묻는 경우 |
| Asset Analysis 열고 공원만 보여줘 | `MULTIPLE_ACTIONS` | `none` · 동작 선택을 묻는 경우 |
| 메디나 빌딩을 켜지 마 | `UNSUPPORTED` | `none` · 현재 상태를 유지하는 경우 |

대상 이름을 원문에서 찾는 예문은 78개, 앞서 표시한 레이어를 가리키는 예문은 6개, 단일 대상 구절을 기록하지 않는 예문은 44개다. `none`은 동작까지 없다는 뜻은 아니다. 예를 들어 “레이어를 켜 줘”에는 `SHOW_LAYER` 의도가 있고, 레이어를 고르는 데 필요한 이름이 빠져 있다.

### 파일 읽는 법

`JSONL`은 한 줄에 JSON 객체 하나를 저장한다. 데이터의 첫 줄을 펼치면 다음과 같다.

```json
{
  "id": "t02-001",
  "groupId": "madinah-visibility",
  "text": "메디나 빌딩을 보여줘",
  "language": "ko",
  "intent": "SHOW_LAYER",
  "target": { "kind": "named", "text": "메디나 빌딩", "start": 0, "end": 6 }
}
```

- `text`는 모델에 넣을 사용자 문장이고, `intent`와 `target`은 모델이 배울 정답이다.
- `start`와 `end`는 원문의 문자 위치다. `start`의 문자를 포함하고 `end`의 문자 직전까지 읽는다. 이름이 붙여 쓰였거나 오타가 있어도 원문 그대로 기록한다. `target.kind`가 `none`인 줄에는 위치가 없다.
- `id`는 문장을 찾기 위한 번호다. `groupId`는 번역, 가까운 오타 변형, 메디나 표시·숨김·금지처럼 서로 밀접하게 연결된 문장을 한 묶음에 두기 위한 값이다. T03에서 학습·검증·평가 세트로 나눌 때 같은 묶음을 함께 배정한다. 현재 묶음은 58개다.

프로젝트 루트에서 Python으로 첫 문장을 직접 잘라 보면, 위치 정보로 대상 구절을 어떻게 찾는지 확인할 수 있다.

```python
import json
from pathlib import Path

path = Path("map-assistant-training-examples.jsonl")
with path.open(encoding="utf-8") as examples:
    row = json.loads(next(examples))

target = row["target"]
print(row["intent"])
print(row["text"][target["start"]:target["end"]])
```

출력은 `SHOW_LAYER`와 `메디나 빌딩`이다. 실제 검증에서는 전체 줄이 JSON으로 읽히는지, 문장 ID가 고유한지, 의도별로 두 언어가 들어 있는지, 위치가 있는 84개 대상의 원문이 정답 구절과 일치하는지를 확인했다. 이 예문은 T03에서 분할을 시작할 초기 데이터다. [T03 작업 계획](archive.md#t03-데이터-분리와-평가-도구-작성)


---

## T03. 데이터 분할과 모델 평가 도구

T02 예문 128개를 **학습 78개, 검증 22개, 최종 평가 28개**로 나눴다. 각 파일에는 8개 의도와 한국어·영어 문장이 모두 들어 있다. 한 `groupId`의 문장은 한 파일에만 넣어 번역과 가까운 표현을 함께 관리한다. [T02 데이터 설명](archive.md#t02-한국어영어-명령-학습-예문) · [분할 기록](../data/split-manifest.json)

| 파일 | 한국어 | 영어 | 언제 사용하나 |
| --- | ---: | ---: | --- |
| [학습 `train.jsonl`](../data/train.jsonl) | 39 | 39 | 모델에 문장과 정답을 주어 가중치를 학습한다. |
| [검증 `validation.jsonl`](../data/validation.jsonl) | 11 | 11 | 학습 결과의 오류를 살펴보고 설정을 조정한다. |
| [최종 평가 `test.jsonl`](../data/test.jsonl) | 14 | 14 | 모델과 설정을 확정한 뒤 한 번 채점한다. |

최종 평가에는 `Riyadh Khuzam Buildings`와 `Madinah Orthophoto`를 한국어·영어로 요청하는 문장을 넣었다. 학습용과 검증용 문장에는 이 두 레이어를 가리키는 표기가 없다. 이렇게 두면 모델이 학습에서 접한 이름을 외웠는지, 새로운 이름에서도 대상 구절을 찾을 수 있는지 구별해 볼 수 있다.

### 따라 해보기

프로젝트 루트 `D:\dt-cloud`에서 다음 두 명령을 실행한다. 평가 도구는 Python 표준 라이브러리로 동작한다. [분할·평가 스크립트](../tools/map_assistant_data.py)

```powershell
python tools/map_assistant_data.py split
python tools/map_assistant_data.py baseline
```

첫 명령은 `data` 폴더에 분할 파일과 그 기록을 다시 만든다. 같은 원본과 분할 설정으로 반복 실행하면 같은 파일이 나온다. 두 번째 명령은 단순 키워드로 의도를 고르고 **학습 세트에 등장한 대상 구절**을 원문에서 찾는다. 이 비교 기준의 검증 점수를 남겨 두면, 모델을 학습한 뒤 어떤 부분이 좋아졌는지 확인할 수 있다.

### 채점할 때 보는 항목

| 출력 항목 | 무엇을 세나 |
| --- | --- |
| `intent_accuracy` | 전체 문장 중 의도가 맞은 비율이다. |
| `intent_f1`, `macro_intent_f1` | 의도별 F1과 그 평균이다. F1은 해당 의도로 예측한 문장이 얼마나 정확했는지와, 실제 그 의도인 문장을 얼마나 찾아냈는지를 함께 본다. 예를 들어 실제 표시 요청이 3개, 표시로 예측한 문장이 5개, 둘 다 맞은 문장이 3개면 F1은 `2 × 3 ÷ (3 + 5) = 0.75`다. |
| `target_exact_match` | `none`을 포함해 대상 유형과 원문 구절이 모두 맞은 비율이다. |
| `target_span_exact_match` | 정답에 구절이 있는 문장만 골라 대상 유형과 원문 구절이 맞은 비율이다. |
| `joint_accuracy` | 한 문장에서 의도와 대상이 모두 맞은 비율이다. |
| `must_hold_count`, `false_action_candidate_count` | 복합 요청, 미지원, 대상 생략처럼 실행을 보류해야 하는 문장 수와, 그중 모델이 실행 가능한 형태의 의도와 대상을 반환한 수다. |

예를 들어 “메디나 빌딩을 보여줘”에 `SHOW_LAYER`와 `제다 빌딩`을 반환했다면 의도만 정답이다. 보류 지표도 문장과 모델 출력으로 계산한다. 사용자 권한이나 실제 지도 변경 결과처럼 실행 환경에 따라 달라지는 항목은 T13 통합 검증에서 확인한다.

### 검증 세트에서 확인한 키워드 기준

| 지표 | 결과 |
| --- | ---: |
| 의도 정확도 | 59.1% · 13/22 |
| 의도 평균 F1 | 0.559 |
| 대상 구절 일치율 | 14.3% · 2/14 |
| 의도·대상 동시 정답률 | 36.4% · 8/22 |
| 보류 요청의 실행 후보 오판 | 0/8 |

이 결과는 22개 검증 문장에서 얻은 비교 기준이다. 분할을 다시 실행해 생성 파일 네 개가 바이트 단위로 일치하는지 확인했다. 채점기는 정답과 예측을 손으로 비교한 6문장과 검증 정답을 그대로 넣는 점검으로 확인했다.

### T04에서 학습한 모델 결과 넣기

모델 예측도 한 줄에 한 문장씩 JSONL로 저장한다. `id`는 평가할 파일의 문장 ID, `intent`와 `target`은 모델이 예측한 값이다. `target`에 구절이 있으면 원문의 글자를 그대로 담는다.

```json
{"id":"t02-003","intent":"SHOW_LAYER","target":{"kind":"named","text":"제다 건물"},"confidence":0.91}
```

검증 세트 22개 전체의 예측을 `validation-predictions.jsonl`에 저장했다면 다음과 같이 채점한다. 예측 ID가 누락되거나 중복되면 도구가 오류를 알려 준다. `confidence`를 이용한 실행 기준은 T05에서 검증 세트로 정한다.

```powershell
python tools/map_assistant_data.py evaluate --gold data/validation.jsonl --predictions validation-predictions.jsonl
```

T04와 T05에서는 `train.jsonl`과 `validation.jsonl`을 사용한다. `test.jsonl`의 점수는 모델과 실행 기준을 확정한 뒤 T13에서 기록한다. [T03 구현 계획](archive.md#t03-데이터-분리와-평가-도구-작성)


---

## T04. 지도 명령을 이해하는 첫 모델

공개 다국어 인코더 `intfloat/multilingual-e5-small`에 말의 **의도**를 고르는 출력과 원문에서 **대상 구절**을 찾는 출력을 붙였다. 예를 들어 “메디나 빌딩을 보여줘”를 넣으면 의도 출력은 `SHOW_LAYER`를, 대상 출력은 `메디나 빌딩`에 해당하는 토큰들을 예측하도록 학습한다. 기반 모델은 MIT 조건으로 공개되어 있으며, 재현을 위해 소스 리비전을 고정했다. [기반 모델 카드](https://huggingface.co/intfloat/multilingual-e5-small) · [학습 코드](../tools/train_map_assistant.py)

### 문장 하나가 모델에 들어가는 과정

1. **토큰으로 나눈다.** 토크나이저는 문장을 모델이 읽는 작은 단위로 바꾸고 각 단위가 원문의 어느 글자에 해당하는지도 돌려준다. “메디나 빌딩을 보여줘”에서는 `메`, `디`, `나`, 공백, `빌딩`을 대상 구절로 표시한다. 조사 `을`과 요청 표현은 대상 밖으로 표시한다.
2. **두 가지를 예측한다.** 의도 출력은 문장 하나에 정답 하나를 고른다. 대상 출력은 토큰마다 `B`(대상의 시작), `I`(대상의 이어지는 부분), `O`(대상 밖)를 붙인다. 대상 유형은 이름과 이전 레이어 참조를 구분한다.
3. **정답과 비교해 가중치를 바꾼다.** 의도와 대상에서 각각 틀린 정도를 손실로 계산하고 두 손실을 더해 학습한다. 기반 모델의 마지막 두 층과 새 출력 두 개를 업데이트했다. 이 작업은 프로젝트의 로컬 개발 환경에서 실행한다.

### 첫 학습 결과

8개 예문으로 한 차례 시험 실행한 뒤, 학습 세트 78개를 CPU에서 18번 반복 학습했다. 의도 손실은 `2.10 → 0.05`, 대상 손실은 `1.23 → 0.09`로 감소했다. 별도 프로세스에서 저장한 모델과 토크나이저를 불러와 검증 문장 22개의 예측이 다시 일치하는지 확인했다. 학습 전후 가중치를 비교해 기반 모델의 마지막 두 층도 실제로 바뀌었는지 확인했다. [학습 설정과 지표](../.ai-poc/checkpoints/t04-v1/training-run.json) · [검증 예측](../.ai-poc/checkpoints/t04-v1/validation-predictions.jsonl)

| 검증 지표 | T03 키워드 방식 | T04 학습 모델 |
| --- | ---: | ---: |
| 의도 정확도 | 59.1% · 13/22 | 59.1% · 13/22 |
| 의도 평균 F1 | 0.559 | 0.547 |
| 대상 구절 일치율 | 14.3% · 2/14 | 21.4% · 3/14 |
| 의도·대상 동시 정답률 | 36.4% · 8/22 | 31.8% · 7/22 |
| 보류 요청의 실행 후보 오판 | 0/8 | 0/8 |

저장 모델에 “Show me Madinah Buildings.”를 넣으면 `SHOW_LAYER`와 `Madinah Buildings`가 나온다. “지도에 메디나 빌딩을 띄워 줘”는 대상으로 `메디나 빌딩`을 찾았지만 의도를 `FLY_TO_LAYER`로 틀렸다. “메디나 빌딩을 보여줘”에서는 대상 끝에 조사 `을`이 붙었다. 이런 사례는 T05에서 어떤 표현과 대상 구절 예시를 보강할지 판단하는 데 쓴다.

최종 평가 문장 28개는 T13 평가용으로 둔다. 위 점수는 검증 세트에서 얻은 결과다. [데이터 분할과 비교 기준](archive.md#t03-데이터-분할과-모델-평가-도구)

### 직접 실행해 보기

프로젝트 루트에서 실행한다. 첫 두 명령은 같은 Python 환경을 새로 준비할 때 사용한다. 모델 다운로드는 약 471MB의 기반 가중치와 토크나이저를 내려받는다. [고정 패키지 목록](../tools/requirements-t04.txt) · [기반 모델 파일](https://huggingface.co/intfloat/multilingual-e5-small/tree/main)

```powershell
python -m venv .ai-poc/venv
.\.ai-poc\venv\Scripts\python.exe -m pip install -r tools/requirements-t04.txt
.\.ai-poc\venv\Scripts\python.exe tools/train_map_assistant.py download
.\.ai-poc\venv\Scripts\python.exe tools/train_map_assistant.py inspect
```

`inspect`는 T02의 첫 예문 `t02-001`을 펼쳐서 어떤 토큰이 대상인지 보여 준다. `train`을 실행하면 저장 경로 아래에 가중치, 토크나이저, 학습 설정·데이터 해시·검증 지표, 검증용 예측을 저장한다. `predict`는 새 프로세스에서 저장된 체크포인트를 불러와 새 문장의 해석을 JSON으로 출력한다.

```powershell
.\.ai-poc\venv\Scripts\python.exe tools/train_map_assistant.py train --output .ai-poc/checkpoints/t04-repro
.\.ai-poc\venv\Scripts\python.exe tools/train_map_assistant.py predict --text "Show me Madinah Buildings." --text "지도에 메디나 빌딩을 띄워 줘"
```

첫 명령은 재현용 `t04-repro`를 만든다. 기본 추론 경로인 `t04-v1`에는 이번에 학습한 [가중치](../.ai-poc/checkpoints/t04-v1/model.safetensors)와 토크나이저가 있다. 재현한 가중치로 시도하려면 추론 명령에 `--checkpoint .ai-poc/checkpoints/t04-repro`를 붙인다. 학습 코드는 [T03 평가 도구](archive.md#t03-데이터-분할과-모델-평가-도구)와 같은 형식으로 검증 결과를 계산한다.


---

## T05. 모델 오류 분석과 명령 확인 기준

T04 모델이 틀린 검증 문장을 확인해 **한국어 33개와 영어 33개**를 학습용에 보강했다. 처음의 78개에 66개를 더한 **144개**를 사용해 같은 기반 모델과 설정으로 18회 반복 학습했다. 두 모델은 동일한 검증 문장 22개로 비교했다. [보강 예문](../data/t05-augmentation.jsonl) · [합친 학습 데이터](../data/train-t05.jsonl) · [재학습 설정](../.ai-poc/checkpoints/t05-v2/training-run.json) · [모델 가중치](../.ai-poc/checkpoints/t05-v2/model.safetensors)

### 어떤 오류를 보고 예문을 추가했나

| 관찰한 오류 | 보강한 표현 또는 확인한 결과 |
| --- | --- |
| “제다 건물 좀 볼 수 있을까?”를 숨기기 요청으로 해석했다. | 보기 요청과 안 보이게 해 달라는 요청을 구별하도록 간접 부탁과 숨기기 문장을 추가했다. 재학습 모델은 이 검증 문장에서 표시 의도와 `제다 건물`을 모두 맞혔다. |
| “지도에서 정사영상 레이어 좀 빼 줘”를 배경지도 변경으로 해석했다. | 지도에서 레이어를 내려 달라는 문장과 배경지도 자체를 바꿔 달라는 문장을 보강했다. 이 문장의 의도와 대상이 모두 맞았다. |
| Asset Analysis 화면의 병원 탭을 요청했을 때 서비스 열기로 해석했다. | 열린 서비스의 시설 유형 변경과 서비스 진입의 표현을 보강했다. 영어 예문은 시설 유형 변경을 맞혔지만 `Hospitals`가 누락됐다. 한국어 예문은 서비스 열기로 남았다. |
| 대상의 일부를 추출하거나 말이 짧을 때 의도를 추측했다. | 긴 배경지도 이름, 여러 단어로 된 서비스 이름, 대상 없이 부탁하는 문장과 이전 레이어를 가리키는 문장을 보강했다. 영어 단어가 중간에서 잘린 대상은 해석 단계에서 되묻도록 했다. |

### 같은 검증 세트로 비교

| 지표 | T04 첫 모델 | T05 보강 모델 |
| --- | ---: | ---: |
| 의도 정확도 | 59.1% · 13/22 | 81.8% · 18/22 |
| 의도 평균 F1 | 0.547 | 0.816 |
| 대상 구절 일치율 | 21.4% · 3/14 | 64.3% · 9/14 |
| 의도·대상 동시 정답률 | 31.8% · 7/22 | 63.6% · 14/22 |
| 보류 요청을 실행 후보로 해석한 횟수 · 확인 기준 적용 전 | 0/8 | 1/8 |

새 모델은 “지도에 메디나 빌딩을 띄워 줘”를 `SHOW_LAYER`와 `메디나 빌딩`으로 해석했다. “메디나 빌딩을 보여줘”에서는 의도는 맞았지만 대상 끝에 조사 `을`이 붙었다. 새 체크포인트를 다시 불러온 뒤 저장한 검증 예측 22개와 모두 일치하는지 확인했다. [검증 예측](../.ai-poc/checkpoints/t05-v2/validation-predictions.jsonl) · [문장별 오류와 점수](../.ai-poc/checkpoints/t05-v2/validation-analysis.json)

### 어느 경우에 되묻나

**의도 판단 점수 `0.65`를 PoC 기준으로 정했다.** 임계값 후보마다 잘못된 대상 조회 후보를 먼저 줄이고, 정답 후보가 가장 많이 남는 범위에서 가장 높은 값을 골랐다. `0.65` 아래의 지원 명령은 확인 질문으로 넘긴다. 지원 범위 밖 요청에는 안내를, 동작이 두 개 이상이면 어느 쪽을 먼저 할지 묻는다.

점수와 함께 **원문에서 가져온 대상 구절**도 확인한다. 실행할 이름이 빠졌으면 대상을 묻는다. 예를 들어 모델은 “Could you change the basemap?”에서 `basemap` 일부인 `base`를 대상이라고 반환했고 의도 점수는 `0.985`였다. “Launch Visibility Analysis from the service menu.”에서는 `bility Analysis`를 반환했고 점수는 `0.990`이었다. 두 경우 모두 영어 단어의 일부만 잡았으므로 되묻는다. 한국어 조사 앞에서 정상적으로 끝나는 `메디나 빌딩` 같은 구절은 이 검사로 막지 않는다.

| 의도 점수 기준 | 올바르게 대상 조회로 넘긴 문장 | 잘못 넘긴 문장 |
| ---: | ---: | ---: |
| 0.50 | 9 | 0 |
| **0.65** | **9** | **0** |
| 0.75 | 8 | 0 |
| 0.80 | 7 | 0 |

`0.65`에서는 검증 22개 중 9개를 대상 조회로 넘겼다. 나머지는 낮은 점수 3개, 대상 없음 4개, 잘린 대상 2개, 복합 요청 2개, 미지원 안내 2개였다. 이는 검증 세트에서 모델 출력을 걸러 본 결과다. 실제 UI를 연결하면 T07에서 현재 계정의 목록을 확인해 후보가 여러 개면 고르게 하고, 유효한 대상 하나를 확인한 후에만 기존 플랫폼 동작을 호출한다. 최종 평가 문장 28개는 T13에서 사용한다.

### 따라 해보기

프로젝트 루트에서 보강 예문을 합치고, 비교 도구로 저장된 예측을 채점할 수 있다. `compare`는 문장별 오류와 임계값별 확인 결과를 JSON으로 반환한다. `--output`으로 저장하면 문장별 결과까지 열어 볼 수 있다. [분석 코드](../tools/analyze_map_assistant.py)

```powershell
.\.ai-poc\venv\Scripts\python.exe tools/analyze_map_assistant.py prepare
.\.ai-poc\venv\Scripts\python.exe tools/analyze_map_assistant.py compare --before .ai-poc/checkpoints/t04-v1/validation-predictions.jsonl --after .ai-poc/checkpoints/t05-v2/validation-predictions.jsonl --output .ai-poc/checkpoints/t05-v2/validation-analysis.json
```

보강 데이터를 직접 학습해 보고 싶으면 `train --train data/train-t05.jsonl --output .ai-poc/checkpoints/t05-repro`를 사용한다. [학습 실행 예시](archive.md#직접-실행해-보기)


---

## T04–T05. 로컬 생성형 LLM의 학습과 확인 기준

`Qwen3-0.6B` 공개 모델을 이 PC의 RTX 3060 Ti에서 LoRA로 추가 학습했다. 기존 인코더는 의도와 대상 구절을 각각 골랐다. 생성형 모델은 문장을 받아 의도와 대상이 담긴 JSON을 글자로 생성한다. 두 방식의 지도 실행 명령과 데이터 라벨은 같다. [Qwen 모델 카드와 라이선스](https://huggingface.co/Qwen/Qwen3-0.6B) · [LoRA 공식 문서](https://huggingface.co/docs/peft/en/package_reference/lora)

### T04. 예문에서 JSON을 생성하도록 학습하기

“메디나 빌딩을 보여줘”의 정답은 다음 한 줄이다.

```json
{"intent":"SHOW_LAYER","target":{"kind":"named","text":"메디나 빌딩"}}
```

학습 코드가 T03 예문의 `text`를 사용자 역할에 넣고, `intent`와 `target`을 정답 응답으로 변환한다. 모델은 사용자 문장을 읽고, 위 정답을 구성하는 토큰들의 예측이 맞도록 학습한다. **LoRA**는 기존 가중치를 고정한 상태에서 추가한 가중치를 학습하는 방법이다. 처음에는 4개 예문으로 짧게 실행한 뒤, 학습용 78개를 6회 반복했다. [학습 코드](../tools/train_generative_map_assistant.py) · [T04 학습 기록](../.ai-poc/checkpoints/t04-llm-v1/training-run.json)

### T05. 첫 모델의 오류를 보고 예문 보강하기

첫 모델은 “배경지도 좀 바꿔 줄래?”의 대상에 `배경지도`를 넣었다. 화면 종류를 말했지만 실제로 선택할 항목이 생략된 요청이므로 `target.kind`의 정답은 `none`이다. “보여줘”에서 요청 표현 자체를 대상에 넣거나, 목록을 CSV로 내보내 달라는 말에 미등록 의도 `EXPORT_CSV`를 생성하기도 했다.

기존 인코더 보강용 66개를 재사용하고, 대상 생략·간접 요청·서비스 내부 필터·미지원 요청을 연습하는 새 문장 24개를 추가해 **168개**로 첫 보강 모델을 학습했다. 이어 표시·이동·시설 유형 요청과 대상이 빠진 짧은 표현을 구별하는 예문 16개를 더해 **184개**로 두 번째 보강 모델을 학습했다. 두 번 모두 같은 기반 모델과 설정에서 각각 6회 반복했다. [첫 보강 예문](../data/t05-generative-augmentation.jsonl) · [두 번째 보강 예문](../data/t05-generative-followup.jsonl) · [184개 학습 데이터](../data/train-t05-generative-v3.jsonl) · [최종 학습 기록](../.ai-poc/checkpoints/t05-llm-v3/training-run.json)

### 같은 검증 문장 22개로 비교

| 지표 | 기존 인코더 T05 | 생성형 T04 | 생성형 T05 첫 보강 | 생성형 T05 최종 후보 |
| --- | ---: | ---: | ---: | ---: |
| 의도 정답 | 18/22 · 81.8% | 15/22 · 68.2% | 18/22 · 81.8% | 20/22 · 90.9% |
| 의도 평균 F1 | 0.816 | 0.704 | 0.748 | 0.899 |
| 대상 구절 정답 | 9/14 · 64.3% | 8/14 · 57.1% | 12/14 · 85.7% | 13/14 · 92.9% |
| 의도와 대상 모두 정답 | 14/22 · 63.6% | 8/22 · 36.4% | 17/22 · 77.3% | 19/22 · 86.4% |
| 생성 응답의 JSON·명령 형식 오류 | 해당 없음 | 1 | 0 | 0 |
| 보류 요청을 조회 후보로 해석한 수 · 확인 기준 전 | 1/8 | 4/8 | 0/8 | 0/8 |

같은 사전 확인 규칙을 적용했을 때 올바른 대상 조회 후보는 **5개에서 11개**로 늘었고, 잘못 넘긴 후보는 **8개에서 3개**로 줄었다. 최종 후보는 제다 빌딩 표시 요청과 Asset Analysis의 병원 탭 요청을 각각 카메라 이동으로 해석했다. 다른 이동 요청에서는 대상 `제다 빌딩`을 `빌딩`으로 줄여 반환했다. 생성 시간 중앙값은 같은 로컬 GPU에서 첫 모델 약 **0.83초**, 최종 후보 약 **0.84초**였다. 최종 평가 28개는 T13에서 사용한다. [첫 보강 비교](../.ai-poc/checkpoints/t05-llm-v2/validation-comparison.json) · [최종 후보 비교와 문장별 오류](../.ai-poc/checkpoints/t05-llm-v3/validation-comparison.json) · [기존 인코더 비교 결과](archive.md#t05-모델-오류-분석과-명령-확인-기준)

### 지도에서 대상을 조회하기 전 확인할 내용

1. 응답이 JSON 객체이고, 등록된 `intent`와 올바른 구조의 `target`이 있는지 확인한다. `EXPORT_CSV`처럼 등록되지 않은 값이나 JSON 이외의 문장이 섞이면 형식 오류로 기록한다.
2. 지원 범위 밖 요청에는 안내를 표시한다. 복합 요청에는 어떤 동작을 먼저 할지 묻는다. 대상 이름이 빠졌거나 `me`, `보여줘`, `배경지도`처럼 특정 대상이 없는 표현을 받으면 대상을 묻는다.
3. 대상 구절이 원문에 있는지, 영어 단어 중간에서 잘리지 않았는지 확인한다. 이 검사까지 통과하면 T07의 대상 조회로 넘긴다. 실제 동작은 현재 세션과 사용 가능한 데이터 목록에서 유효한 대상이 하나로 확인된 뒤 실행한다.

### 로컬에서 따라 해보기

프로젝트 루트에서 실행한다. 이 PC의 `.ai-poc/llm-venv`에는 CUDA용 PyTorch와 PEFT가 준비돼 있고, 고정된 Qwen 리비전 `c1899de289a04d12100db370d81485cdf75e47ca`의 공개 가중치와 토크나이저를 `.ai-poc/pretrained/qwen3-0.6b`에 저장했다. 학습과 추론은 이 경로에서 파일을 불러와서 로컬로 실행한다. [사용한 Python 패키지](../tools/requirements-generative.txt) · [PyTorch Windows 설치 안내](https://pytorch.org/get-started/locally/)

```powershell
.\.ai-poc\llm-venv\Scripts\python.exe tools/train_generative_map_assistant.py example
.\.ai-poc\llm-venv\Scripts\python.exe tools/train_generative_map_assistant.py --device cuda predict --checkpoint .ai-poc/checkpoints/t05-llm-v3 --text "메디나 빌딩을 보여줘"
```

첫 명령은 훈련에 사용하는 사용자 입력과 모델의 정답을 펼쳐 보여 준다. 두 번째 명령은 저장된 LoRA를 불러와 모델이 지금 생성한 JSON을 보여 준다. 같은 설정으로 다시 학습하려면 `train --train data/train-t05-generative-v3.jsonl --output .ai-poc/checkpoints/t05-llm-repro`를 사용할 수 있다.

저장한 T04와 T05 최종 후보를 새 프로세스에서 불러와 각 검증 응답 22개가 일치하는지 확인했다. `--text`로 한글 원문을 직접 전달한 시험에서 “메디나 빌딩을 보여줘”와 “Show me Madinah Buildings.”가 모두 `SHOW_LAYER`와 해당 이름을 반환했다. “Could you change the basemap?”에는 `target.kind`가 `none`으로 돌아왔다.

학습 결과는 각 체크포인트의 `adapter_model.safetensors`에 있다. 파일은 각각 약 7.9MB이며, 추론할 때는 고정된 Qwen 기반 모델과 함께 불러온다. [T04 LoRA](../.ai-poc/checkpoints/t04-llm-v1/adapter_model.safetensors) · [T05 첫 보강 LoRA](../.ai-poc/checkpoints/t05-llm-v2/adapter_model.safetensors) · [T05 최종 후보 LoRA](../.ai-poc/checkpoints/t05-llm-v3/adapter_model.safetensors)

### PoC 이후 기능과 학습 예문을 추가하는 방법

현재 챗봇에 연결된 동작은 레이어 켜기·끄기, 레이어로 카메라 이동, 배경 지도 변경, 권한이 있는 서비스 열기, Asset Analysis 시설 유형 변경의 여섯 가지다. 예를 들어 등록된 서비스의 이름을 새로 부르는 요청은 먼저 현재 서비스 목록과 `OPEN_SERVICE` 해석 결과를 확인한다. 모델이 `OPEN_SERVICE`와 올바른 이름을 반환했다면 앱의 목록·권한·별칭을 확인한다. 이미 지원하는 기능인데 의도나 이름을 잘못 반환하면, 그 표현과 혼동하기 쉬운 표현을 학습 예문에 더한다. [지원 의도와 라벨 기준](archive.md#1-의도-정답-고르기)

Asset Analysis에서 도시를 선택하는 동작을 새로 추가한다면, 다음 순서로 진행할 수 있다.

1. **실행 동작 하나를 정한다.** “리야드로 도시를 바꿔줘”를 받으면, Asset Analysis의 현재 사용자 도시 목록에서 리야드를 찾아 도시 드롭다운과 같은 동작을 호출한다. 목록이 로딩 중이거나 이용할 수 있는 도시가 없을 때 안내할 문구도 정한다.
2. **모델과 앱이 사용할 정답을 합의한다.** 예를 들어 `SET_ASSET_CITY`를 새 의도로 등록한다. Python의 의도 목록과 모델에 전달하는 지시문, SDK의 응답 검사, 도시 조회와 실행 명령을 함께 확장한다. 먼저 예상 JSON을 테스트에 넣어 메뉴·권한 확인, 도시 로딩, 화면 갱신을 검증한다.
3. **요청 문장과 정답을 적는다.** 한국어·영어의 다양한 말투, 영문 서비스명이 섞인 문장, 도시명이 빠진 요청, 도시 변경과 레이어 이동을 구분하는 요청, 금지 표현과 복합 요청을 담는다. 같은 문장을 바꿔 쓴 예문은 `groupId`로 묶어 한 세트에 배치한다. 기존 예문 중 같은 동작을 `UNSUPPORTED`로 기록한 사례는 새 기준에 맞춰 검토한다.
4. **현재 학습 데이터에 보강분을 합쳐 LoRA 후보를 학습한다.** 기존 184개에서 유효한 예문을 함께 사용해 레이어와 서비스 명령도 반복해서 학습한다. 후보는 새 경로에 저장한다. 예를 들어 학습용 파일을 `train-next.jsonl`로 준비했다면 위의 실행 환경에서 `train --train data/train-next.jsonl --output .ai-poc/checkpoints/llm-next`를 실행한다.
5. **해석과 화면 동작을 각각 평가한다.** 학습에 쓰지 않은 새 도시·말투로 의도와 원문 대상 구절이 모두 맞는지 본다. 기존 22개 검증 문장으로 이전 후보와 비교하고, 새 기능은 별도 검증 문장으로 평가한다. 모델이 맞게 해석한 요청은 실제 화면에서 도시·표시 데이터가 바뀌는지와 권한이 없거나 도시가 모호할 때 동작을 보류하는지 확인한다. 결과가 기대에 맞으면 테스트한 체크포인트를 추론 서버의 `--checkpoint`에 지정한다.

이 예의 학습 데이터 한 줄은 아래와 같다. `language`와 `groupId`는 데이터를 분할하고 검증할 때 쓴다. `start`와 `end`는 입력 문장에서 도시 이름을 자르는 위치다. 학습 코드가 모델에 보여 주는 답안에는 의도와 대상 구절을 넣는다. [현재 학습 데이터](../data/train-t05-generative-v3.jsonl) · [데이터 포맷](archive.md#t02-한국어영어-명령-학습-예문) · [도시를 선택하는 화면 코드](../../asset-analysis/partner-front-asset/src/components/AssetMonitoring/panels/RightPanel.tsx)

```json
{"id":"city-001","groupId":"asset-city-riyadh","text":"리야드로 도시를 바꿔줘","language":"ko","intent":"SET_ASSET_CITY","target":{"kind":"named","text":"리야드","start":0,"end":3}}
```


---

## T12. 학습 모델을 지도 대화창에 연결

지도 앱이 문장을 보내면 추론 서버가 T05에서 저장한 `t05-llm-v3` LoRA와 고정된 Qwen3-0.6B 가중치로 해석한다. 서버는 모델과 토크나이저를 시작할 때 한 번 불러온다. 대화창은 받은 의도와 대상 구절을 확인하고, 현재 사용자 목록을 조회한 뒤 기존 지도 명령을 호출한다. [추론 서버](../tools/serve_map_assistant.py) · [대화창 HTTP 요청](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/services/mapAssistant.ts)

### 로컬에서 실행

1. 프로젝트 루트에서 아래 명령으로 추론 서버를 실행한다. 이 로컬 지도 앱의 `.env.local`은 API 게이트웨이로 `http://localhost:8000`을 사용한다. 다른 환경에서는 `--auth-url`에 그 환경의 게이트웨이 `user-context` 주소를 지정한다. 기본 모델과 체크포인트 경로는 [생성형 모델 학습 기록](archive.md#로컬에서-따라-해보기)에 있다.

   ```powershell
   .\.ai-poc\llm-venv\Scripts\python.exe tools/serve_map_assistant.py --device auto --auth-url http://localhost:8000/dt-back-auth/api/get/user-context
   ```

2. `ksa-platform-front-map`에서 로컬 SDK 소스 모드(`VITE_USE_LOCAL_SDK=true`)로 `pnpm dev`를 실행한다. 개발 서버가 대화창 요청을 `http://127.0.0.1:8012`로 전달한다. 추론 서버가 다른 주소에 있다면 프런트 개발 서버 환경 변수 `MAP_ASSISTANT_URL`로 지정할 수 있다.
3. 로그인한 지도에서 시간 아이콘 → **AI Assistant**를 열고 “메디나 빌딩을 보여줘”를 입력한다. 브라우저 Network 탭에서 `POST /ksa-msa/map-assistant/interpret`의 요청과 응답을 확인한다. 추론 서버 시작 여부는 `GET http://127.0.0.1:8012/health`로 확인한다.

지도 앱과 추론 서버는 별도로 실행된다. 대화창에 모델 서버에 연결할 수 없다는 안내가 뜨면 `http://127.0.0.1:8012/health`에서 `{"status":"ready"}`가 반환되는지 먼저 확인한다. 인증 서비스 연결 안내가 뜨면 추론 서버의 `--auth-url`이 지도 앱이 로그인하는 게이트웨이와 일치하는지 확인한다.

### 요청에서 지도 실행까지

브라우저는 같은 출처의 API에 `{"text":"공원만 보여줘"}`를 보낸다. 추론 서버는 기존 세션 쿠키를 설정된 `user-context` API에 보내 로그인 상태를 확인한다. 모델에는 해당 문장만 전달한다. 유효한 응답의 예시는 다음과 같다.

```json
{
  "intent": "SET_ASSET_TYPE",
  "target": { "kind": "named", "text": "공원" }
}
```

| 상황 | 처리 |
| --- | --- |
| 로그인 세션을 확인할 수 없음 | 모델 실행 전에 인증 오류 또는 인증 서비스 오류를 반환한다. |
| 모델 응답에 허용되지 않은 의도나 원문에 없는 대상 구절이 있음 | 명령을 만들지 않고 대화창에 재시도 안내를 표시한다. 입력 문장이 남는다. |
| 응답이 늦거나 모델이 다른 요청을 처리 중 | 모델 생성에는 8초, 브라우저 요청에는 12초 한도를 적용한다. PoC는 한 번에 한 건을 추론하며 대화창에서 재시도할 수 있다. |
| 메뉴 권한이 없거나 대상이 모호함 | 현재 세션의 지도 목록을 기준으로 불가 안내 또는 대상 선택을 보여 준다. |
| 응답을 기다리는 동안 로그아웃·워크스페이스 변경·지도 종료 | 이전 요청을 취소하고 뒤늦은 응답을 실행하지 않는다. |

### 대화창에 실행 결과를 표시하는 방식

모델이 반환한 JSON은 브라우저에서 의도와 대상을 확인하는 데 사용한다. 대화창에는 실제 지도 동작에서 반환한 상태를 문장으로 표시한다. 예를 들어 “메디나 빌딩을 보여줘”로 레이어를 켜고 카메라 이동이 시작되면 “메디나 빌딩 레이어를 켰습니다. 카메라를 해당 위치로 이동합니다.”라고 안내한다. 이동 위치를 확인할 수 없는 경우에는 그 상태를 따로 안내한다. 개발 중에는 Network 탭에서 응답 JSON을 확인할 수 있다.

요청에서 한국어·영어·아랍어를 판별해 처리 중 안내, 실행 결과, 대상 선택 질문, 오류를 해당 언어로 표시한다. “Asset Analysis를 열어줘”처럼 다른 언어의 이름이 섞이면 대상 이름을 제외한 문장을 기준으로 판단한다. 후보를 숫자나 이름으로 고르는 후속 답변에는 후보를 제시했던 언어를 사용한다. 이 응답 문구는 앱에서 관리하므로 모델을 추가 학습하거나 다시 호출할 필요가 없다. 아랍어 입력을 해석하는 정확도는 아랍어 명령 예문과 평가 세트로 별도 검증이 필요하다.

### 사내 환경에 연결할 때

추론 서버를 사내에서 실행하고 기존 게이트웨이에 `POST /map-assistant/interpret`를 사내 추론 서버의 `/interpret`로 전달하는 경로를 설정한다. 프런트 주소의 `/ksa-msa` 접두사는 기존 프록시에서 제거된다. 이 경로에서는 추론 서버가 세션을 다시 확인할 수 있도록 `JWT-TOKEN` 쿠키를 유지한다. 추론 서버의 `--auth-url`은 같은 환경의 인증 게이트웨이를 가리킨다.

```yaml
- id: map-assistant
  uri: http://map-assistant:8012
  predicates:
    - Path=/map-assistant/interpret
    - Method=POST
  filters:
    - SetPath=/interpret
```

로컬 PoC는 테스트용 인증·지도 API 응답으로 검증했다. 운영 게이트웨이 경로 등록과 사내 추론 서버 구동은 배포 환경 설정으로 남아 있다.

### 검증

- Chromium에서 학습 모델을 호출해 “메디나 빌딩을 보여줘”로 레이어를 켜고 카메라가 이동하는 것을 확인했다. “메디나 빌딩을 켜지 마”의 해석 결과는 지도에 적용되지 않았다.
- “Asset Analysis를 열어 줘”로 로컬 빌드의 실제 플러그인을 연 뒤, 도시를 선택하고 “공원만 보여줘”로 Park 탭과 Cesium 마커가 바뀌는 것을 확인했다.
- 응답에 입력과 다른 대상 구절을 넣거나, 응답을 늦추거나, 대기 중 워크스페이스를 바꿨을 때 레이어 상태가 바뀌지 않는 것을 확인했다.
- 인증·응답 검증·시간 초과·동시 요청은 [추론 서버 자동 테스트](../tools/test_serve_map_assistant.py)로 재현할 수 있다.

```powershell
.\.ai-poc\llm-venv\Scripts\python.exe -m unittest discover -s dt-ai-assistant/tools -p test_serve_map_assistant.py
```


---

## 지도 플랫폼 공통 AI 챗봇 PoC 설계

### 목표

사용자가 지도 하단의 `TimeControl` 버튼으로 대화창을 열고, 일상적인 문장으로 지도 기능과 분석 서비스를 조작한다. “메디나 빌딩을 보여줘”로 3D 레이어를 표시하는 사례를 시작으로, 배경지도 선택과 Asset Analysis 진입·필터 적용까지 검증한다.

PoC의 핵심은 **우리 플랫폼의 명령을 이해하는 모델을 직접 학습시키는 것**이다. 이미 언어를 학습한 공개 다국어 모델을 출발점으로 삼고, 팀이 만든 예문과 정답으로 추가 학습한다. 이를 **파인튜닝**이라고 한다. 먼저 브라우저 없이 모델이 처음 보는 문장을 해석하는지 확인하고, 학습한 모델을 사내 개발 환경에 올려 지도에 연결한다.

### PoC에서 지원할 명령

| 사용자 입력 | 기대 동작 | 구현 연결점 |
| --- | --- | --- |
| “메디나 빌딩을 보여줘”, “Hide Madinah Buildings” | `Madinah Buildings`의 표시 상태와 Layer Management 체크박스를 함께 변경한다. 표시 요청 시 대표 좌표가 있으면 카메라를 해당 위치로 옮긴다. | 레이어 저장소의 `showLayerById` / `hideLayerById`, 지도 동기화 |
| “메디나 빌딩 위치로 이동해 줘” | 레이어의 대표 좌표로 카메라를 이동한다. | `flyToLayer`와 기존 레이어 메타데이터 |
| “배경지도를 위성영상으로 바꿔 줘” | 현재 환경의 배경지도 목록에서 위성영상에 해당하는 항목을 선택한다. | 배경지도 목록과 기존 Cesium 적용 경로 |
| “Asset Analysis 열어 줘” | 현재 사용자 메뉴에서 Asset Monitoring Analysis로 진입한다. 서비스에 프리뷰가 설정되어 있으면 기존 진입 절차를 따른다. | `RightSvcCtrl`의 서비스 열기 경로 |
| “공원만 보여줘” | Asset Analysis가 활성화되어 있으면 Park 탭을 눌렀을 때와 같은 상태로 바뀐다. | Asset Analysis의 기존 시설 유형 변경 동작 |
| “방금 켠 건물 레이어 다시 꺼 줘” | 현재 대화에서 마지막으로 표시 적용에 성공한 레이어를 숨긴다. | 대화 상태와 레이어 표시 명령 |

첫 버전은 한 메시지에서 한 명령을 실행한다. “Asset Analysis 열고 공원만 보여줘”처럼 두 동작이 들어오면 먼저 어느 동작을 진행할지 확인한다. 카탈로그 편집, 데이터 저장·삭제, 권한 변경, 분석 계산 실행은 별도 기능으로 검토한다.

### AI 모델이 학습할 내용

공개 생성형 모델 `Qwen3-0.6B`가 사용자 문장을 읽고 **의도와 대상이 담긴 JSON 응답**을 생성하도록 학습한다. 의도는 레이어 켜기·끄기, 위치 이동, 배경지도 변경, 서비스 열기, 시설 유형 변경 등을 표현한다. 대상은 `메디나 빌딩`, `위성영상`, `공원`처럼 원문에서 찾은 구절이다. 실제 레이어와 서비스 ID는 앱이 현재 사용자의 목록에서 찾는다. 기존 다국어 인코더의 결과는 같은 검증 세트에서 비교 기준으로 쓴다. [공개 생성형 모델](https://huggingface.co/Qwen/Qwen3-0.6B) · [인코더 비교 기준](archive.md#t05-모델-오류-분석과-명령-확인-기준)

| 학습 문장 예시 | 의도 정답 | 대상 정답 |
| --- | --- | --- |
| 메디나 빌딩을 띄워 줘 | `SHOW_LAYER` | `메디나 빌딩` |
| Hide Madinah Buildings | `HIDE_LAYER` | `Madinah Buildings` |
| 메디나 빌딩 위치로 가 줘 | `FLY_TO_LAYER` | `메디나 빌딩` |
| 배경지도를 위성영상으로 바꿔 줘 | `SELECT_BASEMAP` | `위성영상` |
| Asset Analysis를 열어 줘 | `OPEN_SERVICE` | `Asset Analysis` |
| 공원만 보여줘 | `SET_ASSET_TYPE` | `공원` |
| 방금 켠 레이어 다시 꺼 줘 | `HIDE_LAYER` | `방금 켠 레이어`를 이전 실행 대상 참조로 표시 |
| Asset Analysis를 열고 공원만 보여줘 | `MULTIPLE_ACTIONS` | 확인 질문 필요 |
| 메디나 빌딩을 켜지 마 | `UNSUPPORTED` | 실행 대상 없음 |

학습 데이터에는 문장, 언어, 의도, 대상 구절의 위치와 유형을 표시한다. 이름이 생략된 문장과 앞 대상을 가리키는 문장도 포함한다. 학습용, 학습 중 검증용, 최종 평가용을 나누고, 같은 원문에서 파생된 표현이나 번역은 한 묶음으로 배정한다. 학습에 없던 레이어 이름도 평가에 넣어 모델이 새 이름을 찾아낼 수 있는지 확인한다. 실행 기준이 애매하면 앱이 되묻는다.

### 구성과 실행 흐름

1. **대화창 열기.** 실제 수정 대상은 `KSA-MFA/ksa-platform-front-map/map-sdk/src`다. 사용자가 확인한 `.pnpm-store` 경로는 이 소스를 가리킨다. `CesiumView`의 하단 메뉴에서 **AI Assistant**를 선택하면 Time Control과 같은 위치에 대화창이 열린다. 대화창은 자체 열림 상태를 사용해 Layer Management와 분석 서비스 패널을 사용하는 동안에도 유지된다. [TimeControl](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/TimeControl.tsx#L530) · [하단 팝업](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/BottomControl.tsx#L192) · [기존 패널 슬롯](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/state/uiStore.ts#L11) · [로컬 SDK 소스 연결](../../KSA-MFA/ksa-platform-front-map/vite.config.ts#L78)
2. **학습한 모델로 문장 해석.** 인증된 앱 API가 요청 문장을 로컬 또는 사내 추론 서버로 전달한다. 생성형 모델은 의도와 대상 유형·구절을 JSON으로 반환한다. 앱은 응답 형식과 원문의 대상 구절을 확인하고, 대상이 빠졌거나 한 번에 여러 동작이 들어오면 확인 질문을 표시한다.
3. **실행 대상 조회.** 모델이 찾은 대상 구절을 현재 사용자의 Layer Management 트리, 배경지도 목록, 서비스 메뉴 또는 시설 유형에서 찾는다. `메디나 빌딩`, `Madinah Buildings` 같은 별칭을 같은 표시명으로 연결한다. 이전 대상 참조는 같은 지도 세션의 실행 기록에서 찾는다. 후보가 여럿이면 선택지를 보여 준다. [레이어 초기화](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/initializeLayers.ts#L104) · [레이어 트리 권한 필터](../../KSA-MSA/ksa-platform-back-layer/src/main/java/com/api/ksa/layerservice/service/LayerService.java#L48) · [Madinah Buildings 시드](../../KSA-MSA/ksa-platform-db/seed/10_seed_layer_group.sql#L42)
4. **현재 상태 확인 후 실행.** 앱은 등록된 명령인지, 대상이 현재도 선택 가능한지, 지도 또는 서비스가 준비됐는지 확인한 뒤 기존 기능을 호출한다. 실제 레이어 데이터는 기존 지도 요청과 권한 검사 경로로 가져온다. 대상이 바뀌었거나 요청을 지원할 수 없으면 화면을 변경하기 전에 이유를 안내한다.
5. **실행 결과 안내.** 레이어 상태가 바뀐 뒤 “Madinah Buildings 레이어를 켰습니다”처럼 화면 동작을 기준으로 안내한다. 3D 타일 표시는 별도로 로딩되므로 실제 건물 렌더링은 지도에서 확인한다. 이미 켜져 있거나 꺼져 있으면 그 상태를 알려 준다. 마지막으로 적용에 성공한 레이어는 대화창을 닫았다 열어도 같은 지도 세션에서 기억하며, 로그아웃·워크스페이스 변경·지도 종료 시 대화와 함께 초기화한다.

### 명령 형식

아래는 “메디나 빌딩을 보여줘”에 대한 **생성형 모델 응답** 예시다. 앱은 생성된 JSON을 읽고 등록된 의도와 원문 대상 구절을 검증한다.

```json
{
  "intent": "SHOW_LAYER",
  "target": { "kind": "named", "text": "메디나 빌딩" }
}
```

앱은 대상 이름을 현재 사용자 목록에서 찾고, 아래와 같은 **지도 실행 명령**으로 변환한다. `layer-1`은 앱이 해당 요청의 후보에 붙인 키다. 실행 직전에 키가 현재 세션의 유효한 레이어를 가리키는지 확인한다.

```json
{
  "kind": "command",
  "action": "set_layer_visibility",
  "targetKey": "layer-1",
  "visible": true
}
```

| 명령 | 필요한 값 |
| --- | --- |
| `set_layer_visibility` | 레이어 후보 키, 표시 여부 |
| `fly_to_layer` | 레이어 후보 키 |
| `select_basemap` | 배경지도 후보 키 |
| `open_service` | 서비스 메뉴 후보 키 |
| `set_asset_type` | 시설 유형 `park`, `school`, `hospital`, `mosque`, `all` 중 하나 |

앱은 추론 결과와 현재 상태를 바탕으로 실행하거나, 확인 질문을 하거나, 미지원 요청을 안내한다. “건물 레이어 보여줘”에 도시 후보가 여러 개면 현재 사용자가 볼 수 있는 후보만 제시하고 다음 입력에서 선택을 받는다. “공원만 보여줘”를 받았을 때 Asset Analysis가 열려 있지 않으면 먼저 서비스를 열 수 있다고 안내한다. 모델 응답에 시간 초과나 형식 오류가 발생하면 현재 지도 상태를 유지하고 재시도할 수 있게 한다.

### 기존 코드 재사용 기준

- **레이어 표시와 카메라 이동.** `showLayerById`와 `hideLayerById`로 상태를 명시적으로 설정한다. 같은 요청을 반복해도 표시 상태가 뒤집히지 않는다. 대표 좌표가 있는 레이어는 `flyToLayer`를 사용한다. 좌표 정보가 없고 아직 타일셋이 로드되지 않았다면 레이어를 켜고 위치 이동 가능 여부를 별도로 안내한다. [레이어 저장소](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/state/layerStore.ts#L313) · [지도 동기화](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/LayerSync.ts#L38) · [카메라 이동](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/flyToLayer.ts#L18)
- **배경지도 선택.** 현재 목록에서 실제로 활성화된 항목을 선택한다. 현재 UI는 순서대로 전환하므로, 이름으로 선택하는 명령을 추가할 때 기존 전환 코드에서 배경지도 적용과 선택 상태 갱신 로직을 공유한다. [배경지도 초기화·전환](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/initializeBasemaps.ts#L24)
- **서비스 열기.** 서비스 메뉴 클릭 시 사용하는 진입 동작을 챗봇에서도 호출할 수 있게 한다. 현재 서비스 메뉴의 프리뷰, 접근 기록, 원격 플러그인 로딩 흐름을 따른다. [서비스 메뉴 진입](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/useOpenServiceMenu.tsx)
- **서비스 내부 조작.** Asset Analysis가 준비된 동안 시설 유형 변경 동작을 지도 셸에 등록하고, 서비스가 닫히거나 교체될 때 등록을 해제한다. 챗봇과 Park 탭은 같은 함수를 사용해 세부 분류·등급 초기화 등 기존 탭의 동작을 같이 적용한다. [Asset Analysis 탭 변경](../../asset-analysis/partner-front-asset/src/components/AssetMonitoring/panels/RightPanel.tsx#L569)

### 구현 작업 순서

각 Task는 결과물을 작성하고 완료 기준을 확인한 뒤 체크한다.

| 단계 | 작업 | 단계 완료 기준 |
| --- | --- | --- |
| 1. 데이터와 모델 개발 | T01–T05 | 학습한 모델이 브라우저 없이 새 문장에서 의도와 대상을 추출하고 검증 지표를 낸다. |
| 2. 지도와 서비스 실행 연결 | T06–T11 | 다섯 가지 지도 실행 명령이 기존 UI와 같은 동작을 수행한다. |
| 3. 사내 모델 연결과 통합 평가 | T12–T13 | 직접 학습한 모델이 실제 대화창에서 지도 기능을 실행하고 최종 평가 결과를 남긴다. |

AI를 처음 공부한다면 T01에서 문장 몇 개에 손으로 정답을 붙이는 것부터 시작한다. T02–T03에서 그 정답을 파일로 만들고 채점하는 방법을 익힌 뒤, T04에서 작은 묶음으로 첫 학습을 실행한다. 각 작업의 **배울 기술과 도구**는 그 단계에서 필요한 만큼 익히면 된다.

#### 1단계. 우리 데이터로 모델 학습

##### T01. 의도·대상 정답과 명령 형식 정의

- **선행 작업** 없음.
- **작업** 지원 의도와 `MULTIPLE_ACTIONS`, `UNSUPPORTED`의 기준을 정한다. 대상 유형을 이름, 이전에 켠 레이어 참조, 대상 없음으로 정의한다. `SHOW_LAYER`와 `HIDE_LAYER`를 같은 지도 명령의 `visible` 값으로 변환하는 등 모델 출력과 지도 실행 명령의 대응을 정한다.
- [x] **완료 기준** 대표 문장 각각에 의도와 대상 정답을 붙일 수 있고, 애매한 표현을 어떻게 표기할지 팀이 같은 기준을 적용할 수 있다.
- **결과물** [의도·대상 라벨 규칙, 지도 명령 변환표, 정답 예시](archive.md#t01-지도-챗봇의-의도대상-라벨과-명령-형식)

- **어떤 작업인지** 사용자 문장 하나를 읽고 `의도`에 하고 싶은 동작을, `대상`에 조작할 이름을 적는다. “메디나 빌딩을 보여줘”는 `SHOW_LAYER`와 `메디나 빌딩`, “방금 켠 거 꺼 줘”는 `HIDE_LAYER`와 이전 대상 참조다. “Asset Analysis 열고 공원만 보여줘”는 실행할 동작이 두 개라 `MULTIPLE_ACTIONS`, “메디나 빌딩을 켜지 마”는 켜지 말라는 요청이라 `UNSUPPORTED`로 적는다. 마지막으로 `SHOW_LAYER`와 `HIDE_LAYER`를 앱에서 각각 `visible: true`, `visible: false`로 변환한다고 정한다.
- **왜 필요한지** 모델은 우리가 붙인 정답을 보고 어떤 동작을 선택해야 하는지 배운다. “켜지 마”의 정답을 잘못 붙이면 이후 학습과 테스트에서도 잘못된 실행을 정답으로 가르치게 된다.
- **배울 기술과 도구** 의도 분류, 대상 구절 추출, 라벨링을 배운다. 라벨링은 문장에 정답 이름을 붙이는 일이다. 처음에는 Markdown 표나 스프레드시트에 `문장`, `의도`, `대상`, `예상 화면 동작` 열을 만들어 연습한다.

##### T02. 한국어·영어 학습 데이터 작성

- **선행 작업** T01.
- **작업** 팀이 실제로 쓸 표현을 모아 문장별 정답을 붙인다. 명령형, 간접적인 부탁, 여러 이름과 별칭, 띄어쓰기·오타를 포함한다. ‘켜 줘’와 ‘켜지 마’처럼 일부 표현이 같아도 동작이 다른 문장, 복수 명령, 대상 생략과 후속 요청도 넣는다. 아랍어 지원이 필요한 경우 학습과 평가 문장에 함께 반영한다.
- [x] **완료 기준** 각 지원 의도와 보류·미지원 사례에 한국어·영어 예문이 있고, 구절 위치를 원문과 대조해 확인할 수 있다.
- **결과물** [학습 예문 128개](../map-assistant-training-examples.jsonl) · [데이터 구성과 읽는 법](archive.md#t02-한국어영어-명령-학습-예문)

- **어떤 작업인지** “메디나 빌딩을 보여줘”, “메디나 건물 좀 볼 수 있어?”, “Show buildings in Madinah”처럼 같은 요청을 여러 방식으로 적는다. ‘보여 줘’와 ‘꺼 줘’, ‘켜 줘’와 ‘켜지 마’처럼 조금만 바뀌어도 결과가 달라지는 문장은 나란히 적어 정답을 확인한다. `메디나 빌딩을 보여줘`에서 위치 번호를 0부터 세면 `메디나 빌딩`은 0에서 시작하고 6 직전에 끝나므로, `[0, 6)`을 저장하고 원문에서 잘라 맞는지 확인한다.
- **왜 필요한지** 같은 틀에 도시 이름만 바꾼 예문으로 학습하면 낯선 말투에 약할 수 있다. 표현이 비슷한데 정답은 다른 예문도 있어야 모델이 ‘켜’ 같은 단어만 보고 판단하는 문제를 발견할 수 있다.
- **배울 기술과 도구** 스프레드시트로 예문을 검토한 뒤, JSONL처럼 한 줄에 학습 예문 하나를 저장하는 형식으로 옮긴다. Python의 문자열 자르기와 파일 읽기를 사용해 구절 위치와 정답이 맞는지 검사한다.

##### T03. 데이터 분리와 평가 도구 작성

- **선행 작업** T02.
- **작업** 비슷한 표현과 번역을 같은 묶음으로 관리해 학습·검증·최종 평가 세트로 나눈다. 처음 보는 표현과 학습에 없는 레이어 이름을 평가에 포함한다. 의도별 F1과 평균 F1, 대상 구절 일치율, 의도와 대상 동시 정답률, 보류해야 할 문장의 오실행 건수를 계산하는 평가 도구를 만든다. 단순 키워드 해석은 개선 폭을 비교하는 기준으로 쓴다.
- [x] **완료 기준** 동일한 데이터 버전에서 분할과 지표가 재현된다. 최종 평가 문장은 모델 설정과 판단 기준을 고르는 데 사용하지 않는다.
- **결과물** [데이터 분할과 평가 실습](archive.md#t03-데이터-분할과-모델-평가-도구) · [분할 기록](../data/split-manifest.json) · [분할·평가 도구](../tools/map_assistant_data.py)

- **어떤 작업인지** `학습용`은 모델이 정답을 보고 배우는 문장, `검증용`은 학습 중 결과와 설정을 점검하는 문장, `최종 평가용`은 마지막에 처음 채점하는 문장으로 나눈다. 원문을 영어로 번역했거나 단어 몇 개만 바꾼 예문은 같은 묶음에 넣는다. 처음에는 예측 결과 몇 줄을 손으로 채점해 본 다음 코드로 같은 점수가 나오는지 확인한다.
- **왜 필요한지** 외운 문장에 가까운 예시로 시험을 보면 모델이 새 문장도 이해하는지 알기 어렵다. 의도와 대상을 따로 채점하면 `SHOW_LAYER`는 맞았는데 메디나 대신 다른 도시를 골랐는지도 확인할 수 있다.
- **배울 기술과 도구** Python으로 분할 결과를 저장하고, F1 공식으로 의도별 성능을 계산한다. F1은 해당 의도로 판단한 결과가 얼마나 맞았는지와, 실제 그 의도인 문장을 얼마나 찾아냈는지를 함께 보는 점수다. 대상 구절 일치와 의도·대상 동시 정답은 예측을 정답과 대조해 센다. [F1 공식 문서](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html)

##### T04. 생성형 LLM 첫 학습

- **선행 작업** T01, T03.
- **작업** 공개 모델 `Qwen3-0.6B`를 로컬 GPU에서 실행한다. T03의 학습 예문 78개를 `사용자 문장 → 의도·대상 정답 JSON`으로 변환한다. 정답 응답을 생성하도록 LoRA를 학습하고, 기반 모델 버전과 학습 설정·데이터 해시·가중치를 기록한다.
- [x] **완료 기준** 저장한 LoRA와 기반 모델을 새 프로세스에서 불러와, 지도 없이 문장을 입력해 의도와 대상이 담긴 JSON을 생성할 수 있다.
- **결과물** [생성형 첫 학습과 로컬 실행 방법](archive.md#t04-예문에서-json을-생성하도록-학습하기) · [T04 학습 기록](../.ai-poc/checkpoints/t04-llm-v1/training-run.json)
- **비교 기준** [기존 인코더의 첫 학습 결과](archive.md#t04-지도-명령을-이해하는-첫-모델)

- **어떤 작업인지** “메디나 빌딩을 보여줘”라는 입력과 정답 JSON 하나가 학습 코드에서 어떤 대화로 변환되는지 확인한다. 예문 4개로 GPU에서 짧게 학습한 다음 78개로 첫 모델을 학습하고, 저장한 가중치로 새 문장을 해석해 본다.
- **왜 필요한지** 생성형 모델은 정답의 값과 응답 형식을 함께 배운다. 짧은 실행으로 GPU 메모리, 정답 변환, 가중치 저장이 동작하는지 확인할 수 있다.
- **배울 기술과 도구** Hugging Face Transformers로 대화 입력을 만들고, PyTorch와 PEFT로 LoRA를 학습한다. LoRA는 기반 가중치를 고정하고 추가한 작은 가중치를 학습하는 방법이다. [대화 입력 형식](https://huggingface.co/docs/transformers/main/en/chat_templating) · [LoRA](https://huggingface.co/docs/peft/en/package_reference/lora)

##### T05. 모델 오류 분석과 확인 기준 설정

- **선행 작업** T04.
- **작업** 생성 응답에서 JSON 형식 오류, 미등록 의도, 잘못 추출한 구절, 대상 생략, 서비스와 필터 혼동을 확인한다. 기존 보강 데이터에 관찰한 오류와 관련된 표현을 더해 다시 학습한다. 형식·의도·원문 구절을 검사해 대상 조회로 진행할 요청을 구분한다.
- [x] **완료 기준** 같은 검증 세트에서 두 생성형 모델의 의도·대상 정확도, JSON 오류, 대상 조회 후보를 비교하고 보류 동작을 재현할 수 있다.
- **결과물** [생성형 T04·T05 검증 비교](archive.md#같은-검증-문장-22개로-비교) · [최종 후보 LoRA](../.ai-poc/checkpoints/t05-llm-v3/adapter_model.safetensors) · [문장별 결과](../.ai-poc/checkpoints/t05-llm-v3/validation-comparison.json)
- **비교 기준** [기존 인코더의 오류 분석과 확인 기준](archive.md#t05-모델-오류-분석과-명령-확인-기준)

- **어떤 작업인지** 검증 문장, 정답, 모델이 실제로 만든 JSON을 한 줄씩 비교한다. “배경지도 좀 바꿔 줄래?”처럼 바꿀 이름이 없는 요청이나 “보여줘”처럼 동작과 대상이 불분명한 요청에 어떻게 답하는지 본다. 높아진 정확도와 함께 잘못 대상 조회로 넘어간 경우도 기록한다.
- **왜 필요한지** 형식이 맞는 JSON에도 잘못된 의도나 대상 이름이 들어갈 수 있다. 모델 응답 검증과 실제 지도에서의 대상 조회를 순서대로 적용해야, 앱이 아직 실행할 항목을 정할 수 없는 경우를 구분할 수 있다.
- **배울 기술과 도구** Python으로 생성형 JSON 구조, 등록된 의도, 대상 구절을 검사한다. 같은 검증 세트의 정답률과 응답 시간을 비교하고, 모델 오류와 대상 조회 단계의 보류를 따로 기록한다.

#### 2단계. 지도와 서비스 명령 연결

##### T06. 개발 환경 확인 및 TimeControl 대화창 연결

- **선행 작업** T01. 데이터 작성·학습과 병행할 수 있다.
- **작업** 로컬 지도 앱과 플러그인 버전, 테스트 계정을 확인한다. `TimeControl` 버튼과 `CesiumView` 대화창을 연결한다. 메시지 전송, 대기 및 오류 상태를 구현하고, 지도 세션이 종료되면 대화를 비운다. 개발 중에는 예시 추론 결과를 넣어 화면 동작을 확인할 수 있게 한다.
- [x] **완료 기준** 키보드로 대화창을 열고 입력할 수 있으며, Layer Management나 분석 패널을 사용할 때도 대화창이 유지된다.
- **결과물** 지도 앱의 `develop`에서 `feature/ai-poc` 브랜치를 만들었다. 지도 하단 시간 아이콘 → **AI Assistant**를 선택하면 Time Control 팝업이 있던 자리에 대화창이 열린다. “메디나 빌딩을 보여줘”를 전송하면 고정 예시 JSON이 표시된다. 같은 지도 세션에서는 대화창을 다시 열어도 대화가 남는다. 실제 추론 연결은 T12에서 진행한다. [대화창 구현](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/AssistantChat.tsx)
- **검증** 로컬 SDK 소스(`1.2.50`)로 `pnpm build`를 통과했다. Chromium에서 Time Control과 대화창의 위치, 좁은 아랍어 화면의 배치, 키보드 조작, 한글 입력, 대기·오류·재시도를 확인했다. 테스트 계정 응답과 분석 화면을 사용해 두 패널과 동시 사용, 로그아웃·워크스페이스 변경·지도 종료 시 대화 초기화도 확인했다. 실제 계정과 배포된 Asset Analysis 플러그인 조합은 별도 확인이 필요하다.

- **어떤 작업인지** 로컬 지도에서 기존 메뉴가 열리는지 확인한 뒤 `TimeControl`에 버튼을 붙인다. 버튼을 눌렀을 때 `CesiumView`에 대화창이 나타나게 하고, 문장을 전송하면 설계서의 예시 JSON을 임시로 표시해 입력부터 응답까지 확인한다. 지도 패널을 열거나 대화창을 닫았다 다시 열어 대화 상태도 확인한다.
- **왜 필요한지** 화면 연결을 따로 확인해 두면 나중에 응답이 안 보일 때 입력창 문제인지, 서버 문제인지, 모델 해석 문제인지 좁혀 갈 수 있다.
- **배울 기술과 도구** React의 컴포넌트, 상태, 버튼 클릭·입력 이벤트를 사용한다. 브라우저 개발자 도구로 화면과 오류를 확인하고 Tab, Enter로 버튼과 입력을 조작해 본다.

##### T07. 대상 조회와 실행 검증 연결

- **선행 작업** T01, T06.
- **작업** 현재 사용자의 레이어 트리, 활성 배경지도, 서비스 메뉴와 시설 유형에서 대상 구절을 찾는다. 같은 ID가 여러 그룹에 있는 경우 중복을 제거하고, 후보가 여러 개면 다음 메시지에서 선택을 받는다. 성공한 표시 명령의 레이어를 같은 세션에서 기억한다. 선택된 대상은 실행 직전에 현재 세션과 목록으로 다시 확인한다.
- [x] **완료 기준** 같은 모델 출력이라도 현재 목록에 대상이 있는 계정만 실행할 수 있다. 모호한 대상은 되묻고 세션 전환 뒤에는 이전 대상이나 대기 중 응답을 적용하지 않는다.
- **결과물** 챗봇에서 받은 대상 구절을 현재 지도 세션의 권한이 반영된 레이어 트리, 배경지도 목록, 서비스 메뉴에서 조회한다. Asset Analysis 메뉴를 사용할 수 있을 때는 시설 유형도 조회한다. 후보는 ID로 식별하며, 지도 실행을 호출하기 직전에 현재 목록에서 다시 확인할 수 있도록 연결했다. 현재 화면에서는 확인된 대상과 명령 준비 상태를 표시한다. 실제 레이어 표시와 카메라 이동은 T08에서 연결한다. [대상 조회와 명령 준비](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantTargets.ts) · [현재 세션 목록](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantCatalog.ts)
- **확인 방법** AI Assistant에서 “메디나 빌딩을 보여줘”를 보내면 허용된 목록에 있는 `Madinah Buildings`가 확인된다. 여러 도시의 건물 레이어를 볼 수 있는 목록에서 “건물 레이어 보여줘”를 보내면 번호가 붙은 후보가 뜨고, 다음 메시지로 번호나 고유한 이름을 입력할 수 있다. “배경지도를 위성영상으로 바꿔 줘”, “Asset Analysis를 열어 줘”, “공원만 보여줘”도 예시 응답으로 확인할 수 있다. 실제 문장 해석은 T12의 추론 API 연결 이후에 확인한다. [T07 예시 입력](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantExample.ts)
- **검증** Chromium의 테스트 계정과 지도 목록으로 중복 ID, 후보 없음·한 개·여러 개, 선택 직전에 삭제된 레이어, 워크스페이스 전환 중 응답 취소를 확인했다. 자동 테스트에서는 실행 콜백이 레이어 표시 성공을 반환한 경우에만 “방금 켠 거”를 해석하는지 확인했다. [자동 테스트](../../KSA-MFA/ksa-platform-front-map/tests/map-assistant-targets.test.mjs)

- **어떤 작업인지** 예시 추론 결과의 `메디나 빌딩`을 현재 계정의 목록에서 찾고, 등록된 `Madinah Buildings`의 ID를 확인한다. 후보가 한 개면 실행 명령을 만들고, 여러 개면 이름을 보여 주며, 한 개도 없으면 현재 사용할 수 없다고 안내한다. “방금 켠 거”라고 하면 마지막으로 성공한 레이어를 찾고 아직 현재 목록에 있는지 다시 확인한다.
- **왜 필요한지** 모델이 찾은 이름은 사용자의 표현이다. 실제 ID와 사용 가능 여부는 현재 플랫폼이 갖고 있으므로 이 단계에서 확인해야 정확한 대상에 명령이 적용된다.
- **배울 기술과 도구** TypeScript로 목록 검색과 중복 제거를 하고, `메디나 빌딩`과 `Madinah Buildings`를 연결하는 별칭 목록을 사용한다. 후보가 0개, 1개, 여러 개인 예시 목록으로 결과를 비교해 본다. [레이어 목록 상태](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/state/layerStore.ts#L241)

##### T08. 레이어 표시·숨김과 카메라 이동 실행

- **선행 작업** T06, T07.
- **작업** `showLayerById`, `hideLayerById`, `flyToLayer`를 연결한다. 표시 요청은 대표 좌표가 있는 경우 카메라도 이동시키고, 위치 이동만 요청하면 체크박스 상태는 유지한다. 응답은 체크박스에 적용된 상태를 안내하고 실제 렌더링은 지도에서 확인한다.
- [x] **완료 기준** 다른 도시에서 메디나 건물이 표시되고, 같은 요청을 반복해도 상태가 뒤집히지 않는다. 위치 이동 명령만으로 레이어가 켜지지 않는다.
- **결과물** T07에서 검증한 레이어 ID를 사용해 기존 `showLayerById`, `hideLayerById`, `flyToLayer`를 호출한다. 표시 요청은 체크박스를 켜고 대표 좌표가 있으면 카메라 이동도 시작한다. 이동 요청은 체크박스 상태를 유지하며, 사용할 좌표가 없으면 안내한다. 대화창은 체크박스에 적용된 상태와 카메라 이동 여부를 알려 준다. [레이어 명령 실행](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantCommands.ts)
- **확인 방법** Layer Management를 열고 AI Assistant에 “메디나 빌딩을 보여줘”를 보내 체크박스와 카메라 위치를 확인한다. 같은 문장을 다시 보내면 이미 켜져 있다고 안내한다. “방금 켠 거 꺼 줘”로 끈 뒤 “메디나 빌딩 위치로 이동해 줘”를 보내면 카메라가 이동하고 체크박스는 꺼진 상태를 유지한다.
- **검증** Chromium에서 제다를 출발점으로 설정하고, 메디나 대표 좌표에 배치한 로컬 테스트용 3D 건물 타일이 Cesium에서 로딩되어 보이는 것을 확인했다. 반복 표시·숨김, 직전 레이어 참조, 체크박스가 꺼진 상태에서 위치만 이동하는 경우, 대표 좌표가 없는 경우도 확인했다. 운영 메디나 타일은 이번 검증에 포함되지 않았다. [레이어 명령 자동 테스트](../../KSA-MFA/ksa-platform-front-map/tests/map-assistant-layer-commands.test.mjs)

- **어떤 작업인지** T07에서 찾은 ID로 켜기·끄기·위치 이동을 각각 호출한다. 다른 도시에서 `보여줘`를 실행해 체크박스, 카메라 위치, 건물 렌더링을 차례로 확인한다. 같은 켜기 명령을 두 번 보내고, 꺼진 상태에서 위치 이동만 요청하는 경우도 확인한다.
- **왜 필요한지** 레이어 상태가 켜졌다는 것, 카메라가 이동했다는 것, 3D 타일이 화면에 나타났다는 것은 서로 다른 결과다. 하나씩 보면 체크박스는 켜졌는데 건물이 보이지 않을 때 어느 부분을 확인할지 알 수 있다.
- **배울 기술과 도구** 기존 레이어 상태 관리와 Cesium 카메라 동작을 익힌다. Layer Management 체크박스로 상태를 확인하고, 브라우저의 Network 탭에서 타일 로딩 요청을 관찰한다. [레이어 표시 함수](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/state/layerStore.ts#L357) · [카메라 이동 함수](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/flyToLayer.ts#L18)

##### T09. 배경지도 이름으로 변경

- **선행 작업** T06, T07. T08 및 T10과 병행할 수 있다.
- **작업** `위성영상`, `Aerial` 같은 대상 구절을 배경지도 목록에 연결하고, 지도 적용과 선택 상태 갱신 로직을 기존 순환 버튼과 챗봇이 함께 쓰도록 한다.
- [x] **완료 기준** 챗봇이 선택한 배경지도가 지도와 UI에 반영된다. 기존 순환 버튼이 동작하고, 목록에 없는 대상은 실행할 수 없다고 안내한다.
- **결과물** AI Assistant와 우측 배경지도 순환 버튼이 같은 `selectBasemap` 함수를 사용한다. 현재 카탈로그의 ID로 Cesium에 영상을 적용하고, 성공한 뒤 선택 상태를 갱신한다. TIN에서 배경지도 이름을 요청하면 TIN을 종료한다. 이미 적용된 배경지도를 다시 요청하면 기존 영상 레이어를 재사용한다. [배경지도 선택 함수](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/initializeBasemaps.ts)
- **확인 방법** AI Assistant에 “배경지도를 위성영상으로 바꿔 줘” 또는 “Switch to Aerial”을 보내고, 우측 버튼 표시와 지도 영상이 바뀌는지 확인한다. `Base`와 `Aerial`이 있는 목록에서는 우측 버튼으로 `Aerial → TIN → Base` 순서로 이동한다. “Switch to terrain imagery”의 대상이 목록에 없다면 사용할 수 없다고 안내하고 기존 지도를 유지한다.
- **검증** Chromium에서 로컬 `Base`와 `Aerial` 테스트 타일의 렌더링, 우측 버튼 표시, 반복 요청, TIN 전환, 미등록 대상과 워크스페이스 변경을 확인했다. 배경지도 적용 실패 시 이전 선택과 TIN이 유지되는 것은 자동 테스트로 확인했다. 운영 영상 타일은 이번 검증에 포함되지 않았다. [배경지도 자동 테스트](../../KSA-MFA/ksa-platform-front-map/tests/basemap-selection.test.mjs)

- **어떤 작업인지** 현재 배경지도 목록과 선택된 항목을 먼저 읽는다. `위성영상`과 연결된 항목을 찾고 기존 지도 적용 함수로 선택한다. 배경이 바뀌었는지와 화면이 그 항목을 선택 상태로 표시하는지 확인하고, 기존 버튼으로 다음 배경지도로 이동해 본다.
- **왜 필요한지** 사용 가능한 배경지도는 환경에 따라 달라질 수 있다. 현재 목록에서 항목을 찾고 기존 적용 함수를 공유하면 챗봇과 버튼이 같은 선택 상태를 사용한다.
- **배울 기술과 도구** TypeScript의 목록과 ID 매핑, Cesium 배경지도 적용, UI 선택 상태 동기화를 익힌다. [배경지도 초기화·전환](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/initializeBasemaps.ts#L24)

##### T10. 서비스 메뉴 열기

- **선행 작업** T06, T07. T08 및 T09와 병행할 수 있다.
- **작업** `RightSvcCtrl`의 진입 경로를 재사용해 `Asset Analysis` 요청을 현재 사용자 메뉴에 연결한다. 기존 프리뷰, 접근 기록과 원격 플러그인 로딩을 그대로 적용한다.
- [x] **완료 기준** 챗봇과 메뉴 버튼이 같은 서비스와 프리뷰를 열고, 사용자의 메뉴에 없는 서비스는 열리지 않는다.
- **결과물** 상단 Service, 하단 Analysis, AI Assistant가 공통 서비스 진입 함수를 사용한다. 사용자가 볼 수 있는 메뉴에서 같은 항목을 찾아 메뉴 ID로 접근을 기록하고, 계정의 프리뷰 설정에 따라 안내 화면 또는 원격 플러그인 패널을 연다. 프리뷰에서 **Go to Service**를 선택하는 시점에도 현재 세션과 메뉴 권한을 다시 확인한다. [공통 진입 함수](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/useOpenServiceMenu.tsx)
- **확인 방법** 메뉴와 AI Assistant의 “Asset Analysis를 열어 줘”로 각각 들어가 같은 프리뷰 제목과 도시 선택 화면이 열리는지 비교한다. 프리뷰에서 다시 보지 않기를 저장한 계정은 바로 도시 선택 화면으로 진입한다.
- **검증** 실제 Asset Analysis 소스를 로컬에서 빌드하고 Chromium에서 두 진입 경로가 같은 원격 모듈과 도시 선택 화면을 여는지 확인했다. 권한, 접근 기록, 프리뷰 설정, 도시 목록은 로컬 테스트 응답을 사용했다. 메뉴에서 접근 권한이 사라지거나 워크스페이스가 바뀌면 서비스가 열리지 않는 것도 확인했다. [서비스 메뉴 자동 테스트](../../KSA-MFA/ksa-platform-front-map/tests/service-menu.test.mjs)

- **어떤 작업인지** 기존 메뉴에서 Asset Analysis를 클릭하고 `RightSvcCtrl`이 어떤 메뉴 항목과 함수를 사용하는지 따라간다. 챗봇에서 같은 메뉴 항목을 찾으면 동일한 진입 함수를 호출한다. 프리뷰가 있는 계정과 서비스 메뉴가 없는 경우도 확인한다.
- **왜 필요한지** 서비스 열기에는 사용자 메뉴, 프리뷰, 접근 기록, 실제 서비스 화면 로딩이 함께 관여한다. 기존 메뉴의 진입 흐름을 쓰면 챗봇으로 열었을 때도 같은 절차가 적용된다.
- **배울 기술과 도구** React 이벤트에서 기존 함수로 이어지는 호출 흐름을 읽는 법과 MFE의 역할을 익힌다. 이 프로젝트에서 MFE는 지도 셸이 Asset Analysis처럼 별도로 배포된 화면을 불러오는 방식이다. [서비스 메뉴 버튼](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/RightSvcCtrl/RightSvcCtrl.tsx)

##### T11. Asset Analysis 내부 필터 연결

- **선행 작업** T10.
- **작업** 활성 Asset Analysis가 시설 유형 변경 함수를 지도 셸에 등록하도록 한다. Park 탭과 챗봇이 같은 함수를 사용하고, 서비스가 닫히거나 교체되면 등록을 해제한다.
- [x] **완료 기준** ‘공원만 보여줘’에 해당하는 명령이 Park 탭과 동일한 필터·세부 조건 초기화를 적용한다. 서비스가 열려 있지 않거나 로딩 중이면 그 상태를 안내한다.
- **결과물** 지도 앱과 Asset Analysis 저장소의 `feature/ai-poc`에서 작업했다. Asset Analysis의 우측 필터 패널이 시설 유형 변경 함수를 현재 서비스 패널에 등록한다. AI Assistant와 탭이 이 함수를 함께 호출하므로 분류·등급·계획공원 필터와 마커 표시가 같은 방식으로 초기화된다. 서비스가 닫히거나 교체되면 해당 함수에 대한 연결이 해제된다. [지도 셸의 실행과 수명 관리](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/assetAnalysisControls.ts) · [필터 변경 함수](../../asset-analysis/partner-front-asset/src/components/AssetMonitoring/panels/RightPanel.tsx#L570)
- **확인 방법** Asset Analysis에서 도시를 선택하고 에셋 로딩이 끝난 뒤 AI Assistant에 “공원만 보여줘”를 보낸다. Park 탭과 공원 마커가 함께 바뀐다. “학교만 보여줘”로 학교를 선택하거나 “모든 시설 유형을 보여줘”로 전체를 표시할 수 있다. 서비스가 닫혔거나 프리뷰·도시 선택·로딩 단계에 있으면 대화창이 현재 상태를 안내한다.
- **검증** 지도 앱과 Asset Analysis의 로컬 빌드를 연결했다. Chromium에서 Park 탭과 채팅을 비교하고, 빌드된 지도 앱에서도 전체화면 Asset Analysis에 채팅 필터가 적용되는 것을 확인했다. 테스트용 API 데이터로 분류·등급·계획공원 초기화, Cesium 마커 변경, 서비스 종료 뒤 명령 차단을 확인했다. [필터 연결 자동 테스트](../../KSA-MFA/ksa-platform-front-map/tests/asset-analysis-controls.test.mjs)

- **어떤 작업인지** Asset Analysis가 준비되면 내부 시설 유형 변경 함수를 지도 셸에 알려 준다. 챗봇에서 `공원`을 `park`로 확인하고 이 함수를 호출한다. Park 탭을 직접 눌렀을 때와 지도·패널 결과를 비교한 뒤, 서비스를 닫고 같은 문장을 입력해 안내가 나오는지 확인한다.
- **왜 필요한지** 기존 Park 탭은 공원 유형을 선택하면서 이전 세부 분류와 등급도 정리한다. 같은 함수를 쓰면 챗봇에서도 빠짐없이 적용되고, 서비스가 닫혔을 때 등록을 해제하면 이전 화면을 잘못 조작하는 일이 줄어든다.
- **배울 기술과 도구** React 생명주기와 TypeScript 함수 타입을 익힌다. 생명주기는 컴포넌트가 화면에 올라오고 내려오는 시점을 뜻한다. 여기서는 그 시점에 맞춰 함수 등록과 해제를 처리한다. [기존 Park 탭 동작](../../asset-analysis/partner-front-asset/src/components/AssetMonitoring/panels/RightPanel.tsx#L569)

#### 3단계. 직접 학습한 모델을 연결하고 평가

##### T12. 사내 추론 API와 대화창 연결

- **선행 작업** T05, T07. T08–T11과 병행할 수 있다.
- **작업** 학습한 모델을 사내 환경에서 호출할 수 있게 하고 인증된 앱 API를 연결한다. 대화창의 문장을 보내 추론 결과를 받고, 입력 문장과 대상 구절의 일치 여부 및 결과 형식을 검증한다. 처리 시간 초과와 형식 오류는 대화창에서 재시도할 수 있게 한다.
- [x] **완료 기준** 브라우저에서 보낸 문장이 학습 모델을 거쳐 의도·대상 결과를 반환한다. 세션이 바뀌거나 해석 결과가 유효하지 않으면 화면 동작을 호출하지 않는다.
- **결과물** T05 최종 체크포인트를 읽는 추론 서버와 대화창 HTTP 요청을 연결했다. 서버는 기존 사용자 컨텍스트 API로 로그인 세션을 확인하고, 입력과 응답 형식을 검사한다. 지도 앱은 현재 세션에서 등록된 레이어·서비스·시설 유형을 조회한 뒤 실행한다. [실행 방법과 사내 연결 설정](archive.md#t12-학습-모델을-지도-대화창에-연결)
- **검증** Chromium에서 실제 모델 응답으로 메디나 레이어 표시와 카메라 이동, Asset Analysis 열기와 Park 필터 적용을 확인했다. 금지 요청·잘못된 대상·시간 초과·워크스페이스 전환은 지도 상태를 바꾸지 않았고, 응답 오류 시 입력을 다시 보낼 수 있었다. 인증과 지도 목록에는 로컬 테스트 API 응답을 사용했다.

- **어떤 작업인지** T04에서 저장한 모델을 사내 서버에서 불러오고, 테스트 요청으로 문장 하나를 보내 실제 의도와 대상이 반환되는지 확인한다. 다음으로 대화창을 API에 연결하고 T07의 대상 조회에 결과를 넘긴다. 모델 응답을 일부러 지연하거나 형식을 틀리게 보내 재시도 안내와 화면 상태를 확인한다.
- **왜 필요한지** 학습 때 만든 파일은 모델을 다시 실행할 수 있게 해 준다. 브라우저에서 그 모델을 사용하려면 서버가 요청을 받아 결과를 돌려줘야 한다. 응답을 검증하면 오래된 세션의 응답이나 형식이 잘못된 결과가 지도를 조작하는 것을 막을 수 있다.
- **배울 기술과 도구** HTTP 요청·응답, JSON, 인증, 시간 초과 처리를 익힌다. 처음에는 `curl`로 서버 응답을 보고, 브라우저를 연결한 뒤 Network 탭에서 요청과 반환값을 확인한다.

##### T13. 미사용 문장 최종 평가 및 통합 검증

- **선행 작업** T03, T08–T12.
- **작업** 마지막까지 사용하지 않은 평가 문장으로 학습 모델과 간단한 비교 기준의 지표를 확인한다. 예상 명령·대상, 보류해야 할 요청의 오실행, 해석 응답 시간을 기록한다. 두 프로젝트에서 `pnpm build`와 `pnpm lint`를 실행하고, 아래 지도 통합 시나리오를 실제 학습 모델로 재현한다.
- [ ] **완료 기준** 재실행 가능한 학습·평가 코드와 버전이 지정된 모델, 미사용 문장 평가 결과, 실제 지도 동작을 확인한 결과가 남는다. 지원 기능은 의도대로 실행하고 보류 대상이나 권한 밖 대상은 화면을 바꾸지 않는다.

- **어떤 작업인지** T03에서 따로 보관한 문장으로 의도와 대상 정답을 채점한 뒤, 브라우저에서 같은 요청을 실제로 실행한다. 결과에 `모델 해석`, `실행 결과`, `응답 시간`을 각각 적는다. 예를 들어 `SHOW_LAYER`와 `메디나 빌딩`이 맞았는데 화면에 건물이 나타나지 않았다면, 모델은 정답으로 채점하고 지도 동작은 별도로 실패로 기록한다.
- **왜 필요한지** 모델이 문장을 이해하는지와 앱이 명령을 끝까지 적용하는지는 다른 검증이다. 결과를 구분하면 예문을 더 만들지, API를 고칠지, 지도 표시 흐름을 확인할지 판단할 수 있다.
- **배울 기술과 도구** Python 평가 스크립트, 브라우저에서 실제 사용 흐름을 재현하는 통합 테스트, 결과표 작성을 사용한다. 모델 버전과 테스트 환경을 함께 적어 다른 사람이 같은 조건에서 확인할 수 있게 한다.

### 통합 검증 시나리오

| 검증 시나리오 | 통과 조건 |
| --- | --- |
| 대화창을 연 상태에서 Layer Management와 Asset Analysis를 사용한다. | 대화창이 유지되고 기존 버튼으로도 조작할 수 있다. |
| 다른 도시를 보고 있는 상태에서 메디나 빌딩을 표시한다. | 체크박스가 켜지고 메디나로 이동해 실제 3D 건물이 나타난다. |
| 같은 표시 요청을 반복하고 “방금 켠 건물 레이어 다시 꺼 줘”를 입력한다. | 반복 요청으로 표시가 뒤집히지 않으며, 후속 요청으로 대상 레이어만 꺼진다. |
| 꺼져 있는 레이어에 “메디나 빌딩 위치로 이동해 줘”를 입력한다. | 카메라가 대표 좌표로 이동하고 체크박스는 꺼진 상태를 유지한다. |
| 챗봇에서 배경지도를 이름으로 선택하고 “Asset Analysis 열어 줘”, “공원만 보여줘”를 차례로 입력한다. | 배경지도와 서비스 진입 결과가 기존 UI 동작과 일치하고, 공원 필터 결과가 직접 Park 탭을 눌렀을 때와 같다. |
| 학습에 들어가지 않았던 표현으로 현재 목록에 있는 레이어를 요청한다. | 모델이 의도와 이름을 찾아내고, 앱이 현재 목록에서 해당 레이어를 선택한다. |
| “메디나 빌딩을 켜지 마”라고 입력한다. | 문장에 ‘켜’가 있어도 레이어 상태를 변경하지 않는다. |
| 대상이 모호하거나 접근 가능한 목록에 없는 레이어를 요청한다. | 후보를 되묻거나 현재 사용할 수 없다고 안내하고 지도는 그대로 유지된다. |
| 모델 응답 대기 중 로그아웃하거나 워크스페이스를 전환한다. | 이전 세션 응답이 새 세션의 화면에 적용되지 않는다. |
| 모델 요청이 시간 초과되거나 응답 형식이 잘못된다. | 화면 동작 없이 다시 시도할 수 있는 안내를 표시한다. |

기능별 정상 시나리오가 모두 통과하고, 모호한 명령이나 권한 밖 대상에 대한 잘못된 실행이 없어야 한다. 평가 결과와 실패 유형을 기록해 다음 학습 데이터에서 보강할 표현과 지원 범위를 결정한다.


---

## 지도 AI Assistant PoC 구현 설명서

컴퓨터공학을 전공했고 API와 UI를 구현해 봤지만 AI 개발은 처음인 개발자를 위한 문서다. 첫 부분에서는 “메디나 빌딩을 보여줘” 한 문장이 지도에 반영되는 과정으로 학습과 추론을 설명한다. 이어 실제 코드와 실험 결과를 따라간다. 작업별 진행 상태는 기존 체크리스트에서 확인할 수 있다. [PoC 작업 계획과 체크리스트](archive.md#지도-플랫폼-공통-ai-챗봇-poc-설계)

### 1. “메디나 빌딩을 보여줘”를 보내면 어떻게 되나

Layer Management에서 `Madinah Buildings` 체크박스를 누르면 앱이 해당 레이어를 켠다. 챗봇에서도 그 지도 동작을 재사용한다. 사용자가 버튼 대신 문장을 입력하므로, 앱이 실행할 동작과 대상을 알아내는 일을 AI 모델에 맡겼다.

1. **모델이 문장을 해석한다.** “메디나 빌딩을 보여줘”에서 할 일은 `SHOW_LAYER`, 원문에 나온 대상은 `메디나 빌딩`이라고 답한다.
2. **앱이 실제 대상을 찾는다.** 현재 사용자의 레이어 목록과 별칭을 확인해 `메디나 빌딩`을 `Madinah Buildings` 레이어로 연결한다. 일치하는 대상이 둘 이상이면 후보를 물어본다.
3. **앱이 기존 기능을 실행한다.** 레이어 표시 상태를 바꾸고 이동 위치가 있으면 카메라 이동을 시작한다. 대화창에는 실제 실행 결과를 문장으로 표시한다.

같은 문장이어도 접속한 워크스페이스에 그 레이어가 있느냐에 따라 실행 결과가 달라질 수 있다. 모델에 주는 정답에는 **원문에서 찾아낸 이름**이 들어가고, 앱은 요청할 때마다 현재 목록에서 **실제로 사용할 레이어**를 찾는다.

#### 모델이 배우는 내용

이미 여러 언어를 처리하도록 학습된 공개 모델 `Qwen3-0.6B`에서 출발했다. 프론트·백엔드 소스를 참고해 지원할 동작을 정하고, 모델을 추가 학습할 때는 팀이 작성한 **사용자 문장과 정답의 쌍**을 사용했다. 가까운 문장이라도 기대하는 행동이 다르면 정답을 다르게 붙였다. [의도와 대상의 라벨 기준](archive.md#t01-지도-챗봇의-의도대상-라벨과-명령-형식)

| 사용자 문장 | 정답 | 앱에서 기대하는 동작 |
| --- | --- | --- |
| 메디나 빌딩을 보여줘 | `SHOW_LAYER`, `메디나 빌딩` | 레이어를 켜고 이동 위치가 있으면 이동을 시작한다. |
| 메디나 빌딩 위치로 이동해 줘 | `FLY_TO_LAYER`, `메디나 빌딩` | 현재 레이어 표시 상태를 유지하며 카메라를 이동한다. |
| 메디나 빌딩을 켜지 마 | `UNSUPPORTED`, 대상 없음 | 화면 상태를 유지하고 지원 범위를 안내한다. |
| 공원만 보여줘 | `SET_ASSET_TYPE`, `공원` | 열린 Asset Analysis에서 준비된 도시의 Park 필터를 적용한다. |

**학습**할 때는 문장과 정답을 함께 사용한다. 모델이 정답을 구성하는 토큰을 더 잘 예측하도록 가중치를 조정한다. 토큰은 모델이 문장을 처리하는 글자 또는 단어 조각이다. **추론**할 때는 사용자 문장만 주고 모델이 그 자리에서 답을 생성한다. 지도에서 같은 요청을 보낼 때마다 가중치를 다시 학습할 필요가 없다.

**파인튜닝**은 기존 모델을 우리 작업에 맞게 추가 학습하는 일이다. 여기서는 기존 가중치를 고정한 채 소수의 추가 가중치만 학습하는 **LoRA**를 사용했다. 그래서 실행할 때 원본 Qwen 모델과 우리가 학습한 작은 파일인 **어댑터**를 함께 불러온다. [로컬 생성형 모델 학습 기록](archive.md#t04t05-로컬-생성형-llm의-학습과-확인-기준)

#### 이 PoC로 실제로 할 수 있는 일

레이어 켜기와 끄기, 레이어 위치로 이동, 배경 지도 변경, 현재 사용자에게 열려 있는 서비스 메뉴 실행, Asset Analysis 시설 유형 변경을 연결했다. 한 요청에서 실행하는 동작은 하나다. 여러 동작을 한 번에 요청하면 먼저 어느 동작을 할지 묻는다. “방금 켠 레이어”는 같은 지도 세션에서 챗봇이 마지막으로 표시 적용에 성공한 대상을 뜻한다. [지원 명령과 통합 검증 시나리오](archive.md#지도-플랫폼-공통-ai-챗봇-poc-설계)

### 2. 실제로 구현한 순서

| 작업 | 무엇을 만들었나 | 왜 이 순서인가 |
| --- | --- | --- |
| T01 | `intent`와 `target`의 정답 기준을 정했다. | “켜 줘”, “켜지 마”, “위치로 이동해 줘”를 개발자마다 다르게 분류하면 학습과 채점이 흔들린다. |
| T02–T03 | 한국어·영어 예문을 작성하고 학습·검증·최종 평가로 나눴다. 키워드 비교 기준과 평가 스크립트도 만들었다. | 모델이 새 표현을 알아듣는지 보려면, 학습에 등장한 문장과 별도의 문제로 채점해야 한다. |
| T04–T05 | 로컬 GPU에서 생성형 모델을 LoRA로 학습했다. 검증 오류를 보고 예문을 보강했다. | 지도 연결 전에 모델의 의도 판단과 이름 추출부터 따로 확인할 수 있다. |
| T06–T07 | Time Control에서 대화창을 열고, 모델 형식 검사와 현재 사용자 대상 조회를 연결했다. | 앱에서 받은 답을 유효한 실행 요청으로 바꾸는 과정이 있어야 한다. |
| T08–T11 | 레이어·카메라, 배경 지도, 서비스, Asset Analysis 필터를 각각 기존 실행 경로에 연결했다. | 대상 조회와 실제 화면 갱신이 별도로 실패할 수 있으므로 기능별로 확인한다. |
| T12 | 학습한 어댑터를 읽는 로컬 추론 서버와 지도 앱을 연결했다. | 사용자가 문장을 입력하는 순간부터 실제 지도 변경까지 이어지는 흐름을 검증한다. |
| T13 | 보관해 둔 문장으로 최종 평가하고 기능별 통합 결과를 기록하는 단계다. | 검증 세트로 후보를 고른 뒤, 최종 성능은 별도 문제와 실행 환경에서 판단한다. |

기존 체크리스트에서 **T01–T12는 완료**, **T13은 미완료**다. 아래 검증 수치는 T05에서 모델을 비교한 결과다. [작업 체크리스트](archive.md#지도-플랫폼-공통-ai-챗봇-poc-설계)

### 3. 기술 구현 따라가기

#### 데이터와 학습 코드

예문은 한 줄에 JSON 객체 하나를 담는 JSONL 형식이다. 아래는 데이터에 들어 있는 메디나 빌딩 예문을 읽기 쉽게 펼친 것이다. `start`, `end`는 대상 구절의 시작 위치와 끝 바로 뒤의 위치다. `groupId`로 번역과 비슷한 표현을 묶고, 한 묶음 전체를 같은 데이터 세트에 배정한다. `target.kind`는 명시한 이름인 `named`, 이전 레이어를 가리키는 `previous_layer`, 대상이 빠진 `none`을 구분한다. [데이터 형식](archive.md#t02-한국어영어-명령-학습-예문) · [분할 기록](../data/split-manifest.json)

```json
{
  "id": "t02-001",
  "groupId": "madinah-visibility",
  "text": "메디나 빌딩을 보여줘",
  "language": "ko",
  "intent": "SHOW_LAYER",
  "target": { "kind": "named", "text": "메디나 빌딩", "start": 0, "end": 6 }
}
```

처음 128개를 학습 78개, 검증 22개, 최종 평가 28개로 나눴다. T04는 78개로 시작했다. T05에서는 별도의 보강 예문을 넣어 최종 학습 세트를 184개로 늘렸다. 검증 22개는 후보를 비교하는 데 사용했고, 최종 평가 28개에는 학습과 검증에 등장하지 않은 레이어 이름도 포함했다. [평가 세트의 용도](archive.md#t03-데이터-분할과-모델-평가-도구) · [최종 학습 세트](../data/train-t05-generative-v3.jsonl)

Python 학습 코드는 시스템 지시문, 사용자 문장, 정답 JSON을 하나의 토큰 시퀀스로 만든다. 시스템 지시문은 지원 의도와 응답 형식을 설명한다. PyTorch는 입력 전체를 문맥으로 사용하고, **정답 응답 구간에서만** 토큰 예측 오차를 계산한다. PEFT로 마지막 12개 Transformer 층의 지정 모듈에 rank 8 LoRA를 붙였다. 최종 후보는 로컬 RTX 3060 Ti에서 6회 반복 학습했고, `.ai-poc/checkpoints/t05-llm-v3`에 어댑터와 함께 기반 모델 리비전·지시문 등 재현에 필요한 설정을 저장했다. [학습 스크립트](../tools/train_generative_map_assistant.py) · [학습 실행 기록](../.ai-poc/checkpoints/t05-llm-v3/training-run.json)

#### 추론 API에서 지도 실행까지

메디나 빌딩 표시 요청에서 모델이 생성하는 값은 아래와 같다. 앱은 여기서 의도와 원문 구절을 읽어 실행에 필요한 레이어를 찾는다.

```json
{"intent":"SHOW_LAYER","target":{"kind":"named","text":"메디나 빌딩"}}
```

```text
Time Control → AssistantChat → Vite 개발 프록시 → Python 추론 서버
                          ← 검증된 의도와 원문 대상 구절 ←
             대상 조회 → 기존 Map SDK 또는 서비스 동작 → 대화창 안내
```

1. `TimeControl`의 **AI Assistant** 버튼을 누르면 `BottomControl`이 대화창을 연다. `AssistantChat`은 입력을 `POST /ksa-msa/map-assistant/interpret`로 보낸다. 로컬 Vite 프록시가 Python 서버의 `/interpret`로 전달한다. [TimeControl](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/TimeControl.tsx) · [BottomControl](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/BottomControl.tsx) · [HTTP 요청 코드](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/services/mapAssistant.ts) · [Vite 설정](../../KSA-MFA/ksa-platform-front-map/vite.config.ts)
2. Python 서버는 기존 인증 게이트웨이의 `user-context`로 세션을 확인한다. 모델에는 지시문과 사용자 문장을 전달하고, 응답이 JSON인지와 의도·대상 구절이 계약에 맞는지 검사한다. 프로세스 시작 시 모델과 토크나이저를 불러오며, PoC는 추론을 한 번에 한 건 처리한다. 생성 시간 한도는 8초, 브라우저 HTTP 요청 한도는 12초다. [추론 서버](../tools/serve_map_assistant.py)
3. SDK도 모델 응답을 검사한 뒤 레이어 트리, 배경 지도, 권한 있는 서비스 메뉴, 지원 시설 유형에서 대상을 조회한다. 실행 직전에도 대상이 현재 세션에 유효한지 재확인한다. 예를 들어 `SHOW_LAYER`와 `HIDE_LAYER`는 같은 표시 변경 명령의 `visible` 값으로 표현한다. [대상 목록 구성](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantCatalog.ts) · [해석 검사와 명령 변환](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantTargets.ts)
4. 실행 코드가 기존 레이어 표시 함수, `flyToLayer`, 배경 지도 선택, 서비스 메뉴 또는 Asset Analysis의 필터 변경을 호출한다. Asset Analysis는 별도로 로드되는 프론트 서비스라, 호스트 지도 앱이 넘겨주는 콜백에 플러그인이 필터 변경 함수를 등록한다. [명령 실행](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantCommands.ts) · [Asset Analysis 연결](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/assetAnalysisControls.ts)
5. 실행 상태가 반환되면 앱이 요청 언어에 맞는 안내 문구를 보여 준다. “메디나 빌딩 레이어를 켰습니다. 카메라를 해당 위치로 이동합니다.”는 레이어 표시 상태 변경과 카메라 이동 시작을 뜻한다. 내부 JSON은 개발자 도구의 Network 탭에서 확인할 수 있다. 안내 문구는 한국어·영어·아랍어를 지원하며, 명령 해석 학습·평가는 한국어·영어로 진행했다. [대화 표시 코드](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/AssistantChat.tsx) · [응답 언어 선택](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantResponse.ts)

#### 평가 결과 읽기

| 검증 22문장 | 첫 생성형 후보 T04 | 보강한 최종 생성형 후보 T05 |
| --- | ---: | ---: |
| 의도 정답 | 15/22 | 20/22 |
| 대상 구절 정답 · 구절이 있는 문장 기준 | 8/14 | 13/14 |
| 의도와 대상 모두 정답 | 8/22 | 19/22 |
| JSON·명령 형식 오류 | 1 | 0 |

예문 보강 후에도 제다 빌딩 표시를 카메라 이동으로 판단하거나 `제다 빌딩`에서 `빌딩`만 남기는 오류가 있었다. 이 작은 검증 세트는 학습 후보를 비교하는 기준이다. 최종 평가와 실제 사용 환경의 정확도는 별도로 확인해야 한다. T12에서는 메디나 레이어 표시와 카메라 이동, Asset Analysis의 Park 필터를 로컬 Chromium에서 직접 확인했으며 인증과 지도 목록에는 테스트 응답을 사용했다. [T05 문장별 오류와 비교](archive.md#t04t05-로컬-생성형-llm의-학습과-확인-기준) · [T12 검증 기록](archive.md#검증)

### 4. 처음 따라 해 볼 때

프로젝트 루트에서 아래 두 명령을 실행한다. 첫 명령은 학습용 지시문과 정답을 보여 준다. 둘째 명령은 이 PC에서 학습한 어댑터로 문장 하나를 추론한다. CPU 환경에서 실행하려면 `--device cpu`를 지정할 수 있다. [기반 모델과 Python 환경](archive.md#로컬에서-따라-해보기)

```powershell
.\.ai-poc\llm-venv\Scripts\python.exe tools/train_generative_map_assistant.py example
.\.ai-poc\llm-venv\Scripts\python.exe tools/train_generative_map_assistant.py --device auto predict --checkpoint .ai-poc/checkpoints/t05-llm-v3 --text "메디나 빌딩을 보여줘"
```

다음에는 로그인한 로컬 지도에서 같은 문장을 보내고 **Network 탭의 모델 응답**, **Layer Management 체크박스**, **지도 카메라와 대화창 안내**를 함께 본다. JSON부터 잘못됐다면 모델 해석과 예문을 확인한다. JSON이 맞는데 실행되지 않았다면 현재 목록과 권한, 서비스 준비 상태, 기존 지도 함수를 순서대로 확인한다. [로컬 지도·추론 서버 실행 방법](archive.md#로컬에서-실행)

