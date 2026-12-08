# 기능 레지스트리 스키마 (v1)

플랫폼에서 챗봇이 호출할 수 있는 **사용자 동작**의 목록이다. 정본은 `features.json` 한 파일이고, 서버·실험 코드는 접근 인터페이스(`registry/registry.py`의 `Registry.load()`/`search()`)로만 읽는다. 저장소를 DB로 옮겨도 인터페이스는 그대로 두는 것이 목표다(결정 D4-B).

## 파일 구조
```json
{
  "version": 1,
  "description": "...",
  "features": [ { ...기능... } ]
}
```

## 기능 필드
| 필드 | 필수 | 설명 |
| --- | --- | --- |
| `id` | 필수 | `영역.동작` 형식의 유일한 식별자(예: `service.open`). 소문자와 점, camelCase만 |
| `status` | 필수 | `discovered`(소스에서 발견) → `wired`(앱 쪽 실행 경로가 연결됨) → `verified`(자동 시험으로 확인됨). 확인하지 못한 항목은 `discovered`로 둔다 |
| `title` | 필수 | `{ko, en, ar}` 사용자에게 보이는 기능 이름 |
| `aliases` | 필수 | `{ko, en, ar}` 각 언어의 호출 표현 목록(3언어 모두 비어 있으면 안 된다. 아랍어는 번역기 기반이면 `arabicReviewed: false`) |
| `arabicReviewed` | 필수 | 아랍어 별칭을 원어민이 검수했는지(현재 모두 `false`) |
| `intent` | 선택 | 기존 단일 명령 의도(`SHOW_LAYER` 등)에 대응하면 그 이름 |
| `input` | 필수 | 입력 인자 목록. 각 항목 `{name, type, required, description}`, `type`은 `string`, `catalogKey`, `enum` 중 하나 |
| `result` | 필수 | 앱이 돌려주는 결과 상태 이름 목록(앱 코드의 실제 상태 문자열) |
| `preconditions` | 필수 | 실행 전에 만족해야 하는 조건 설명 목록(문장). 비어 있을 수 있다 |
| `handler` | 필수 | 앱 안의 실제 실행 경로: `{repo, ref, path, symbol, note}`. 검사 스크립트가 `git show <ref>:<path>`로 파일이 있고 `symbol`이 들어 있는지 확인한다 |
| `sources` | 필수 | 근거 소스 목록 `{repo, ref, path, symbol?}`. 읽기만 한 파일 |
| `safety` | 필수 | `readOnly`(서버 데이터를 바꾸지 않음) 또는 `mutating`. **`mutating`은 P4 범위에서 등록하지 않는다** |
| `notes` | 선택 | 알려진 한계, 미연결 사항 |

## 상태 정의
- `discovered`: 소스에서 호출 경로를 찾았지만 끝까지 연결되지 않았거나 확인하지 못했다.
- `wired`: 앱 코드에서 명령이 핸들러까지 이어짐을 읽어서 확인했다(자동 시험은 아직 없음).
- `verified`: 자동 시험(Node 시나리오 등)이 통과했다. E-20 이후에만 부여한다.

## 규칙
1. `id`와 `title.ko`는 중복 불가. 별칭은 서로 다른 기능에서 중복되지 않게 한다(중복되면 검색이 모호해진다).
2. `mutating` 기능은 등록하지 않는다(설계서 W4-5).
3. 별칭은 레이어·서비스 이름 같은 **카탈로그 이름이 아니라** 기능을 가리키는 말이다(예: "서비스 열기", "공원만 보여줘"). 카탈로그 이름은 실행 시점에 사용자 권한에 따라 조회한다.
4. `handler.ref`는 읽은 시점의 브랜치 또는 커밋을 적는다(지도 앱의 챗봇 코드는 `feature/ai-poc` 브랜치에만 있다).
5. 민감 정보(키, 토큰, 접속 정보)를 어떤 필드에도 넣지 않는다.
