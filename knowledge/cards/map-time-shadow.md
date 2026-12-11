---
{
  "id": "map-time-shadow",
  "kind": "map",
  "title": {
    "ko": "지도 시각과 그림자",
    "en": "Map Time and Shadows"
  },
  "service": null,
  "related_tools": [
    "map.setTime",
    "map.setShadows"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/TimeControl.tsx",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/TimeControl.utils.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

지도 장면의 시각을 리야드 현지 기준으로 바꾸고 그림자 표시를 켜거나 끈다.

### 언제 쓰나

같은 장면에서 시간에 따라 달라지는 그림자 모습을 볼 때 쓴다.

### 사용 순서

시간 컨트롤에서 시각을 정하고 그림자를 전환하거나 채팅으로 해당 동작을 요청한다.

### 입력과 제한

지도가 준비돼 있어야 한다.

<!-- generated:start facts -->
- **지도 시각 설정** (`map.setTime`)
  - 입력 · `time` (필수, 시각 · HH:mm, 리야드 현지 시각)
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
- **지도 그림자 설정** (`map.setShadows`)
  - 입력 · `enabled` (필수, 허용값 · `true`, `false`)
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

시각 표시와 현재 장면의 그림자를 함께 확인한다.

### 한계

지도 시각은 현재 장면 표시를 바꾼다. 영역을 정해 기간별 결과를 보려면 일조 분석 패널을 사용한다.

### 이렇게 물어볼 수 있다

- 리야드 시각으로 지도 시간을 바꾸는 법은?
- 건물 그림자를 보려면 어떻게 해?
- 지도 그림자 설정과 일조 분석은 어떻게 달라?

## English

### What it shows

Changes the scene time in Riyadh local time and turns map shadows on or off.

### When to use it

Use it to look at shadows in the same scene at different times.

### How to use it

Set the time and toggle shadows in the time controls, or ask for those actions in chat.

### Inputs and limits

The map must be available.

<!-- generated:start facts -->
- **Set map time in Riyadh (UTC+3)** (`map.setTime`)
  - Inputs · `time` (required, time · HH:mm, Riyadh local time)
  - Prerequisites · The current map must be available.
- **Enable or disable map shadows** (`map.setShadows`)
  - Inputs · `enabled` (required, allowed values · `true`, `false`)
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Check the time displayed in the controls and the shadows in the scene.

### Limitations

Map time changes the current scene. Use Sunlight Analysis to inspect results for an area over a time range.

### Questions you can ask

- How do I change the map to a Riyadh time?
- How can I see building shadows?
- How do map shadows differ from Sunlight Analysis?
