# SESSION.md — 공유 작업 기록

세션이 바뀌어도 이어서 일하기 위한 기억이다. 규칙은 [AGENTS.md](AGENTS.md)에 있다. **지금 필요한 것만 남긴다.** 로그는 최근 10개까지 두고, 오래된 것은 지운다(Git 이력에서 볼 수 있다).

## 현재 상태 (2026-12-30)

- **구현된 것.** 지도 명령, 사용법 답변, DB 설명, 공원 통계, 시설 유형별·지자체별 집계, "그중 학교만 표시" 후속 질문, 공원 주변 영역 표시, 관리 화면. [기능 목록](README.md#주요-기능)
- **검증 상태.** 서버 테스트 90개와 정의 검사는 통과한다. `/agent/run`과 `/agent/ack`는 구현 당시 가짜 자산 서버로 확인했을 뿐 자동 테스트가 없다. 브라우저 확인은 R-2, R-3, R-4만 보고됐다.
- **지도 앱.** `KSA-MFA/ksa-platform-front-map`의 `feature/ai-poc` 브랜치다. 2026-12-30에 `develop`을 병합했다(`503a2e1`). AI 기능은 `map-sdk` `1.3.20-ai-poc.0`에 있고 아직 게시하지 않아 `VITE_USE_LOCAL_SDK=true`로 실행해야 보인다.

## 진행 중

없음.

## 다음 할 일

1. **로드맵 단계 1(기준선 고정) 승인 여부 결정.** [내용](docs/roadmap.md#단계-1-기준선-고정)
2. 서버를 다시 띄워 공원 질문 R-3, R-4를 재확인한다. AST DDL의 테이블 이름이 바뀌어 결과가 달라질 수 있다. [배경](docs/roadmap.md#ast-스키마-상태)
3. [브라우저 확인 가이드](docs/browser-check-guide.md)의 나머지 항목을 확인한다.

## 확인하지 못한 것

- 실제 계정에서 Assistant의 집계 숫자와 자산 화면 숫자가 같은지
- 지자체별 집계에 쓰는 `municipality1`, `municipality2`가 각각 어떤 이름인지
- 공원 주변 영역 폴리곤이 지형과 3D 위에 제대로 붙는지, 버퍼의 업무상 의미가 도보 이용권인지
- 서비스 패널 닫기의 브라우저 동작과 아랍어 문구
- `/agent/*` 관련 코드 전체의 코드 리뷰

## 발견 사항 (고치지 않고 기록만)

- `map-control` Skill은 `allowedKinds: ["ui"]`로 UI 도구 전체를 허용하므로 서버 전용인 `map.showGeoJson`도 허용 목록에 들어간다. 플래너가 기능 목록에 없는 도구를 거르므로 지금 실행되지는 않는다. 단계 2에서 함께 볼 후보다.
- 프런트 `assistantTargets.ts`의 도시·위성영상 별칭이 코드에 고정되어 있다.
- `D:\dt-cloud\.ai-pocenv`는 쓰지 않는 옛 가상환경이다. 필요 없으면 사용자가 지운다.
- 초기 v3 체크포인트의 `adapter_config.json`에 옛 경로가 남아 있다. 재현 도구가 `--base`를 직접 지정하므로 영향은 없다.

## 작업 로그 (최신이 위)

### 2026-12-30 · Claude · 문서를 현재 기준으로 정리
- 한 일: 끝난 작업 기록과 낡은 설계 문서를 지우고 학습 가이드, 구조와 설계 이유, 로드맵, 기준선으로 다시 썼다. AGENTS.md에 "공부와 사업을 함께 하는 프로젝트" 원칙을 넣었다.
- 바꾼 파일: `AGENTS.md`, `SESSION.md`, `README.md`, `docs/`, `knowledge/README.md`, `tools/README.md`, `evaluation/README.md`, `data/README.md`, `data/MANIFEST.md`, `app/retrieval/schema_retrieval.py`(주석만).
- 검증: `unittest` 90개 통과. 레지스트리·지식 카드·업무 정의·잠긴 평가셋 해시 검사 통과. Markdown 59개의 로컬 링크와 앵커 177개 이상 없음. 학습 가이드의 모델 불필요 실습 명령을 PowerShell에서 실행했다. 모델 서버, 실제 계정, 브라우저는 실행하지 않았다.
- 다음에 할 일: 위 "다음 할 일".
- 결정 필요: 로드맵 단계 1 착수.

## 로그 양식

```markdown
### YYYY-MM-DD · Claude | Codex · 한 줄 제목
- 한 일:
- 바꾼 파일:
- 검증(실행한 것만): 명령 → 결과
- 다음에 할 일:
- 결정 필요:
```
