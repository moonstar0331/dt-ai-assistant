---
name: platform-guide
description: 승인된 지식 카드로 플랫폼 사용법을 인용과 함께 답하고, 외부 API 요청은 지원하지 않음을 안내한다.
---

# platform-guide

기존 `/plan` 흐름의 `knowledge, api_notice` 경로를 이 Skill 이 소유한다. 동작은 기존 코드(`app/agent/`)가 그대로 수행하고, 이 문서는 범위와 허용 Tool 을 선언한다.

- 허용 Tool: `manifest.json` 의 `allowedTools`/`allowedKinds` 와 등록된 Tool 의 교집합.
- 사용자 문장·모델 출력은 로그에 남기지 않는다(D6).
