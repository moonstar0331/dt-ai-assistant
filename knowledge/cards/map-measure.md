---
{
  "id": "map-measure",
  "kind": "map",
  "title": {
    "ko": "지도 측정",
    "en": "Map Measurement"
  },
  "service": null,
  "related_tools": [
    "map.openMeasurement"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/Panels/MeasurementBottomPanel.tsx",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/managers/MeasureManager.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

지도에서 고른 지점이나 영역을 바탕으로 거리, 면적, 고도 등을 확인한다.

### 언제 쓰나

지도에서 거리나 영역의 크기를 확인하고 싶을 때 쓴다.

### 사용 순서

측정 메뉴를 열고 측정 유형을 고른다. 거리는 지도에서 점을 차례로 지정하고, 면적은 영역을 그려 지정한다.

### 입력과 제한

사용 가능한 측정 유형은 현재 메뉴에 따라 달라진다.

<!-- generated:start facts -->
- **측정 패널 열기** (`map.openMeasurement`)
  - 입력 · 없음
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

선택한 측정 유형과 지도에 표시된 측정 결과를 함께 확인한다.

### 한계

채팅은 측정 메뉴를 열고 측정 입력은 화면에서 한다.

거리 도구는 화면에서 선택한 지도 좌표 사이의 직선 거리를 구간별로 표시한다. 화면에 표시되는 자릿수는 측량 정확도를 나타내지 않는다. 실무에서는 참고값으로 사용하고 공식 수치가 필요하면 현장 측량값을 확인한다.

측정 유형마다 지도에서 하는 일이 다르다. [평면 거리]는 점을 차례로 찍고, [수직 거리]는 두 점을 고른다. [면적]은 영역을 그려서 구하고, [고도]는 한 지점을 고른다. [부피]는 기준 면적과 높이로 추정한다.

### 이렇게 물어볼 수 있다

- 지도에서 거리나 면적은 어떻게 재?
- 특정 지점의 지형 고도는 어디서 봐?
- 측정할 점을 직접 골라야 해?

## English

### What it shows

Measures items such as distance, area, and elevation using points or areas picked on the map.

### When to use it

Use it to inspect a distance or the size of an area on the map.

### How to use it

Open the measurement menu and choose a type. For distance, pick points one after another; for area, draw the region.

### Inputs and limits

Available measurement types depend on the menu.

<!-- generated:start facts -->
- **Open the measurement panel; user selects points** (`map.openMeasurement`)
  - Inputs · none
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Read the selected measurement type alongside the result displayed on the map.

### Limitations

Chat opens the measurement menu. Supply measurement input on the map.

The distance tool displays straight-line distances for each segment between points picked on the map. The displayed decimal places do not indicate survey accuracy. Use the results as a reference and verify official figures against field measurements.

What you do on the map depends on the measurement type. Planar distance: click points one after another. Vertical distance: pick two points. Area: draw the region. Elevation: pick one point. Volume: estimate it from a base area and a height.

### Questions you can ask

- How do I measure distance or area on the map?
- Where do I check elevation at a point?
- Do I need to pick the measurement points?
