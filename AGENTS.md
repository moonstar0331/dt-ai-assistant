# AGENTS.md — dt-ai-assistant (Codex·Claude 공용 작업 지침)

`D:\dt-cloud\dt-ai-assistant`는 지도 AI Assistant의 PoC·고도화 작업 디렉터리다. 처음이면 [README.md](README.md)부터 본다. Codex와 Claude Code가 **같은 파일을 읽고 같은 규칙으로** 이어서 작업한다. 세션이 바뀌면 대화 내용은 사라지므로 **[SESSION.md](SESSION.md)가 유일한 공유 기억**이다.

## 시작할 때 (필수)
1. [SESSION.md](SESSION.md)의 "현재 상태", "열린 과제", 마지막 로그 3개를 읽는다.
2. 개념이 낯설면 [docs/guide-llm-beginners.md](docs/guide-llm-beginners.md)를 본다.
3. 작업 범위는 `dt-ai-assistant/`와 PoC가 쓰는 프론트 폴더(`KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/`)로 한정한다.

## 작업 전 계획서 (필수)
`docs/plans.md`에 해당 task의 계획서(`E-nn`)가 있고 **사용자가 승인했는지** 확인한다. 없으면 계획서부터 쓰고 승인을 기다린다. 계획서 범위 밖의 일은 하지 않으며, 범위가 바뀌면 계획서를 먼저 고친다. 인덱스와 템플릿은 [작업 계획서](docs/plans.md)에 있다.

## 끝낼 때 (필수)
SESSION.md "작업 로그"에 항목을 **맨 위에** 추가한다. 형식은 그 파일 상단 템플릿을 따른다. 바꾼 파일, 실행한 검증과 결과, 다음에 할 일, 결정이 필요한 것을 적는다. 실행하지 않은 검증을 한 것처럼 쓰지 않는다.
코드를 수정한 작업의 완료 보고에는 변경된 저장소별로 한국어 커밋 메시지를 제안한다.

## 절대 규칙 (프로젝트·사용자 규칙과 동일)
- **git commit / push 금지.** 커밋 메시지를 한국어로 제안만 한다. 실행은 사용자 승인 후에만.
- **비밀 정보 금지.** `.env*`, `application.yaml`, 토큰, 키, 쿠키 값은 읽지도 출력하지도 않는다. 환경변수 이름만 쓴다. 필요하면 멈추고 묻는다.
- **대화와 문서는 한국어.** 코드 주석은 영어.
- **최종 평가셋(`data/archive/v1/test.jsonl`)을 학습·보강·프롬프트 조정에 쓰지 않는다.** 오류 분석은 `validation.jsonl`에서만 한다. T13 실행은 사용자가 지시했을 때 1회.
- **서버에 명령 문장·해석 결과를 저장하지 않는다(D6).** 로그에는 문장이 없는 지표만 남긴다.
- **운영 배포는 범위 밖이다(로컬 PC 전용 PoC).** 서비스화, 게이트웨이 연결, Helm, 원격 서버 구성 작업은 하지 않는다.
- **기존 데이터·체크포인트를 덮어쓰지 않는다.** 새 파일이나 새 폴더에 저장한다.
- 아래는 **결정 대기 사항**이라 먼저 선택지와 장단점을 SESSION.md에 적고 멈춘다: 새 서비스·배포 구조, 의존성 추가, 외부 API 계약 변경, 모델 교체, 데이터 모델 변경.
- 요청 범위 밖 코드는 고치지 않는다. 눈에 띄는 문제는 SESSION.md "발견 사항"에 적기만 한다.
- 단위 테스트 파일을 먼저 새로 만들지 않는다(승인 후). 기존 `tests/test_serve_map_assistant.py`는 실행해도 된다.
- 프로젝트 루트 `CLAUDE.md`는 수정하지 않는다.

## 실행 환경
- Python: `.ai-poc\llm-venv\Scripts\python.exe` (프로젝트 루트 기준. 모델·가상환경은 프로젝트 안 `.ai-poc`에 있고 `.gitignore`로 원격에서 제외된다. 커밋하지 않는다. 가상환경은 `python -m pip`로 쓴다)
- 지도 서버 실행 모델은 `.ai-poc/llm-gguf/Qwen3.5-4B-Q4_K_M.gguf`이고 지도 앱은 `/plan`을 호출한다. 서버 실행과 필요한 llama.cpp 파일은 README를 따른다.
- 초기 v3 평가 재현에는 `.ai-poc/pretrained/qwen3-0.6b`와 `.ai-poc/checkpoints/t05-llm-v3`를 사용한다. 체크포인트의 `adapter_config.json`에 옛 경로가 남아 있지만 평가 코드는 `--base`를 직접 지정한다. 체크포인트 파일은 수정하지 않는다.
- 서버 테스트(프로젝트 루트에서): `& $py -m unittest discover -s tests -p "test_*.py"` (`$py = ".\.ai-poc\llm-venv\Scripts\python.exe"`). 전체 실행 명령은 [README.md](README.md#실행-명령-powershell)
- 학습 CLI: `tools/train_generative_map_assistant.py` 의 `example` / `train` / `predict` / `compare` (`--help` 참고)
- 프론트: `KSA-MFA/ksa-platform-front-map`에서 `VITE_USE_LOCAL_SDK=true pnpm dev`, 변경 후 `pnpm lint`, `pnpm build`

## 역할 분담 (기본값, SESSION.md에서 바꿀 수 있음)
| 담당 | 맡길 일 |
| --- | --- |
| Claude Code | 설계·검토, 문서, 프론트 연동, 결정 사항 정리 |
| Codex | 학습·평가 스크립트 작업, 데이터 분석, 반복 실험, 서버 코드 |
| 사람 | 결정, 승인, T13 실행 지시, 커밋 |

같은 파일을 동시에 고치지 않도록 **작업 시작 시 SESSION.md "진행 중"에 파일 경로를 적고**, 끝나면 지운다.

## 파일 안내
- 현재 실행·구조: `README.md`, `docs/map-assistant-architecture.html` / 개념: `docs/guide-llm-beginners.md` / 초기 모델 결과: `docs/poc-result.md`
- 데이터: `data/README.md` / 코드와 검사: `tools/README.md` / 카드 작성: `knowledge/README.md` / 기능 정의: `registry/SCHEMA.md`
- 계획서: `docs/plans.md` / 완료된 기능 조사와 전환 계획: `docs/history/` / 초기 기록: `docs/archive.md`(수정 금지)
