---
{
  "id": "map-view",
  "kind": "map",
  "title": {
    "ko": "지도 확대·축소와 보기 전환",
    "en": "Map Zoom and View Mode"
  },
  "service": null,
  "related_tools": [
    "map.zoomIn",
    "map.zoomOut",
    "map.setView"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/RightNavCtrl/RightNavCtrl.tsx"
  ]
}
---

## 한국어

### 무엇을 알려 주나

현재 지도를 확대하거나 축소하고, 평면 보기와 입체 보기를 전환한다.

### 언제 쓰나

특정 위치를 가까이 보거나 주변을 넓게 살펴볼 때 쓴다.

### 사용 순서

지도를 확대하거나 축소해 달라고 하거나 원하는 보기 방식을 지정한다.

### 입력과 제한

지도가 준비되고 지도 조작 도구를 사용할 수 있어야 한다.

<!-- generated:start facts -->
- **지도 한 단계 확대** (`map.zoomIn`)
  - 입력 · 없음
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
- **지도 한 단계 축소** (`map.zoomOut`)
  - 입력 · 없음
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
- **지도 2D·3D 보기 전환** (`map.setView`)
  - 입력 · `mode` (필수, 허용값 · `2D`, `3D`)
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

화면에서 보이는 범위 또는 보기 방식이 바뀌었는지 확인한다.

### 한계

장소로 이동하려면 보기 변경과 별도로 장소 또는 레이어 이동을 요청한다.

### 이렇게 물어볼 수 있다

- 지도를 더 가까이 보려면?
- 주변을 넓게 보이게 할 수 있어?
- 평면 보기와 입체 보기는 어떻게 전환해?

## English

### What it shows

Zooms the current map in or out and switches between flat and three-dimensional views.

### When to use it

Use it to inspect a location more closely or see a wider area.

### How to use it

Ask to zoom in or out, or name the view mode you want.

### Inputs and limits

The map and its controls must be available.

<!-- generated:start facts -->
- **Zoom in one step** (`map.zoomIn`)
  - Inputs · none
  - Prerequisites · The current map must be available.
- **Zoom out one step** (`map.zoomOut`)
  - Inputs · none
  - Prerequisites · The current map must be available.
- **Switch the map between 2D and 3D views** (`map.setView`)
  - Inputs · `mode` (required, allowed values · `2D`, `3D`)
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Look for a change in the visible area or the view mode.

### Limitations

To move to a location, use a place or layer navigation request.

### Questions you can ask

- How do I zoom closer on the map?
- How do I see more of the surrounding area?
- How do I switch between flat and three-dimensional views?
