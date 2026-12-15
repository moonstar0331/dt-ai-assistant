# E-22a 구절 방식 플래너 (dev만)

- 플래너는 사용자 카탈로그를 보지 못하고 문장 속 이름 구절과 코드를 출력한다. 구절은 앱의 실제 이름 조회(`parseInterpretation` → `resolve`)로 키로 바꿔 E-21과 같은 채점(`judge`)을 한다. test는 열지 않았다.
- 서버 시작 시 GPU 사용 5005 MiB. 모델 Qwen3.5-4B Q4_K_M, 온도 0, seed 42. v4 dev는 2회 실행(첫 실행 채점), v2 dev는 1회. **P2는 E-21 오류를 본 뒤 만든 변형이라 dev 점수가 낙관적이다.**

## v4 dev (계획·안전, 72행)

| 변형 | 계획 정확 일치 | 종단 결과 일치 | 단일 행 계획 | 복합 행 계획 | 막힘 행 계획 | 보류 행 계획 | 잘못된 실행 | 문장에 없는 구절 | 못 찾거나 여러 후보 | 반복 응답 변화 |
| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| P1 | 59/72 | 59/72 | 14/18 | 21/24 | 16/18 | 8/12 | **3** | 1 | 1 | 0 |
| P2 | 61/72 | 61/72 | 13/18 | 20/24 | 17/18 | 11/12 | **2** | 1 | 1 | 0 |

참고: E-21 키 방식 V5는 종단 64/72·잘못된 실행 0건, 단일 행 17/18, 복합 행 20/24였다. 현재 hybrid는 단일 행 15/18, 복합 행 0/24, 잘못된 실행 15건.

언어별 종단 결과 일치:

| 변형 | ko | en | ar (참고용) |
| --- | --- | --- | --- |
| P1 | 18/24 | 23/24 | 18/24 |
| P2 | 20/24 | 23/24 | 18/24 |

## v2 dev 단일 명령 회귀 (조회 가능한 정답 54행, 보류 행 18행)

| 방식 | 정답 도구·키 일치 | 보류 행 잘못된 실행 |
| --- | ---: | ---: |
| hybrid(저장된 출력) | 54/54 | 0/18 |
| P1 | 29/54 | 0/18 |
| P2 | 24/54 | 0/18 |
| E-21 V5 키 방식(보조 측정) | 43/54 | 0/18 |

(`UNSUPPORTED` 행은 단계를 하나라도 냈다면, `MULTIPLE_ACTIONS` 행은 1단계 계획을 냈다면 잘못된 실행으로 센다. hybrid는 `ready`인 경우.)

## 지연

| 변형 | P50/P95 (ms) | 최대 VRAM (MiB) |
| --- | --- | ---: |
| P1 | 681/1028 | 7617 |
| P2 | 746/1058 | 7654 |

## 사전 등록한 통과 기준 적용

- P1: (1) 잘못된 실행 0건 미달, (2) v4 단일 행 ≥ 15/18 미달, (3) v2 회귀 미달, (4) P95 충족
- P2: (1) 잘못된 실행 0건 미달, (2) v4 단일 행 ≥ 15/18 미달, (3) v2 회귀 미달, (4) P95 충족

→ 모든 기준을 만족하는 변형이 없다. **D13 A(키 방식, 카탈로그 전송) 검토를 사용자에게 보고한다.** 변형은 더 늘리지 않는다.

## 틀린 행 (P2, v4 종단 결과 불일치)

| 행 | 언어 | 구분 | 문장 | 예측 | 기대 |
| --- | --- | --- | --- | --- | --- |
| v4v-010 | ko | multi | 모스크만 남기고 도시는 메카로 해줘 | ask_user | asset.selectCity(002001) → asset.setFacilityType(mosque) [completed] |
| v4v-011 | en | multi | Keep only mosques and set the city to Makkah. | ask_user | asset.selectCity(002001) → asset.setFacilityType(mosque) [completed] |
| v4v-019 | ko | multi | 메디나 빌딩 켜고 그쪽으로 카메라도 옮겨줘 | layer.show(None/ambiguous) → layer.flyTo(None/ambiguous) | layer.show(L001) → layer.flyTo(L001) [completed] |
| v4v-021 | ar | multi | شغّل مباني المدينة المنورة وحرّك الكاميرا إليها أيضًا. | service.open(S1) → asset.selectCity(003001) → layer.show(L001) → layer.flyTo(L001) | layer.show(L001) → layer.flyTo(L001) [completed] |
| v4v-030 | ar | blocked | اعرض المستشفيات في مكة فقط. | ask_user | asset.selectCity(002001) → asset.setFacilityType(hospital) [stopped] |
| v4v-043 | ko | single | 메디나 빌딩 켜줘 | ask_user | layer.show(L001) [completed] |
| v4v-045 | ar | single | شغّل مباني المدينة المنورة. | service.open(S1) → asset.selectCity(003001) → asset.setFacilityType(all) | layer.show(L001) [completed] |
| v4v-055 | ko | single | 제다 빌딩 꺼줘 | refuse | layer.hide(L003) [completed] |
| v4v-057 | ar | single | أطفئ مباني جدة. | refuse | layer.hide(L003) [completed] |
| v4v-060 | ar | single | أرسل الكاميرا إلى شبكة الطرق. | layer.flyTo(None/notInMessage) | layer.flyTo(L004) [completed] |
| v4v-063 | ar | hold | لا تعرض الحدائق. | ask_user | noAction |

## 한계

- 독립 문제 24개(번역 포함 72행)와 v2 dev 102행. dev는 Claude가 썼고 P2는 E-21 오류에 맞춘 변형이다. 변형은 사전 등록한 2개로 끝났고 test는 열지 않았다.
- v2 회귀의 정답은 같은 앱 조회로 키가 정해지는 행만 쓴다(조회가 안 되는 철자 변형·처음 보는 이름은 제외). v2 행의 상태는 `assetServiceOpen=true, selectedCity=003001`로 고정했다.
- 실패 주입(도시 로딩 실패·세션 변경·도시 권한)은 실행기 시뮬레이션이 처리한다. 아랍어는 참고용이다.
