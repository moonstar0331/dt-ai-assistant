---
name: map-control
description: 지도 조작 요청을 정해진 지도 단계(plan)로 바꾼다.
---

# map-control

기존 `/plan` 흐름의 `plan` 경로를 이 Skill 이 소유한다. 동작은 기존 코드(`app/agent/`)가 그대로 수행하고, 이 문서는 범위와 허용 Tool 을 선언한다.

- 허용 Tool: `manifest.json` 의 `allowedTools`/`allowedKinds` 와 등록된 Tool 의 교집합.
- 사용자 문장·모델 출력은 로그에 남기지 않는다(D6).
