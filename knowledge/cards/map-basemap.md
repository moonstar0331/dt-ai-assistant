---
{
  "id": "map-basemap",
  "kind": "map",
  "title": {
    "ko": "배경 지도 선택",
    "en": "Basemap Selection"
  },
  "service": null,
  "related_tools": [
    "basemap.select"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantCommands.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/layer/initializeBasemaps.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

지도 바탕에 표시되는 배경 지도를 바꾼다.

### 언제 쓰나

같은 위치를 다른 배경 지도 위에서 살펴볼 때 쓴다.

### 사용 순서

사용 가능한 배경 지도 중 원하는 이름을 지정한다.

### 입력과 제한

선택 가능한 배경 지도 목록에서 고른다.

<!-- generated:start facts -->
- **배경 지도 선택** (`basemap.select`)
  - 입력 · `basemap` (필수, 목록 선택 · 사용 가능한 배경 지도)
  - 사전 조건 · 레지스트리에 명시된 조건 없음.
<!-- generated:end facts -->

### 결과 읽기

선택한 배경이 지도에 적용됐는지 화면에서 확인한다.

### 한계

같은 배경 지도가 이미 선택돼 있으면 현재 선택을 유지한다.

### 이렇게 물어볼 수 있다

- 배경 지도를 바꾸려면 어떻게 해?
- 다른 배경 지도를 보려면?
- 이미 고른 배경을 또 선택하면 어떻게 돼?

## English

### What it shows

Changes the basemap displayed underneath other map content.

### When to use it

Use it to inspect the same location against a different basemap.

### How to use it

Name the basemap you want from the available choices.

### Inputs and limits

Choose from the available basemap list.

<!-- generated:start facts -->
- **Select base map** (`basemap.select`)
  - Inputs · `basemap` (required, catalog choice · available basemaps)
  - Prerequisites · None listed in the registry.
<!-- generated:end facts -->

### Reading the result

Verify that the selected basemap is displayed.

### Limitations

Selecting the current basemap keeps it in place.

### Questions you can ask

- How do I change the basemap?
- How do I view another basemap?
- What happens if I select the current basemap again?
