---
{
  "id": "map-draw",
  "kind": "map",
  "title": {
    "ko": "지도 그리기",
    "en": "Map Drawing"
  },
  "service": null,
  "related_tools": [
    "map.openDrawing"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/RightNavCtrl/Tools/DrawingPanel.tsx"
  ]
}
---

## 한국어

### 무엇을 알려 주나

지도에 점, 선, 다각형, 사각형, 원을 그릴 수 있다.

### 언제 쓰나

지도에 위치나 관심 범위를 표시하고 싶을 때 쓴다.

### 사용 순서

그리기 패널을 열고 도형 종류를 고른 뒤 지도에서 위치를 지정한다.

### 입력과 제한

도형의 지점과 모양은 지도에서 직접 지정한다.

<!-- generated:start facts -->
- **그리기 패널 열기** (`map.openDrawing`)
  - 입력 · 없음
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

지도에 표시된 도형과 패널 목록에서 해당 항목을 확인한다.

### 한계

채팅은 그리기 패널을 연다. 그리기와 도형 선택은 화면에서 진행한다.

### 이렇게 물어볼 수 있다

- 지도에 선이나 영역을 그리려면?
- 그리기에서 어떤 도형을 선택할 수 있어?
- 그린 도형을 어디서 확인해?

## English

### What it shows

Draws points, lines, polygons, rectangles, and circles on the map.

### When to use it

Use it to mark a location or an area of interest.

### How to use it

Open the drawing panel, select a shape, and choose its location on the map.

### Inputs and limits

Set positions and shapes directly on the map.

<!-- generated:start facts -->
- **Open the drawing panel; user draws on the map** (`map.openDrawing`)
  - Inputs · none
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Check the drawn geometry on the map and its entry in the panel list.

### Limitations

Chat opens the drawing panel. Draw and select shapes on the map.

### Questions you can ask

- How can I draw a line or area on the map?
- What drawing shapes are available?
- Where do I find what I drew?
