# 지도 AI Assistant PoC 결과

> 초기 `/interpret` 기반 PoC의 구현과 검증 기록이다. 현재 실행은 [README](../README.md), 당시 설계는 [PoC 설계 기록](design.md), 개념 설명은 [입문 가이드](llm-agent-concepts.html)를 참고한다.

Time Control의 **AI Assistant**에서 “메디나 빌딩을 보여줘”라고 입력하면, 앱이 Layer Management의 레이어를 켜고 이동 위치가 있으면 카메라 이동을 시작한다. **T01–T12는 완료했고, T13 최종 평가는 남아 있다.** 플랫폼 전체로 확장하는 작업은 별도 설계서에서 관리한다. [고도화 설계서](design.md)

## 처음 읽는 사람을 위한 설명

1. **학습** 공개 모델 Qwen3-0.6B에 사용자 문장과 정답을 보여 줬다. “메디나 빌딩을 보여줘”의 정답은 동작 `SHOW_LAYER`와 대상 이름 `메디나 빌딩`이다. 기존 모델의 가중치를 고정하고 작은 추가 가중치만 학습하는 **LoRA**를 썼다.
2. **추론** 사용자가 실제로 문장을 보내면 학습한 모델이 그 자리에서 동작과 대상 구절을 답한다. “메디나 빌딩을 켜지 마”처럼 비슷한 단어를 쓰더라도 의미에 따라 다른 답을 하도록 예문을 작성했다.
3. **실행** 앱이 현재 사용자의 목록에서 해당 레이어를 찾고 기존 지도 함수를 호출한다. 후보가 둘 이상이면 사용자에게 묻는다. 대화창에는 모델 JSON을 숨기고 확인된 실행 결과를 요청 언어로 안내한다.

## 지원 범위

| 입력 예시 | 실제 동작 |
| --- | --- |
| 메디나 빌딩을 보여줘 / 메디나 빌딩을 꺼 줘 | 해당 레이어를 표시하거나 숨긴다. 표시할 때는 위치가 있으면 카메라도 이동한다. |
| 메디나 빌딩 위치로 이동해 줘 | 현재 표시 상태를 유지하며 카메라만 이동한다. |
| 배경 지도를 위성영상으로 바꿔 줘 | 현재 목록에서 배경 지도를 선택한다. |
| Asset Analysis를 열어 줘 | 현재 사용자 메뉴의 서비스로 진입한다. 설정된 경우 기존 미리보기를 거친다. |
| 공원만 보여줘 | 활성화된 Asset Analysis에서 도시 데이터가 준비되면 Park 필터를 적용한다. |

한 번에 하나의 동작을 실행한다. “Asset Analysis를 열고 공원만 보여줘”처럼 여러 동작이 포함되면 먼저 할 동작을 묻는다. “방금 켠 레이어”는 같은 지도 세션에서 챗봇이 마지막으로 표시한 레이어를 가리킨다.

## 기술 구현

- **데이터와 학습** 처음 작성한 한국어·영어 예문 128개를 학습 78개, 검증 22개, 최종 평가 28개로 나눴다. `groupId`로 번역과 유사 문장을 묶어 같은 세트에 뒀다. 첫 후보의 오류를 바탕으로 학습 세트를 184개로 보강했다. 학습 코드가 시스템 지시문과 사용자 문장을 문맥으로 넣고, 정답 JSON의 토큰에 대해서만 오차를 계산한다. 최종 어댑터는 `.ai-poc/checkpoints/t05-llm-v3`에 있다. [데이터 분할 기록](../data/archive/v1/split-manifest.json) · [최종 학습 데이터](../data/archive/v1/train-t05-generative-v3.jsonl) · [학습 코드](../tools/train_generative_map_assistant.py)
- **추론 API** `AssistantChat`의 `POST /ksa-msa/map-assistant/interpret` 요청을 로컬 Vite 프록시가 Python 서버의 `/interpret`로 전달한다. 서버는 기존 인증 게이트웨이에서 로그인 세션을 확인하고 모델 응답의 JSON 구조와 원문 대상 구절을 검사한다. 모델 생성은 8초, 브라우저 요청은 12초 한도다. [대화창 코드](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/AssistantChat.tsx) · [추론 서버](../tools/serve_map_assistant.py)
- **지도 연결** SDK는 유효한 의도와 대상을 현재 레이어·서비스 목록에서 확인한 뒤 실행한다. 레이어 표시·카메라·배경 지도는 기존 SDK 함수를 사용하고, Asset Analysis 필터는 플러그인에 등록된 콜백을 호출한다. 요청을 기다리는 동안 워크스페이스가 바뀌면 이전 응답의 실행을 취소한다. [대상 조회와 검증](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantTargets.ts) · [실행 코드](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantCommands.ts)
- **결과 표시** 성공, 이미 켜짐, 이동 위치 없음 등 실제 실행 상태를 문장으로 표시한다. 응답 문구는 한국어·영어·아랍어를 지원하며, 명령 해석 학습과 평가는 한국어·영어로 진행했다. 개발 중에는 Network 탭에서 모델 JSON을 확인할 수 있다. [응답 언어 처리](../../KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantResponse.ts)

```json
{"intent":"SHOW_LAYER","target":{"kind":"named","text":"메디나 빌딩"}}
```

## 검증 결과와 진행 상태

같은 검증 문장 22개에서 의도 정답은 **15/22 → 20/22**, 의도와 대상이 모두 맞은 응답은 **8/22 → 19/22**, JSON 형식 오류는 **1건 → 0건**으로 개선됐다. 이 수치는 후보를 고르는 과정의 결과다. 최종 평가 28문장의 점수와 실제 지도 실행 결과는 T13에서 별도로 기록한다. [모델별 상세 결과](archive.md#같은-검증-문장-22개로-비교)

T12에서는 로컬 Chromium에서 실제 모델 호출로 메디나 레이어 표시와 카메라 이동, Asset Analysis의 Park 필터 적용을 확인했다. 인증과 지도 목록 API에는 테스트 응답을 사용했다. 잘못된 대상, 시간 초과, 워크스페이스 변경 시 화면에 적용되지 않는 것도 확인했다. [통합 검증 기록](archive.md#검증)

- [x] T01 의도·대상과 명령 형식 정의
- [x] T02 한국어·영어 학습 예문 작성
- [x] T03 데이터 분할 및 평가 도구 작성
- [x] T04 생성형 모델 첫 학습
- [x] T05 모델 오류 분석 및 예문 보강
- [x] T06 Time Control 대화창 연결
- [x] T07 현재 사용자 대상 조회와 실행 검증
- [x] T08 레이어 표시·숨김과 카메라 이동
- [x] T09 배경 지도 선택
- [x] T10 서비스 메뉴 열기
- [x] T11 Asset Analysis 시설 유형 변경
- [x] T12 로컬 추론 API와 지도 연결
- [ ] T13 미사용 문장 28개 최종 평가 및 지도 통합 검증

세부 완료 기준과 검증 시나리오는 초기 작업 기록에서 확인할 수 있다. [상세 작업 기록](archive.md#구현-작업-순서)

## 로컬에서 확인하기

> 아래 명령은 프로젝트 루트(`D:\dt-cloud\dt-ai-assistant`)에서 실행한다. 전체 명령과 오류 해결은 [README.md](../README.md#실행-명령-powershell)를 따른다.

프로젝트 루트에서 추론 서버를 실행한다. `--auth-url`은 지도 앱이 사용하는 인증 게이트웨이의 `user-context` 주소와 맞춘다.

```powershell
.\.ai-poc\llm-venv\Scripts\python.exe tools\serve_map_assistant.py --device auto --auth-url http://localhost:8000/dt-back-auth/api/get/user-context
```

`ksa-platform-front-map`에서 `VITE_USE_LOCAL_SDK=true`로 `pnpm dev`를 실행한다. 로그인 후 **Time Control → AI Assistant**에서 “메디나 빌딩을 보여줘”를 보내 체크박스, 지도, 대화창 응답을 확인한다. 서버 연결 오류는 `http://127.0.0.1:8012/health`에서 준비 상태를 확인한다. [모델 단독 실행과 재학습](archive.md#로컬에서-따라-해보기) · [사내 연결 설정](archive.md#사내-환경에-연결할-때)
