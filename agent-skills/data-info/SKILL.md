---
name: data-info
description: DB 스키마와 시멘틱 정의를 설명하고 허용된 공원 통계 조회를 안내한다.
---

# data-info

기존 `/plan` 흐름의 `schema` 경로를 이 Skill 이 소유한다. 동작은 기존 코드(`app/agent/`)가 그대로 수행하고, 이 문서는 범위와 허용 Tool 을 선언한다.

- 허용 Tool: `manifest.json` 의 `allowedTools`/`allowedKinds` 와 등록된 Tool 의 교집합.
- 사용자 문장·모델 출력은 로그에 남기지 않는다(D6).
