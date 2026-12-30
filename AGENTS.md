# AGENTS.md — dt-ai-assistant 작업 지침

Codex와 Claude Code가 같은 규칙으로 이어서 작업하기 위한 문서다. 세션이 바뀌면 대화는 사라지므로 [SESSION.md](SESSION.md)가 공유 기억이다.

## 이 프로젝트의 목적 (항상 기억할 것)

이 프로젝트는 **공부와 사업을 함께 하는 프로젝트**다. 사용자는 **AI Platform Engineer / AI Backend Engineer**로 커리어를 쌓고 있다. 동작하는 결과물만큼 사용자가 이해하고 설명할 수 있게 되는 것이 중요하다.

- **문서는 이 직무를 처음 준비하는 사람이 읽는다고 생각하고 쓴다.** 용어는 처음 나올 때 풀어 쓰고, 무엇인지·왜 필요한지·코드 어디에 있는지를 함께 적는다.
- **작업을 제안할 때** 어떤 직무 역량과 이어지는지, 다른 방법은 무엇이고 왜 고르지 않았는지 설명한다.
- **작업을 마칠 때** 새로 나온 개념을 [학습 가이드](docs/learning-guide.md)에 반영한다. 직접 해 볼 수 있는 명령이나 확인 질문을 하나 이상 남긴다.
- **끝을 정하지 않고 계속 발전시킨다.** "여기까지가 완성"이라는 구분을 두지 않는다. [로드맵](docs/roadmap.md)의 작은 단계를 하나씩 끝내고 다음을 고른다.
- **과장하지 않는다.** 해 본 것과 아직 안 해 본 것, 확인한 것과 추정한 것을 구분한다. 이 문서들은 이력서와 면접의 근거가 된다.

## 시작할 때

1. [SESSION.md](SESSION.md)의 현재 상태, 다음 할 일, 최근 로그를 읽는다.
2. 할 일이 [로드맵](docs/roadmap.md)에 있고 **사용자가 승인했는지** 확인한다. 없으면 로드맵의 양식으로 계획을 먼저 쓰고 승인을 기다린다. 범위가 바뀌면 계획을 먼저 고친다.
3. 작업 범위는 이 저장소와 지도 앱의 `KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/`다. 연동 대상 앱은 자산 분석(`asset-analysis/`)과 BVD(`dt-partner-front/ksa-platform-front-bvd`, `dt-partner-back/ksa-platform-back-bvd`)이며, 이 저장소들은 읽기만 한다. 그 밖의 파일은 계획에 적고 승인받는다.

## 끝낼 때

1. SESSION.md의 현재 상태를 고치고 로그를 맨 위에 추가한다. 실행하지 않은 검증을 한 것처럼 쓰지 않는다.
2. 끝난 계획은 로드맵에서 지운다. 남길 결정은 [구조와 설계 이유](docs/architecture.md)로 옮긴다. 완료 기록을 문서에 쌓지 않는다. 과거 내용은 Git 이력에 있다.
3. 바뀐 저장소별로 한국어 커밋 메시지를 제안한다.

## 절대 규칙

- **git commit과 push는 사용자 승인 후에만** 한다.
- **비밀 정보를 읽거나 출력하지 않는다.** `.env*`, `application.yaml`, 토큰, 키, 쿠키 값이 해당한다. 환경 변수는 이름만 쓴다. 꼭 필요하면 멈추고 묻는다.
- **대화와 문서는 한국어, 코드 주석은 영어**로 쓴다.
- **잠긴 평가셋을 학습·보강·프롬프트 조정에 쓰지 않는다.** `data/archive/v1/test.jsonl`, `evaluation/map-planner/test-p4.jsonl`, `evaluation/legacy-intent/test-*.jsonl`이 해당한다. 오류 분석은 개발용 입력으로만 한다. 평가 실행은 사용자가 지시할 때만 한다.
- **서버에 사용자 문장과 해석 결과를 저장하지 않는다**(코드와 문서에서 D6로 부른다). 로그에는 단계 이름, 시간, 오류 종류만 남긴다. 집계 결과는 메모리에만 잠시 둔다.
- **로컬 PC 전용 PoC다.** 운영 배포, 게이트웨이 연결, Helm, 원격 서버 구성은 하지 않는다. 외부 AI 서비스를 호출하지 않는다.
- **기존 데이터와 체크포인트를 덮어쓰지 않는다.** 새 파일이나 새 폴더에 저장한다.
- **먼저 묻고 멈출 일**: 새 서비스, 의존성 추가, API 계약 변경, 모델 교체, 데이터 모델 변경. 선택지와 장단점을 제시한다.
- 요청 범위 밖의 코드는 고치지 않는다. 발견한 문제는 SESSION.md에 적는다.
- 단위 테스트 파일은 승인 후 새로 만든다. 기존 테스트는 언제든 실행한다.
- 워크스페이스 루트의 `CLAUDE.md`는 수정하지 않는다.

## 검증 명령

```powershell
$py = ".\.ai-poc\llm-venv\Scripts\python.exe"
& $py -m unittest discover -s tests -p "test_*.py"   # 서버 테스트
& $py tools\check_registry.py                          # 지도 기능 정의
& $py tools\build_knowledge_cards.py --check           # 지식 카드
& $py tools\semantic_layer.py                          # 업무 정의와 DDL 대조
& $py tools\validate_p4_set.py verify                  # 잠긴 평가셋 해시
```

서버의 답변이나 실행 흐름을 바꿨다면 [성능 기준선](docs/baseline.md#다시-재는-방법)도 다시 잰다. 로컬 모델이 필요하고 약 2분 걸린다.

프런트를 바꿨다면 `KSA-MFA/ksa-platform-front-map`에서 `pnpm lint`와 `pnpm build`를 실행한다. lint는 이미 오류 300개가 있으므로 새로 늘었는지만 본다. 모델과 가상환경은 `.ai-poc/`에 있고 Git에 올리지 않는다.

## 로컬 화면 확인 환경

리모트 앱(asset, bvd 등)과 함께 확인할 때는 `D:\dt-cloud\local-stack`의 Docker Compose를 쓴다. 입구는 `http://localhost:5100/map`이다. `pnpm dev`(5000)는 `/mfe/...` 주소를 처리하지 못해 리모트가 열리지 않는다. 구성, 실행, 문제 해결은 `D:\dt-cloud\docs\local-stack-guide.md`를 먼저 읽는다.

**고친 내용은 자동으로 반영되지 않는다.** 화면 확인을 요청하기 전에 아래를 실행하고, 무엇을 다시 빌드했는지 알린다.

| 고친 것 | 할 일 |
| --- | --- |
| `dt-ai-assistant` | Assistant(8012) 재시작. 프런트 빌드는 필요 없다 |
| 지도 앱, `map-sdk` | 지도 앱 폴더에서 `$env:VITE_USE_LOCAL_SDK="true"; pnpm build` 후 새로고침 |
| 리모트 앱 | 해당 폴더에서 `pnpm build` 후 새로고침 |
| `back-asset`, `back-bvd` | 해당 폴더에서 `.\gradlew bootJar`, 이어서 `local-stack`에서 `docker compose up -d --build` |
| `front-map.conf` | `local-stack`에서 `docker compose restart front-map` |

- 프런트 컨테이너는 PC의 `dist`를 그대로 보여 주므로 빌드 뒤 컨테이너를 재시작하지 않는다.
- 플랫폼 백엔드(게이트웨이 8000)와 Assistant는 컨테이너가 아니라 PC에서 실행한다. 사용자가 켠 프로세스는 묻지 않고 끄지 않는다.
- BVD 컨테이너는 `building-violation-detection/partner-{front,back}-bvd`를 쓴다. 옛 폴더 `dt-partner-front/ksa-platform-front-bvd`를 고치면 화면에 나오지 않는다.
- Assistant의 앱 API 주소는 `MAP_ASSISTANT_PLATFORM_URL=http://127.0.0.1:5100` 하나로 설정한다. 앱별 경로는 `registry/apps/`에 있다. 백엔드는 컨테이너 안에만 있어 `localhost:9090`으로는 접속할 수 없다.
- 이 구성은 로컬 확인 전용이다. minikube로 바꾸거나 배포용으로 넓히지 않는다.

## 문서 안내

| 알고 싶은 것 | 문서 |
| --- | --- |
| 실행 방법, 기능, API | [README.md](README.md) |
| 개념과 학습 순서 | [docs/learning-guide.md](docs/learning-guide.md) |
| 요청 흐름과 설계 이유 | [docs/architecture.md](docs/architecture.md) |
| 앞으로 할 일과 계획 양식 | [docs/roadmap.md](docs/roadmap.md) |
| 성능 비교 기준 | [docs/baseline.md](docs/baseline.md) |
| 리모트 앱까지 함께 띄우는 방법 | `D:\dt-cloud\docs\local-stack-guide.md` (저장소 밖) |
| 화면에서 직접 확인할 항목 | [docs/browser-check-guide.md](docs/browser-check-guide.md) |
| 지식 카드·업무 정의 작성 | [knowledge/README.md](knowledge/README.md) |
| 평가 자료, 도구, 초기 학습 자료 | [evaluation/](evaluation/README.md) · [tools/](tools/README.md) · [data/](data/README.md) |

두 에이전트가 동시에 작업할 때는 SESSION.md의 "진행 중"에 파일 경로를 적고, 끝나면 지운다.
