---
{
  "id": "visibility-los",
  "kind": "service",
  "title": {
    "ko": "시선 분석",
    "en": "Line of Sight Analysis"
  },
  "service": "visibility",
  "related_tools": [
    "service.open"
  ],
  "reviewed": false,
  "reviewed_by": null,
  "reviewed_at": null,
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-visibility/src/components/visibility/ViewpointAnalysis.tsx",
    "KSA-MFA/ksa-platform-front-visibility/src/i18n/visibilityI18n.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

지도에서 고른 지점으로 카메라를 이동해 해당 시점의 화면을 보여 준다.

### 언제 쓰나

건물 쪽을 선택해 그 위치에서 보이는 장면을 살펴볼 때 쓴다.

### 사용 순서

시선 분석을 열고 화면 안내에 따라 지도에서 건물을 클릭한다.

### 입력과 제한

시점을 지도에서 직접 지정한다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

카메라 이동이 끝나면 선택한 시점에서 보이는 지도 장면을 확인한다.

### 한계

이 메뉴의 채팅 도구는 서비스 열기까지 연결돼 있다.

TODO(감수): 시점 확인 기능과 별도의 가림 판정을 사용자에게 어떻게 구분해 설명할까?

### 이렇게 물어볼 수 있다

- 시선 분석을 열면 무엇을 볼 수 있어?
- 건물 위치에서 보는 화면으로 어떻게 이동해?
- 시선 분석의 관측 위치는 어디서 정해?

## English

### What it shows

Moves the camera to a point picked on the map to show the scene from that viewpoint.

### When to use it

Use it to inspect the scene from a selected building location.

### How to use it

Open Line of Sight Analysis and click a building as directed by the panel.

### Inputs and limits

Pick the viewpoint directly on the map.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
<!-- generated:end facts -->

### Reading the result

Once the camera finishes moving, inspect the map scene from the selected viewpoint.

### Limitations

The chat tool for this menu opens its panel.

### Questions you can ask

- What can I see in Line of Sight Analysis?
- How do I move to the view from a building?
- Where do I pick the viewing location?
