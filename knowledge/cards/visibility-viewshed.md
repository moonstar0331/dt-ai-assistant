---
{
  "id": "visibility-viewshed",
  "kind": "service",
  "title": {
    "ko": "가시권 분석",
    "en": "Viewshed Analysis"
  },
  "service": "visibility",
  "related_tools": [
    "service.open",
    "visibility.setHeading",
    "visibility.setDistance",
    "visibility.setFov",
    "visibility.clear"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-visibility/src/components/visibility/ViewshedPanel.tsx",
    "KSA-MFA/ksa-platform-front-visibility/src/i18n/visibilityI18n.ts",
    "KSA-MFA/ksa-platform-front-visibility/src/components/visibility/RectangularSensorPrimitive.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

관측 위치와 시야 설정을 기준으로 지도 위 가시권을 표시한다.

### 언제 쓰나

어느 지점에서 특정 방향을 바라보는 범위를 살펴볼 때 쓴다.

### 사용 순서

가시권 분석을 열고 가시거리·방향·시야각을 설정한다. 지도에서 관측점을 선택하면 표시가 시작된다.

### 입력과 제한

관측점은 지도에서 선택한다. 설정은 관측점을 선택하기 전에도 바꿀 수 있다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
- **가시권 수평각 설정** (`visibility.setHeading`)
  - 입력 · `degrees` (필수, 숫자 · 0~360°)
  - 사전 조건 · 해당 도구가 제공되는 가시권 메뉴가 열려 있어야 한다.
- **가시권 가시거리 설정** (`visibility.setDistance`)
  - 입력 · `meters` (필수, 숫자 · 1~1000m)
  - 사전 조건 · 해당 도구가 제공되는 가시권 메뉴가 열려 있어야 한다.
- **가시권 수평·수직 시야각 설정** (`visibility.setFov`)
  - 입력 · `horizontal` (필수, 숫자 · 0~90° 반각) / `vertical` (필수, 숫자 · 0~90° 반각)
  - 사전 조건 · 해당 도구가 제공되는 가시권 메뉴가 열려 있어야 한다.
- **가시권·스카이라인 분석 초기화** (`visibility.clear`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 가시권 또는 스카이라인 메뉴가 열려 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

선택한 관측점과 방향을 기준으로 지도에 표시된 시야 영역을 본다.

### 한계

관측점과 설정을 바꾸면 표시 대상도 바뀐다.

설정한 거리와 시야각 안에서 초록은 관측점에서 보이는 곳, 빨강은 가려진 곳이다. 판정은 렌더링된 장면의 깊이와 가림 정보에 의존하므로, 장면에 표현되지 않은 장애물의 영향은 별도로 확인한다.

### 이렇게 물어볼 수 있다

- 관측 위치 주변에서 볼 수 있는 범위를 어떻게 확인해?
- 가시권의 방향과 거리는 어디서 설정해?
- 가시권을 표시하려면 지도에서 어디를 눌러?

## English

### What it shows

Displays a viewshed on the map using a chosen observer point and view settings.

### When to use it

Use it to inspect the view in a particular direction from a location.

### How to use it

Open Viewshed Analysis and set the distance, direction, and field of view. Pick the observer point on the map to display the result.

### Inputs and limits

Pick the observer point on the map. Settings can be changed before selecting it.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
- **Set viewshed heading** (`visibility.setHeading`)
  - Inputs · `degrees` (required, number · 0~360°)
  - Prerequisites · The Viewshed panel that provides this tool must be open.
- **Set viewshed visible distance** (`visibility.setDistance`)
  - Inputs · `meters` (required, number · 1~1000m)
  - Prerequisites · The Viewshed panel that provides this tool must be open.
- **Set viewshed horizontal and vertical field of view** (`visibility.setFov`)
  - Inputs · `horizontal` (required, number · 0~90° half-angle) / `vertical` (required, number · 0~90° half-angle)
  - Prerequisites · The Viewshed panel that provides this tool must be open.
- **Clear active Viewshed or Skyline analysis** (`visibility.clear`)
  - Inputs · none
  - Prerequisites · The Viewshed or Skyline panel that provides this tool must be open.
<!-- generated:end facts -->

### Reading the result

Inspect the displayed view area relative to the selected point and direction.

### Limitations

Changing the observation point or view settings changes what is displayed.

Within the selected distance and field of view, green marks visible areas and red marks occluded areas. The result uses depth and occlusion from the rendered scene. Check separately for obstructions that the scene does not represent.

### Questions you can ask

- How do I inspect the view from a location?
- Where do I set viewshed direction and distance?
- How do I select a viewshed observer point?
