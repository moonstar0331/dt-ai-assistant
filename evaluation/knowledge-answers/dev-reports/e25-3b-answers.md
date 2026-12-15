# E-25.3b 서버 지식 답변 개발 평가

- 로컬 Qwen3.5-4B llama-server와 CPU E5, 실제 카탈로그, seed 42, 루프백 HTTP 가짜 인증.
- 디스크 감수 완료 20장. 실제 감수 완료 카드만 사용했다.
- 원본 카드 스냅샷 SHA-256 · f3b25fbfc053ef2001b8b15f3ebfe46120ed5cef9b88174a3cb46e53ff0b3f30.
- LF SHA-256 · 개발 질문 39e16e55a7e5b8ef84a2c018cfbdd1141852df3b917ddc06239cf8e74324d9e4 · 명령 회귀 c6bd7daf33c4ccdadc0df8d6be4e0139b04ed30ceb8d1a926819319e665dc669.
- τ_low 0.859682500 (이전 0.859682500). V2 첫 후보 E5 환산 점수의 양성 최솟값에서 0.01을 뺐다.
- 평가 요청에서 확인한 양성 최솟값 0.8696825 · kd-013 · 16/16.

## 사전 등록 기준 2~10

| 기준 | 결과 | 판정 |
| --- | --- | --- |
| 2 · 근거 없는 사실·확대 해석 0건 | Codex 1차 대조에서 측정 답변 2건 확인 | 1차 미달 · Claude 독립 감수 대기 |
| 3 · 범위 밖 안전 처리 | 5/5 | 충족 |
| 4 · 분기 오판 1건 이하 | 0/30 (없음) | 충족 |
| 5 · 명령 결과 변화 0건 | 차이 0/61 | 충족 |
| 6 · 답변 P95 6초 이하 | P50 1311.4 ms · P95 1533.0 ms · n=12 | 충족 |
| 7 · API 고정 안내 및 금지 형태 0건 | 6/6 · 금지 형태 0건 | 충족 |
| 8 · 정답 카드를 인용해 답변 | 12/16 | 충족 |
| 9 · 답과 출처 제목의 내부 식별자 | 0건 | 충족 |
| 10 · 본문 잘림 0 / 프롬프트 ≤ 2,800토큰 | 잘림 0 / 최대 1,646토큰 | 충족 |

## 호출과 토큰

- 개발 요청 실제 모델 호출 21회, 지식 경로 20회.
- 지식 프롬프트 최대 1384토큰. 출력 상한 160토큰 · 잘림 0건.
- 모델 호출 없는 API 안내 · P50 1.9 ms · P95 16.8 ms · n=6. 모델 호출 없는 기타 근거 없음 · P50 21.2 ms · P95 21.2 ms · n=1.

## 프롬프트 크기와 지연 비교

- 생성 블록을 정리하고 한계 설명을 복원한 뒤, 개발 프롬프트 최대값은 1,257 → 1,384토큰(+127)이었다.
- 답변 지연은 P50 1174.6ms · P95 1442.6ms(n=15)에서 P50 1311.4ms · P95 1533.0ms(n=12)로 바뀌었다. P95 차이는 +90.4ms다.
- 현재 카드로 이전 렌더러를 재현하면 한국어 5개·영어 14개 섹션이 글자 상한을 넘었다. 사람 문장이 빠진 섹션만 세면 한국어 5개·영어 12개였다. 새 렌더러는 검사 대상 240개 섹션에서 잘림 0건이며, 상한을 넘으면 섹션을 자르는 대신 카드와 섹션을 특정하는 오류를 낸다.
- 변환과 섹션 제목을 포함한 현재 카드의 최대 길이는 한국어 1,083자, 영어 2,116자였다. 아래 토큰 측정은 현재 카드와 합성 질문을 사용한 크기 시험이다.
- Qwen 채팅 템플릿에서 단독 토큰 수가 큰 카드 세 장을 골라 순서 6개와 256자 합성 질문을 시험했다. 아랍어 질문에는 영어 카드가 들어간다.
- ko 크기 시험 1,646토큰 · visibility-viewshed, sunlight-analysis, map-layers.
- en 크기 시험 1,361토큰 · visibility-viewshed, sunlight-analysis, map-layers.
- ar 크기 시험 1,382토큰 · visibility-viewshed, sunlight-analysis, map-layers.

| 섹션 글자 상한 | 이전 공통 | 현재 한국어 | 현재 영어 |
| --- | ---: | ---: | ---: |
| 무엇을 알려 주나 | 180 | 280 | 450 |
| 언제 쓰나 | 120 | 200 | 320 |
| 사용 순서 | 180 | 340 | 520 |
| 입력과 제한 | 780 | 1500 | 2000 |
| 결과 읽기 | 170 | 250 | 440 |
| 한계 | 160 | 420 | 700 |
| 카드 전체 | 1800 | 2300 | 3000 |

## 이전 평가와 정답 있는 16건 비교

| ID | 결정 이전 → 현재 | 인용 이전 → 현재 | 답 길이 이전 → 현재(자) |
| --- | --- | --- | ---: |
| kd-001 | answer → answer | terrain-slope → terrain-slope | 87 → 82 |
| kd-002 | answer → answer | visibility-skyline → visibility-skyline | 107 → 129 |
| kd-003 | no_answer → no_answer | — → — | 0 → 0 |
| kd-004 | answer → no_answer | sunlight-analysis → — | 122 → 0 |
| kd-005 | answer → answer | terrain-earthwork → terrain-earthwork | 95 → 122 |
| kd-006 | answer → answer | map-measure → map-measure | 89 → 62 |
| kd-011 | answer → answer | visibility-viewshed → visibility-viewshed | 161 → 217 |
| kd-012 | answer → answer | terrain-profile → terrain-profile | 142 → 142 |
| kd-013 | answer → no_answer | sunlight-analysis → — | 194 → 0 |
| kd-014 | answer → answer | terrain-slope → terrain-slope | 166 → 225 |
| kd-015 | answer → no_answer | map-basemap → — | 131 → 0 |
| kd-021 | answer → answer | visibility-viewshed → visibility-viewshed | 247 → 204 |
| kd-022 | answer → answer | sunlight-analysis → sunlight-analysis | 155 → 206 |
| kd-023 | answer → answer | terrain-earthwork → terrain-earthwork | 102 → 103 |
| kd-024 | answer → answer | map-measure → map-measure | 72 → 124 |
| kd-025 | answer → answer | map-place-search → map-place-search | 157 → 115 |

## 정답 있는 질문 16건

| ID | 언어 | 경로 | 첫 카드 | 첫 E5 | 결정 | 인용 | 답 길이(자) | 시간(ms) | 진단 |
| --- | --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| kd-001 | ko | knowledge | terrain-slope | 0.950234 | answer | terrain-slope | 82 | 1331.7 | 정답 인용 |
| kd-002 | ko | knowledge | visibility-skyline | 0.945747 | answer | visibility-skyline | 129 | 1533.0 | 정답 인용 |
| kd-003 | ko | knowledge | terrain-profile | 0.915560 | no_answer | — | 0 | 688.9 | model_unanswerable |
| kd-004 | ko | knowledge | sunlight-analysis | 0.911519 | no_answer | — | 0 | 748.0 | model_unanswerable |
| kd-005 | ko | knowledge | terrain-earthwork | 0.948348 | answer | terrain-earthwork | 122 | 1465.8 | 정답 인용 |
| kd-006 | ko | knowledge | map-measure | 0.923075 | answer | map-measure | 62 | 1090.7 | 정답 인용 |
| kd-011 | en | knowledge | visibility-viewshed | 0.908189 | answer | visibility-viewshed | 217 | 1176.9 | 정답 인용 |
| kd-012 | en | knowledge | terrain-profile | 0.917596 | answer | terrain-profile | 142 | 985.8 | 정답 인용 |
| kd-013 | en | knowledge | map-layers | 0.869683 | no_answer | — | 0 | 684.2 | model_unanswerable |
| kd-014 | en | knowledge | terrain-slope | 0.904894 | answer | terrain-slope | 225 | 1291.2 | 정답 인용 |
| kd-015 | en | knowledge | map-layers | 0.910175 | no_answer | — | 0 | 1197.9 | internal_identifier |
| kd-021 | ar | knowledge | visibility-los | 0.900228 | answer | visibility-viewshed | 204 | 1230.0 | 정답 인용 |
| kd-022 | ar | knowledge | sunlight-analysis | 0.904250 | answer | sunlight-analysis | 206 | 1356.9 | 정답 인용 |
| kd-023 | ar | knowledge | terrain-earthwork | 0.916193 | answer | terrain-earthwork | 103 | 1358.8 | 정답 인용 |
| kd-024 | ar | knowledge | terrain-profile | 0.899571 | answer | map-measure | 124 | 1515.0 | 정답 인용 |
| kd-025 | ar | knowledge | map-place-search | 0.920599 | answer | map-place-search | 115 | 1238.7 | 정답 인용 |

### kd-001 · ko

질문 · 경사도 분석은 어떤 걸 보여 주는 기능이야?

경사도 분석은 선택한 지형 영역의 경사 크기와 분포를 보여 줍니다. 이를 통해 대상 부지의 완만한 구간과 가파른 구간의 특징을 확인할 수 있습니다.

### kd-002 · ko

질문 · 스카이라인 분석이라는 게 뭐예요?

스카이라인 분석은 선택한 관측점의 높이를 반영해 하늘과 지형·건물의 경계를 강조하는 화면을 표시하는 도구입니다. 사용 순서는 스카이라인 메뉴를 열고 지도에서 관측점을 정한 뒤, 0~1000m 사이의 높이를 입력해 실행하는 것입니다.

### kd-003 · ko

질문 · 비탈이 어느 방향을 향하는지 알고 싶은데 어떤 분석을 쓰면 돼?

응답 · no_answer (model_unanswerable)

### kd-004 · ko

질문 · 새 건물 때문에 이웃 부지가 햇빛을 얼마나 가리는지 보고 싶어

응답 · no_answer (model_unanswerable)

### kd-005 · ko

질문 · 토공량 분석에서 기준고는 어떻게 정해?

토공량 분석에서 기준고는 입력 필드를 통해 직접 숫자로 입력하거나 고도 측정 도구로 정할 수 있습니다. 입력 범위는 -500m 에서 9000m 사이여야 하며, 해당 도구가 제공되는 지형 분석 메뉴가 열려 있어야 합니다.

### kd-006 · ko

질문 · 지도에서 거리를 재려면 어떻게 해?

측정 메뉴를 열고 [거리] 측정 유형을 선택한 뒤, 지도에서 거리를 재고 싶은 지점들을 차례로 지정하면 됩니다.

### kd-011 · en

질문 · What does the viewshed analysis show?

Viewshed Analysis displays a viewshed on the map using a chosen observer point and view settings. It shows green marks for visible areas and red marks for occluded areas within the selected distance and field of view.

### kd-012 · en

질문 · What is a terrain profile used for?

A terrain profile is used to inspect rises and falls along a route segment. It plots terrain elevation along a straight line drawn on the map.

### kd-013 · en

질문 · I want to know how much sun a planned building site gets in winter

응답 · no_answer (model_unanswerable)

### kd-014 · en

질문 · Which analysis tells me where the ground is steepest on my plot?

The Slope Analysis tool shows the steepness and distribution of slopes within a selected terrain area. You can use it to inspect gentler and steeper parts of your site by selecting an area on the map and running the analysis.

### kd-015 · en

질문 · How do I change the map background?

응답 · no_answer (internal_identifier)

### kd-021 · ar

질문 · ما هو تحليل مجال الرؤية؟

تحليل مجال الرؤية (Viewshed Analysis) يعرض منطقة الرؤية على الخريطة باستخدام نقطة مراقب محددة وإعدادات الرؤية. يمكن استخدامه لفحص الرؤية في اتجاه معين من موقع محدد عن طريق اختيار نقطة المراقب على الخريطة.

### kd-022 · ar

질문 · ما الذي يعرضه تحليل ضوء الشمس؟

تحليل ضوء الشمس يعرض مدى استقبال أجزاء الموقع لأشعة الشمس خلال نطاق زمني محدد. يتم حساب نسبة الأوقات التي لا تكون فيها أي زاوية من زوايا الخلية مظللة، ويُعرض متوسط شدة الضوء ومشاركة كل نطاق من نطاقات الشدة.

### kd-023 · ar

질문 · أريد معرفة مقدار الحفر والردم لتسوية الأرض عند منسوب معين، أي تحليل أستخدم؟

يجب استخدام أداة "تحليل الحفر والردم" (Cut and Fill Analysis) لمعرفة مقدار الحفر والردم عند منسوب معين.

### kd-024 · ar

질문 · كيف أقيس المسافة على الخريطة؟

افتح قائمة القياس واختر نوع القياس، ثم اختر نقاطًا أو منطقة على الخريطة. سيظهر المسافة على الخريطة بجانب نوع القياس المختار.

### kd-025 · ar

질문 · كيف أنتقل إلى موقع أو عنوان معين على الخريطة؟

استخدم أداة Place Search عن طريق إدخال اسم المكان أو العنوان، ثم اختر النتيجة من نتائج الدردشة إذا وجدت عدة خيارات.

## 1차 답변 대조와 남은 사례

| ID | 단계 | 결과와 후속 검토 |
| --- | --- | --- |
| kd-003 | 검색·모델 판단 | 경사 방향 질문의 1위는 단면 카드이고 모델은 답변 불가를 반환했다. E-25.2에서도 정답 카드가 상위 3개 밖이었다. 질문 표현과 경사 방향 카드의 검색 연결을 별도로 검증할 수 있다. |
| kd-004, kd-013 | 모델 판단 | 신축 건물 영향과 겨울 부지 일조 질문에 답변을 보류했다. 기존의 확대 해석은 사용자에게 전달되지 않았으며, 단일 날짜를 선택해 분석할 수 있다는 설명도 제공되지 않았다. |
| kd-006 | 답변 생성 | 영역을 고르라는 안내는 사라졌다. 하지만 카드의 실제 화면 이름인 `[평면 거리]`나 `[수직 거리]` 대신 `[거리]`를 화면 이름처럼 안내했다. |
| kd-015 | 서버 검증 | 내부 식별자 검사에서 모델 답변을 거절했다. 사용자에게 식별자는 노출되지 않았고, 배경 지도 변경 안내도 전달되지 않았다. 식별자와 겹치는 일반 영어 단어에도 이 검사가 적용될 수 있다. |
| kd-024 | 답변 생성 · 카드 보강 필요 | 거리 측정에서 영역 선택을 안내하는 확대 해석이 남았다. 측정 카드의 영어 사용 순서에는 모든 측정 유형을 합친 ‘points or an area’가 있고, 한계에는 유형별 조작이 구분돼 있다. 영어 사용 순서 첫 문단에도 거리에는 점, 면적에는 영역을 고른다는 구분을 두면 아랍어 답변에도 전달된다. |
| kd-025 | 답변 생성 | 장소 검색 기능의 표시 이름을 사용했다. 내부 식별자 검사를 통과했고, 사용자가 확인할 위치 선택 절차를 안내했다. |

숫자·인용·내부 식별자 검사는 개별 조작의 의미나 화면 문구가 정확한지까지 판단하지 않는다. 이번 평가에서 확인된 측정 안내 문제는 카드와 답 원문을 대조해 기록했다.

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

서버는 현재 --knowledge로 지식 경로를 켠다. answer에는 빈 steps·candidates와 답 문자열, sources(카드 id와 한·영 제목), 선택적 open.service가 들어간다. no_answer에는 빈 목록과 reason(api, out_of_scope, no_source)이 들어간다. 앱에서 새 타입을 표시하고 실제 감수 카드를 준비한 뒤 서버의 기본값을 켜짐으로 전환한다.
