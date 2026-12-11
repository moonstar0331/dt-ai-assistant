---
{
  "id": "map-layers",
  "kind": "map",
  "title": {
    "ko": "레이어 표시와 이동",
    "en": "Map Layers"
  },
  "service": null,
  "related_tools": [
    "layer.show",
    "layer.hide",
    "layer.flyTo",
    "layer.setOpacity"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantCommands.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

사용 가능한 레이어를 보이거나 숨기고, 레이어의 위치로 이동할 수 있다. 켜진 영상 레이어의 불투명도도 바꿀 수 있다.

### 언제 쓰나

배경 위에 어떤 지도 자료를 볼지 정할 때 쓴다.

### 사용 순서

레이어 이름을 말하고 표시·숨김·이동 중 원하는 동작을 요청한다. 영상의 불투명도는 켠 상태에서 조정한다.

### 입력과 제한

이동에는 레이어 위치 정보가 필요하다. 불투명도 변경은 표시 중인 영상 레이어에 적용된다.

<!-- generated:start facts -->
- **레이어 표시** (`layer.show`)
  - 입력 · `layer` (필수, 목록 선택 · 사용 가능한 레이어)
  - 사전 조건 · 사용 가능한 레이어 목록에 대상이 있어야 한다.
- **레이어 숨김** (`layer.hide`)
  - 입력 · `layer` (필수, 목록 선택 · 사용 가능한 레이어)
  - 사전 조건 · 사용 가능한 레이어 목록에 대상이 있어야 한다.
- **레이어 위치로 이동** (`layer.flyTo`)
  - 입력 · `layer` (필수, 목록 선택 · 사용 가능한 레이어)
  - 사전 조건 · 레이어에 위치 정보가 있어야 한다.
- **영상 레이어 불투명도 설정** (`layer.setOpacity`)
  - 입력 · `layer` (필수, 목록 선택 · 사용 가능한 레이어) / `percent` (필수, 숫자 · 0~100%)
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

지도의 표시 상태 또는 카메라 이동을 확인한다. 표시할 때 위치 정보가 있으면 카메라도 이동할 수 있다.

### 한계

폴더는 개별 레이어처럼 선택해 조작할 수 없다.

### 이렇게 물어볼 수 있다

- 지도 레이어를 어떻게 켜거나 숨겨?
- 레이어가 있는 곳으로 이동하려면?
- 켜진 영상의 불투명도를 어떻게 낮춰?

## English

### What it shows

Shows or hides available layers, moves to a layer, and adjusts opacity for visible imagery layers.

### When to use it

Use it to choose which map data to display over the basemap.

### How to use it

Name the layer and ask to show, hide, or move to it. To adjust imagery opacity, show the imagery first.

### Inputs and limits

Moving requires layer location information. Opacity adjustment applies to visible imagery layers.

<!-- generated:start facts -->
- **Show layer** (`layer.show`)
  - Inputs · `layer` (required, catalog choice · available layers)
  - Prerequisites · The layer must be in the available layer list.
- **Hide layer** (`layer.hide`)
  - Inputs · `layer` (required, catalog choice · available layers)
  - Prerequisites · The layer must be in the available layer list.
- **Move camera to layer** (`layer.flyTo`)
  - Inputs · `layer` (required, catalog choice · available layers)
  - Prerequisites · The layer must have location information.
- **Set visible imagery layer opacity** (`layer.setOpacity`)
  - Inputs · `layer` (required, catalog choice · available layers) / `percent` (required, number · 0~100%)
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Check the layer display or the camera movement. Showing a layer can also move the camera if location information is available.

### Limitations

A folder cannot be operated on as an individual layer.

### Questions you can ask

- How do I show or hide a layer?
- How do I move to a layer?
- How can I lower the opacity of visible imagery?
