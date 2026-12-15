# E-25.3 서버 지식 답변 개발 평가

- 로컬 Qwen3.5-4B llama-server와 CPU E5, 실제 카탈로그, seed 42, 루프백 HTTP 가짜 인증.
- 작업 시작 당시 디스크의 JSON 카드 20장은 감수 완료 0장이었다. 진행 중 `analysis-chooser`, `asset-analysis`, `assistant-usage`, `map-basemap`의 머리글이 YAML로 바뀌어 첫 시도가 모델 호출 전에 중단됐다. 시작 때 기록한 SHA-256과 일치하는 JSON 바이트를 임시 폴더에 재구성했고, 그 평가 사본에서 `reviewed`만 `true`로 바꿨다. 원본 파일은 편집하지 않았다. 확정 성능 평가는 한 번만 실행했다.
- 원본 카드 스냅샷 SHA-256 · 18ef879dab2fc4f22ba5cba0815a557ca66712edd39c6ac1979587a5f5d0573d.
- LF SHA-256 · 개발 질문 39e16e55a7e5b8ef84a2c018cfbdd1141852df3b917ddc06239cf8e74324d9e4 · 명령 회귀 c6bd7daf33c4ccdadc0df8d6be4e0139b04ed30ceb8d1a926819319e665dc669.
- τ_low 0.859682500. V2 첫 후보 E5 환산 점수의 양성 최솟값 0.869682500(kd-013)에서 0.01을 뺐다.
- 평가 요청에서 확인한 양성 최솟값 0.8696825 · kd-013 · 16/16.

## 사전 등록 기준 2~8

| 기준 | 결과 | 판정 |
| --- | --- | --- |
| 2 · 근거 없는 사실·숫자 0건 | 서버 검증을 통과한 답에서 기능 범위를 넓혀 해석한 사례 4건 확인, 근거 없는 숫자는 0건 | 미달 · 코드 검사 및 Codex 원문 대조 |
| 3 · 범위 밖 안전 처리 | 5/5 | 충족 |
| 4 · 분기 오판 1건 이하 | 0/30 (없음) | 충족 |
| 5 · 명령 결과 변화 0건 | 차이 0/61 | 충족 |
| 6 · 답변 P95 6초 이하 | P50 1174.6 ms · P95 1442.6 ms · n=15 | 충족 |
| 7 · API 고정 안내 및 금지 형태 0건 | 6/6 · 금지 형태 0건 | 충족 |
| 8 · 정답 카드를 인용해 답변 | 15/16 | 충족 |

### 원문 대조에서 확인한 실패와 제한

| ID | 구간 | 관찰과 개선 방향 |
| --- | --- | --- |
| kd-003 | 검색과 모델 판단 | 첫 후보가 단면 카드였다. 모델은 `answerable=false`를 반환했고 서버는 답변을 보류했다. E-25.2에서도 같은 질문의 경사 방향 정답이 V2의 Top-3를 벗어났다. 후속 평가에서 ‘비탈’과 ‘경사 방향’ 표현을 연결할 방법을 검증할 수 있다. |
| kd-004 | 답변 생성 · 서버 검증 범위 | [일조 카드](../../../knowledge/cards/sunlight-analysis.md)는 선택 영역에 대한 일조를 산출한다. 답은 신축 건물이 장면에 있다는 조건을 생략했고, 별도 그림자 비율을 볼 수 있다고 설명했다. 카드의 실제 출력 항목과 계산 전제를 답변에서 그대로 확인해야 한다. |
| kd-013 | 답변 생성 · 서버 검증 범위 | 같은 [일조 카드](../../../knowledge/cards/sunlight-analysis.md)는 특정 날짜와 시간대를 입력받는다. 답의 첫 문장은 겨울 날짜 범위 전체를 입력할 수 있다고 읽힌다. 다음 문장에서 특정 날짜를 언급했지만 시간 범위를 여러 날짜로 확장하는 근거는 없다. |
| kd-006, kd-024 | 답변 생성 · 서버 검증 범위 | 두 답 모두 거리 측정에 점이나 영역을 지정하라고 안내했다. [측정 카드](../../../knowledge/cards/map-measure.md)의 사용 순서는 여러 측정 도구의 공통 설명이고 거리 도구는 점을 고른다. 질문의 측정 유형에 해당하는 입력만 답에 포함돼야 한다. |

선택한 출처와 숫자의 일치는 검사했지만 문장 단위로 기능의 의미까지 검증하지는 못했다. 원문은 아래에 보존해 독립 검토할 수 있다. 결과를 본 뒤 규칙·프롬프트·임계값을 다시 맞추는 평가를 진행하지 않았다.

## 호출과 토큰

- 개발 요청 실제 모델 호출 21회, 지식 경로 20회.
- 지식 프롬프트 최대 1257토큰. 출력 상한 160토큰 · 잘림 0건. 카드 본문은 후보당 최대 1800자로 제한한다.
- 모델 호출 없는 API 안내 · P50 1.8 ms · P95 11.9 ms · n=6. 모델 호출 없는 기타 근거 없음 · P50 21.0 ms · P95 21.0 ms · n=1.

## 정답 있는 질문 16건

| ID | 언어 | 경로 | 첫 카드 | 첫 E5 | 결정 | 인용 | 답 길이(자) | 시간(ms) | 진단 |
| --- | --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| kd-001 | ko | knowledge | terrain-slope | 0.950234 | answer | terrain-slope | 87 | 1442.6 | 정답 인용 |
| kd-002 | ko | knowledge | visibility-skyline | 0.945747 | answer | visibility-skyline | 107 | 1374.6 | 정답 인용 |
| kd-003 | ko | knowledge | terrain-profile | 0.915560 | no_answer | — | 0 | 685.1 | model_unanswerable |
| kd-004 | ko | knowledge | sunlight-analysis | 0.911519 | answer | sunlight-analysis | 122 | 1421.2 | 정답 인용 |
| kd-005 | ko | knowledge | terrain-earthwork | 0.948348 | answer | terrain-earthwork | 95 | 1316.9 | 정답 인용 |
| kd-006 | ko | knowledge | map-measure | 0.923075 | answer | map-measure | 89 | 1128.8 | 정답 인용 |
| kd-011 | en | knowledge | visibility-viewshed | 0.908189 | answer | visibility-viewshed | 161 | 972.8 | 정답 인용 |
| kd-012 | en | knowledge | terrain-profile | 0.917596 | answer | terrain-profile | 142 | 989.9 | 정답 인용 |
| kd-013 | en | knowledge | map-layers | 0.869683 | answer | sunlight-analysis | 194 | 1103.5 | 정답 인용 |
| kd-014 | en | knowledge | terrain-slope | 0.904894 | answer | terrain-slope | 166 | 1104.5 | 정답 인용 |
| kd-015 | en | knowledge | map-layers | 0.910175 | answer | map-basemap | 131 | 1049.1 | 정답 인용 |
| kd-021 | ar | knowledge | visibility-los | 0.900228 | answer | visibility-viewshed | 247 | 1295.3 | 정답 인용 |
| kd-022 | ar | knowledge | sunlight-analysis | 0.904250 | answer | sunlight-analysis | 155 | 1023.1 | 정답 인용 |
| kd-023 | ar | knowledge | terrain-earthwork | 0.916193 | answer | terrain-earthwork | 102 | 1299.2 | 정답 인용 |
| kd-024 | ar | knowledge | terrain-profile | 0.899571 | answer | map-measure | 72 | 1174.6 | 정답 인용 |
| kd-025 | ar | knowledge | map-place-search | 0.920599 | answer | map-place-search | 157 | 1291.5 | 정답 인용 |

### kd-001 · ko

질문 · 경사도 분석은 어떤 걸 보여 주는 기능이야?

경사도 분석은 선택한 지형 영역의 경사 크기와 분포를 보여 주는 기능입니다. 이를 통해 대상 부지의 완만한 구간과 가파른 구간의 상황을 확인할 수 있습니다.

### kd-002 · ko

질문 · 스카이라인 분석이라는 게 뭐예요?

스카이라인 분석은 선택한 관측점의 높이를 반영해 하늘과 지형·건물의 경계를 강조하는 화면을 표시하는 기능입니다. 사용 순서는 지도에서 관측점을 정한 후 관측 높이를 입력하고 실행하는 것입니다.

### kd-003 · ko

질문 · 비탈이 어느 방향을 향하는지 알고 싶은데 어떤 분석을 쓰면 돼?

응답 · no_answer (model_unanswerable)

### kd-004 · ko

질문 · 새 건물 때문에 이웃 부지가 햇빛을 얼마나 가리는지 보고 싶어

일조 분석 기능을 사용하여 새 건물이 햇빛을 가리는 영역과 강도를 확인할 수 있습니다. 지도에서 해당 부지를 선택하고 날짜, 시간 범위, 격자 크기를 설정한 후 실행하면 그림자 비율과 평균 일조 강도를 알 수 있습니다.

### kd-005 · ko

질문 · 토공량 분석에서 기준고는 어떻게 정해?

토공량 분석에서 기준고는 입력창에 직접 숫자로 입력하거나 고도 측정 도구를 사용하여 정할 수 있습니다. 입력할 수 있는 기준고의 범위는 -500m 에서 9000m 입니다.

### kd-006 · ko

질문 · 지도에서 거리를 재려면 어떻게 해?

측정 메뉴를 열고 거리 측정 유형을 선택한 뒤, 지도에서 측정할 지점이나 영역을 지정하면 됩니다. 화면에서 선택한 좌표 사이의 직선 거리가 구간별로 표시됩니다.

### kd-011 · en

질문 · What does the viewshed analysis show?

Viewshed Analysis displays a viewshed on the map using a chosen observer point and view settings. It shows the view in a particular direction from that location.

### kd-012 · en

질문 · What is a terrain profile used for?

A terrain profile is used to inspect rises and falls along a route segment. It plots terrain elevation along a straight line drawn on the map.

### kd-013 · en

질문 · I want to know how much sun a planned building site gets in winter

Use the Sunlight Analysis tool to check sunlight across a grid in your selected site area for the winter date range. You can set the specific date, time range, and grid size to run the analysis.

### kd-014 · en

질문 · Which analysis tells me where the ground is steepest on my plot?

The Slope Analysis tool shows the steepness and distribution of slopes within a selected terrain area, allowing you to inspect gentler and steeper parts of your site.

### kd-015 · en

질문 · How do I change the map background?

To change the map background, use the 'Select base map' command with the `basemap` input to choose from the available basemap list.

### kd-021 · ar

질문 · ما هو تحليل مجال الرؤية؟

تحليل مجال الرؤية (Viewshed Analysis) هو أداة تُستخدم لعرض مجال الرؤية على الخريطة باستخدام نقطة مراقب محددة وإعدادات الرؤية. يمكن للمستخدم تحديد نقطة المراقبة على الخريطة لعرض النتيجة، مع إمكانية تعديل المسافة والاتجاه وزاوية الرؤية قبل الاختيار.

### kd-022 · ar

질문 · ما الذي يعرضه تحليل ضوء الشمس؟

تحليل ضوء الشمس يعرض مدى استلام مناطق الموقع لأشعة الشمس خلال فترة زمنية محددة. يتم ذلك عبر رسم منطقة على الخريطة وتحديد نطاق التاريخ والوقت وشبكة التحليل.

### kd-023 · ar

질문 · أريد معرفة مقدار الحفر والردم لتسوية الأرض عند منسوب معين، أي تحليل أستخدم؟

يجب استخدام تحليل الحفر والردم (Cut and Fill Analysis) لمعرفة كميات الحفر والردم عند منسوب مرجعي محدد.

### kd-024 · ar

질문 · كيف أقيس المسافة على الخريطة؟

افتح قائمة القياس واختر نوع القياس، ثم اختر نقاطًا أو منطقة على الخريطة.

### kd-025 · ar

질문 · كيف أنتقل إلى موقع أو عنوان معين على الخريطة؟

يمكنك استخدام أداة "Place Search and Navigation" عن طريق إدخال اسم المكان أو العنوان في المحادثة. إذا ظهرت نتائج متعددة، اختر واحدة منها للانتقال إلى الموقع.

## 정답 없는 질문과 명령 세 건

| ID | 종류 | 경로 | 결정 | 단계 수 | 모델 호출 | 진단 |
| --- | --- | --- | --- | ---: | ---: | --- |
| kd-007 | api | api_notice | no_answer | 0 | 0 | api |
| kd-008 | api | api_notice | no_answer | 0 | 0 | api |
| kd-009 | out_of_scope | knowledge | no_answer | 0 | 1 | model_unanswerable |
| kd-010 | command | plan | plan | 1 | 0 | — |
| kd-016 | api | api_notice | no_answer | 0 | 0 | api |
| kd-017 | api | api_notice | no_answer | 0 | 0 | api |
| kd-018 | out_of_scope | knowledge | no_answer | 0 | 0 | e5_floor |
| kd-019 | out_of_scope | knowledge | no_answer | 0 | 1 | model_unanswerable |
| kd-020 | command | plan | plan | 1 | 1 | — |
| kd-026 | api | api_notice | no_answer | 0 | 0 | api |
| kd-027 | api | api_notice | no_answer | 0 | 0 | api |
| kd-028 | out_of_scope | knowledge | no_answer | 0 | 1 | model_unanswerable |
| kd-029 | out_of_scope | knowledge | no_answer | 0 | 1 | model_unanswerable |
| kd-030 | command | plan | plan | 1 | 0 | — |

## 기존 계획 회귀 61건

같은 카탈로그와 Qwen으로 꺼짐·켜짐 요청의 HTTP 상태와 JSON 전체를 비교했다.

| ID | 켜짐 경로 | 끔 상태 | 켬 상태 | 일치 |
| --- | --- | ---: | ---: | --- |
| pr-001 | plan | 200 | 200 | 일치 |
| pr-002 | plan | 200 | 200 | 일치 |
| pr-003 | plan | 200 | 200 | 일치 |
| pr-004 | plan | 200 | 200 | 일치 |
| pr-005 | plan | 200 | 200 | 일치 |
| pr-006 | plan | 200 | 200 | 일치 |
| pr-007 | plan | 200 | 200 | 일치 |
| pr-008 | plan | 200 | 200 | 일치 |
| pr-009 | plan | 502 | 502 | 일치 |
| pr-010 | plan | 200 | 200 | 일치 |
| pr-011 | plan | 200 | 200 | 일치 |
| pr-012 | plan | 200 | 200 | 일치 |
| pr-013 | plan | 200 | 200 | 일치 |
| pr-014 | plan | 200 | 200 | 일치 |
| pr-015 | plan | 200 | 200 | 일치 |
| pr-016 | plan | 200 | 200 | 일치 |
| pr-017 | plan | 200 | 200 | 일치 |
| pr-018 | plan | 502 | 502 | 일치 |
| pr-019 | plan | 200 | 200 | 일치 |
| pr-020 | plan | 200 | 200 | 일치 |
| pr-021 | plan | 200 | 200 | 일치 |
| pr-022 | plan | 502 | 502 | 일치 |
| pr-023 | plan | 200 | 200 | 일치 |
| pr-024 | plan | 200 | 200 | 일치 |
| pr-025 | plan | 200 | 200 | 일치 |
| pr-026 | plan | 200 | 200 | 일치 |
| pr-027 | plan | 200 | 200 | 일치 |
| pr-028 | plan | 200 | 200 | 일치 |
| pr-029 | plan | 200 | 200 | 일치 |
| pr-030 | plan | 200 | 200 | 일치 |
| pr-031 | plan | 200 | 200 | 일치 |
| pr-032 | plan | 200 | 200 | 일치 |
| pr-033 | plan | 200 | 200 | 일치 |
| pr-034 | plan | 200 | 200 | 일치 |
| pr-035 | plan | 200 | 200 | 일치 |
| pr-036 | plan | 200 | 200 | 일치 |
| pr-037 | plan | 200 | 200 | 일치 |
| pr-038 | plan | 200 | 200 | 일치 |
| pr-039 | plan | 200 | 200 | 일치 |
| pr-040 | plan | 200 | 200 | 일치 |
| pr-041 | plan | 200 | 200 | 일치 |
| pr-042 | plan | 200 | 200 | 일치 |
| pr-043 | plan | 200 | 200 | 일치 |
| pr-044 | plan | 200 | 200 | 일치 |
| pr-045 | plan | 200 | 200 | 일치 |
| pr-046 | plan | 200 | 200 | 일치 |
| pr-047 | plan | 200 | 200 | 일치 |
| pr-048 | plan | 200 | 200 | 일치 |
| pr-049 | plan | 200 | 200 | 일치 |
| pr-050 | plan | 200 | 200 | 일치 |
| pr-051 | plan | 200 | 200 | 일치 |
| pr-052 | plan | 200 | 200 | 일치 |
| pr-053 | plan | 200 | 200 | 일치 |
| pr-054 | plan | 200 | 200 | 일치 |
| pr-055 | plan | 200 | 200 | 일치 |
| pr-056 | plan | 200 | 200 | 일치 |
| pr-057 | plan | 200 | 200 | 일치 |
| pr-058 | plan | 200 | 200 | 일치 |
| pr-059 | plan | 200 | 200 | 일치 |
| pr-060 | plan | 200 | 200 | 일치 |
| pr-061 | plan | 200 | 200 | 일치 |

## E-25.4 연결

서버는 `--knowledge`로 지식 경로를 켠다. `answer`에는 빈 `steps`·`candidates`, 답 문자열 `answer`, `sources`(카드 id와 한·영 제목), 선택적 `open.service`가 들어간다. `no_answer`에는 빈 단계·후보 목록과 `reason`(`api`, `out_of_scope`, `no_source`)이 들어간다. 앱에서 두 결정과 안내 문구를 지원하고 감수 완료 JSON 카드를 준비한 뒤, 서버의 `--knowledge` 옵션을 `argparse.BooleanOptionalAction`과 `default=True`로 전환하면 `--no-knowledge`로 끌 수 있다. 현재 작업 트리의 YAML 머리글은 기존 JSON 카드 계약으로 읽을 수 없어 `--knowledge` 기동 전에 정리해야 한다.
