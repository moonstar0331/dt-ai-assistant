# dt-ai-assistant

KSA 디지털 트윈 플랫폼에서 사용자가 자연어로 지도 기능을 실행하게 하는 **AI Assistant**의 PoC와 고도화 작업 공간이다. 오픈소스 LLM(Qwen3-0.6B + LoRA)을 우리 서버에서 직접 돌리며 외부 LLM API는 쓰지 않는다.

> 지금은 PoC가 끝나고 고도화를 준비하는 단계다. **운영 환경에는 배포하지 않고 로컬 PC에서 동작하는 PoC다.** 처음이면 아래 "읽는 순서"를 따른다.

## 한 줄 동작
"메디나 빌딩을 보여줘" → 모델이 `{"intent":"SHOW_LAYER","target":{"kind":"named","text":"메디나 빌딩"}}`만 답한다 → 프론트가 현재 사용자의 레이어 목록에서 찾고 권한·상태를 확인한 뒤 기존 지도 함수를 실행한다. **모델은 제안만 하고 실행은 앱이 한다.**

## 현재 상태 (2026-12-07)
- PoC T01~T12 완료, T13(최종 평가) 미실행. 모델·검증 결과는 [poc-result.md](docs/poc-result.md).
- 고도화 설계와 결정 D1~D6 확정. 7개 task 계획서(E-01~E-07)는 승인 대기. [design.md](docs/design.md), [plans.md](docs/plans.md).
- 최신 진행 상황과 열린 과제는 [SESSION.md](SESSION.md).

## 읽는 순서
1. [docs/guide-llm-beginners.md](docs/guide-llm-beginners.md): 오픈소스 LLM 개발이 처음이라면 먼저.
2. [docs/poc-result.md](docs/poc-result.md): 지금 무엇이 되어 있고 얼마나 맞는가.
3. [docs/design.md](docs/design.md): 무엇을 어떻게 고도화할지, 확정된 결정, 단계별 로드맵.
4. [docs/plans.md](docs/plans.md): 다음에 할 task와 계획서(E-01~E-07).
5. [docs/archive.md](docs/archive.md): PoC 당시 상세 기록 9개를 합친 문서. 맨 앞에 색인이 있다(필요할 때만).

## 폴더
| 경로 | 내용 |
| --- | --- |
| `docs/` | 모든 문서 5개: `design`, `poc-result`, `guide-llm-beginners`, `plans`, `archive` |
| `docs/plans.md` | task 계획서(`E-nn`). 작업 전 계획서·승인 필수 |
| `SESSION.md` | Codex·Claude 공유 작업 기록(루트) |
| `data/` | 학습·검증·평가 데이터(JSONL) |
| `tools/` | 학습·평가·추론 서버 Python 코드 |
| `docs/archive.md` | PoC 당시 상세 기록(수정하지 않음) |
| `AGENTS.md`, `README.md` | 루트 파일. Codex·Claude 공용 작업 규칙(도구가 루트에서 찾는다)과 진입점 |

모델 파일과 가상환경은 프로젝트 안 `.ai-poc\`에 있다(`pretrained\`, `checkpoints\`, `llm-venv\`). 용량이 크고 재생성할 수 있어서 `.gitignore`로 원격 저장소에서 제외한다. 가상환경(`llm-venv`)은 `python.exe`로 직접 실행하면 옮긴 뒤에도 동작하지만, `pip.exe` 같은 실행 파일은 옛 경로를 가리키므로 `& $py -m pip ...` 형태로 쓴다.

## 실행 명령 (PowerShell)

**모든 명령은 프로젝트 루트 `D:\dt-cloud\dt-ai-assistant`에서 실행한다.** 상대 경로(`.ai-poc`)가 루트 기준이라서 `tools\` 같은 다른 폴더에서 실행하면 "경로를 찾을 수 없다"는 오류가 난다. 터미널을 열 때마다 아래 두 줄을 먼저 입력한다. **PowerShell 전용이다.** Git Bash에서는 `&`가 문법 오류가 되고, `$py` 줄을 건너뛰면 PowerShell에서도 `& $py`가 "잘못된 개체를 생성했습니다" 오류를 낸다. 두 줄 없이 쓰려면 `$py` 자리에 `.\.ai-poc\llm-venv\Scripts\python.exe`를 그대로 적는다(Git Bash는 `./.ai-poc/llm-venv/Scripts/python.exe`, 서버는 `-u`를 붙인다).

```powershell
cd D:\dt-cloud\dt-ai-assistant
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
```

### 1. 서버 테스트
```powershell
& $py -m unittest discover -s tools -p "test_*.py"
```
`Ran 25 tests ... OK`가 나오면 정상이다(개수는 시험을 추가하면 늘어난다). (`-m unittest test_serve_map_assistant`처럼 모듈 이름만 쓰면 루트에서는 모듈을 찾지 못한다. 반드시 `discover -s tools`를 쓴다.)

### 2. 모델만 단독으로 확인
서버나 지도 없이 모델이 문장을 어떻게 해석하는지만 본다.
```powershell
& $py tools\train_generative_map_assistant.py predict --checkpoint .ai-poc\checkpoints\t05-llm-v3 --text "메디나 빌딩을 보여줘"
```
`"intent": "SHOW_LAYER"`와 `"text": "메디나 빌딩"`이 들어 있는 JSON 한 줄이 나온다. 문장을 바꿔 가며 모델이 어디서 틀리는지 확인해 볼 수 있다.

### 3. AI Assistant 실행 (터미널 2개)

**터미널 A: 추론 서버**
```powershell
& $py tools\serve_map_assistant.py --device auto --auth-url http://localhost:8000/dt-back-auth/api/get/user-context
```
`Map assistant ready at http://127.0.0.1:8012 (cuda, t05-llm-v3, v3)`가 보이면 준비된 것이다. `--auth-url`은 지도 앱이 쓰는 인증 게이트웨이의 `user-context` 주소와 같아야 한다. 종료는 `Ctrl+C`.
기본 모드는 `v3`다. 결합 모드를 쓰려면 위 명령에 `--mode hybrid`를 붙인다. v3로 돌아가려면 서버를 끈 뒤 이 옵션을 빼거나 `--mode v3`로 실행한다.

상태 확인(다른 터미널):
```powershell
Invoke-RestMethod http://127.0.0.1:8012/health
```
`status : ready`가 나오면 정상이다.

**터미널 B: 지도 프론트**
```powershell
cd D:\dt-cloud\KSA-MFA\ksa-platform-front-map
$env:VITE_USE_LOCAL_SDK = "true"
pnpm dev
```
브라우저에서 `http://localhost:5000`에 접속해 로그인한 뒤 **Time Control → AI Assistant**에서 "메디나 빌딩을 보여줘"를 보낸다. 프론트 dev 서버가 `/ksa-msa/map-assistant/interpret` 요청을 `http://127.0.0.1:8012`의 추론 서버로 전달한다. 서버 주소나 포트를 바꿨다면 `$env:MAP_ASSISTANT_URL = "http://127.0.0.1:<포트>"`를 설정한다.

### 선택 실행 — 복합 요청 플래너 (M0)

터미널 A에서 기존 서버를 종료한 뒤, 설치된 로컬 4B 모델로 플래너를 실행한다. 플래너는 `.ai-poc\llama-cpp\b13056-cuda-12.4-x64\llama-server.exe`와 `.ai-poc\llm-gguf\Qwen3.5-4B-Q4_K_M.gguf`가 있어야 한다(둘 다 `.gitignore` 대상이라 저장소에는 없다). 이 모드에서는 `--mode`, `--device`, `--checkpoint`를 쓰지 않는다.

```powershell
& $py tools\serve_map_assistant.py --engine planner --auth-url http://localhost:8000/dt-back-auth/api/get/user-context
```

`Map assistant ready at http://127.0.0.1:8012 (planner)`가 보이면 준비된 것이다. 모델을 올리느라 시작에 수십 초 걸릴 수 있다.

**서버 코드를 수정하면 반드시 재시작한다.** 서버는 시작할 때 코드를 한 번만 읽는다. 옛 서버가 포트 8012를 계속 잡고 있으면(Windows는 같은 포트에 둘이 붙을 수 있다) 새 서버를 띄워도 요청이 옛 서버로 가서 옛 동작이 나온다. 재시작 전에 확인한다.

```powershell
Get-NetTCPConnection -LocalPort 8012 -State Listen -ErrorAction SilentlyContinue | Select-Object OwningProcess
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Select-Object ProcessId, CreationDate, CommandLine
```

서버를 끈 상태에서는 아무것도 출력되지 않는 것이 정상이다. 새 서버를 띄운 뒤에는 `serve_map_assistant.py`를 실행하는 프로세스가 하나(부모와 자식 쌍)만 보여야 한다. 더 오래된 프로세스가 보이면 종료하고(`Stop-Process -Id <번호>`) 다시 띄운다.

터미널 B에서 로컬 SDK와 플래너 옵션을 켜고 지도 앱을 다시 실행한다.

```powershell
cd D:\dt-cloud\KSA-MFA\ksa-platform-front-map
$env:VITE_USE_LOCAL_SDK = "true"
$env:VITE_MAP_ASSISTANT_PLANNER = "true"
pnpm dev
```

**Time Control → AI Assistant**에서 “타이프 정사영상을 켜고 도로망은 꺼 줘”처럼 현재 레이어 목록에 있는 대상으로 확인한다. 두 단계 이상이면 미리보기에 나온 대상과 동작을 확인한 뒤 실행한다. 레이어 이름은 로그인한 사용자의 카탈로그에 있는 것만 통한다(예: “메디나 빌딩 보여줘”는 `Madinah Buildings`).

| 지도 기능 | 입력 예시 |
| --- | --- |
| 카메라·보기 | “한 단계 확대해 줘”, “2D로 바꾸고 한 단계 축소해 줘” |
| 장소 검색 | “메디나를 찾아서 이동해 줘”. 위치 검색 결과가 여러 개면 먼저 하나를 고른다. |
| 레이어·분할 보기 | “타이프 정사영상의 불투명도를 40%로 바꿔 줘”, “분할 화면 비교를 켜 줘”. 불투명도는 현재 표시 중인 영상 레이어에 적용된다. |
| 시간·그림자 | “지도의 시간을 오후 3시 30분으로 맞추고 그림자를 켜 줘”. 시각은 리야드 기준이다. |
| 지도 도구 | “거리 측정 도구를 열어 줘”, “그리기 도구를 열어 줘”, “스크린샷 설정을 열어 줘”. 점 지정·그리기·다운로드는 열린 도구에서 진행한다. |
| Terrain 분석 | “토공량 분석 열고 기준고 120으로 설정해줘”. 영역은 지도에서 직접 지정한 뒤 “분석 실행해줘”. 영역이 없으면 “영역을 먼저 지정해 주세요” 안내가 나온다. |
| Sunlight 분석 | “일조 분석 열고 내일 10시부터 15시, 격자 5로 설정해줘”. 영역을 그린 뒤 “분석 실행해줘”. |
| Visibility 분석 | “가시권 분석 열고 가시거리 300미터, 수평각 90도로 맞춰줘”, “스카이라인 분석 열고 높이 50미터로 설정해줘”. 관측점은 지도에서 직접 지정한다. |

서비스 문장은 지도 앱이 보내는 서비스 목록에 해당 분석 메뉴가 있어야 통한다. 서비스 이름은 카탈로그 기준이라 화면에서는 `Shadow Analysis`(Sunlight 메뉴)처럼 영어 이름으로 열릴 수 있다. 영역·관측점 지정은 사람이 하고, 어시스턴트는 입력값 설정과 실행만 한다.

기본 방식으로 돌아가려면 서버를 `--engine v3`로 재시작하고, 지도 앱을 띄운 PowerShell에서 `$env:VITE_MAP_ASSISTANT_PLANNER = "false"`로 설정한 뒤 `pnpm dev`를 다시 실행한다.

### 4. 자주 만나는 오류
| 증상 | 원인과 해결 |
| --- | --- |
| `bash: syntax error near unexpected token '&'` | Git Bash에서 PowerShell 명령(`& $py ...`)을 실행했다. PowerShell을 쓰거나 위 안내대로 Bash 형태(`./.ai-poc/llm-venv/Scripts/python.exe ...`)로 바꾼다. |
| `파이프라인 요소의 '&' 뒤에 있는 식이 잘못된 개체를 생성했습니다` | `$py`가 비어 있다. 새 터미널에서 `$py = ".\.ai-poc\llm-venv\Scripts\python.exe"`를 먼저 실행하지 않았다. |
| `.ai-poc\...` 경로를 찾을 수 없다 | 현재 폴더가 프로젝트 루트가 아니다. 위 두 줄(`cd`, `$py`)을 먼저 실행한다. |
| 채팅창에 "서버에 연결할 수 없다" 류의 오류 | 추론 서버가 꺼져 있다. `/health`를 확인하고 터미널 A를 다시 실행한다. |
| 채팅창에 "요청을 처리하지 못했습니다. 같은 요청을 다시 보내 주세요" | 서버가 응답은 했지만 거절했다는 뜻이다(연결 실패는 위 "연결할 수 없다" 문구). 브라우저 F12 → Network → `plan` 요청의 Status와 Response를 본다. `401 unauthorized`는 로그인 또는 `--auth-url`, `400 invalid_input`은 **옛 서버가 8012를 잡고 있는 경우**가 가장 흔하다(위 "서버 코드를 수정하면 반드시 재시작한다" 참고). |
| 로그인했는데 `unauthorized` | 서버는 로그인 세션 쿠키(`JWT-TOKEN`)를 인증 게이트웨이로 검증한다. `--auth-url`이 지도 앱이 쓰는 게이트웨이와 같은지, 게이트웨이가 떠 있는지 확인한다. |
| `busy` (503) | 추론은 한 번에 1건만 처리한다(현재 설계). 잠시 후 다시 보낸다. |
| CUDA 관련 오류, GPU를 못 찾는다 | `--device cpu`를 붙여 실행한다. 느려지고 8초 생성 제한에 걸릴 수 있다. |
| 포트 8012가 이미 사용 중 | `--port 8013`으로 서버를 띄우고 `$env:MAP_ASSISTANT_URL`을 맞춘다. |

### 5. 이 문서에서 직접 확인한 것과 하지 않은 것
- 확인함(2026-12-10): 서버 테스트 25개 통과, 플래너 서버(`--engine planner`)가 8012에서 `/health` `ready`로 응답, 인증 없는 `/plan` 호출이 401, 지도 앱 dev 서버(5000)의 `/ksa-msa/map-assistant/plan` 프록시가 같은 서버로 전달됨. 가짜 인증을 붙인 임시 서버에서 실제 카탈로그로 `/plan`이 200과 올바른 계획을 반환함. 과거 `predict` 명령의 JSON 출력과 v3 서버의 CUDA 기동도 확인했다.
- 확인하지 않음: 로그인 상태의 브라우저에서 계획 미리보기·실행이 화면에 반영되는지(영역·관측점 지정 후 분석 실행 포함), v3 서버를 이번에 다시 띄우는 것. 인증 게이트웨이(`localhost:8000`)가 로컬에서 떠 있어야 해서 문서 작성 중에는 시험하지 못했다.
- 재학습(`train`)과 `tools\map_assistant_data.py`의 `split`/`baseline`은 `data\` 파일을 만들거나 바꿀 수 있으니 계획서(E-02) 승인 전에는 실행하지 않는다. 학습이 필요하면 출력 폴더를 새 이름으로 지정한다.

## 이름 규칙
| 대상 | 이름 |
| --- | --- |
| 이 프로젝트(학습·평가·문서) | `dt-ai-assistant` |
| 배포가 결정될 경우의 서빙 서비스(현재 계획 없음) | 소스 `ksa-platform-back-assistant`, 배포 `dt-back-assistant` |
| 화면 메뉴 | AI Assistant |

코드 안의 `map-assistant-*` 파일명과 API 경로 `/ksa-msa/map-assistant/interpret`는 지도 기능 전용이라 그대로 둔다.
