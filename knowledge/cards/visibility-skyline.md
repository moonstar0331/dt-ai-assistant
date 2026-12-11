---
{
  "id": "visibility-skyline",
  "kind": "service",
  "title": {
    "ko": "스카이라인 분석",
    "en": "Skyline Analysis"
  },
  "service": "visibility",
  "related_tools": [
    "service.open",
    "visibility.setHeight",
    "visibility.run",
    "visibility.clear"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-visibility/src/components/visibility/SkylineAnalysis.tsx",
    "KSA-MFA/ksa-platform-front-visibility/src/i18n/visibilityI18n.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

선택한 관측점의 높이를 반영해 스카이라인을 화면에 표시한다.

### 언제 쓰나

특정 위치에서 바라본 스카이라인을 확인하고 싶을 때 쓴다.

### 사용 순서

스카이라인 분석을 열고 지도에서 관측점을 정한다. 관측 높이를 입력하고 실행한다.

### 입력과 제한

관측점을 지도에서 먼저 정한다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
- **스카이라인 높이 설정** (`visibility.setHeight`)
  - 입력 · `meters` (필수, 숫자 · 0~1000m)
  - 사전 조건 · 해당 도구가 제공되는 스카이라인 메뉴가 열려 있어야 한다.
- **스카이라인 분석 실행** (`visibility.run`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 스카이라인 메뉴가 열려 있어야 한다. 지도에서 관측점을 먼저 지정해야 한다.
- **가시권·스카이라인 분석 초기화** (`visibility.clear`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 가시권 또는 스카이라인 메뉴가 열려 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

실행 후 관측 시점에서 화면에 표시된 스카이라인을 확인한다. 패널에서 그 화면을 캡처할 수 있다.

### 한계

관측점과 높이 설정에 따라 보는 위치가 달라진다.

선택한 관측점과 높이에서 렌더링된 화면의 깊이와 윤곽을 이용해 하늘과 지형·건물의 경계를 강조한다. 캡처는 시점별 장면 비교에 쓸 수 있으며, 결과 화면에는 건물 높이나 기준 적합 여부를 산출한 값이 제공되지 않는다.

### 이렇게 물어볼 수 있다

- 특정 위치에서 보이는 스카이라인이 궁금해.
- 스카이라인 높이를 어디서 지정해?
- 스카이라인 결과를 캡처할 수 있어?

## English

### What it shows

Displays a skyline from a selected observer point and height setting.

### When to use it

Use it to inspect the skyline from a particular location.

### How to use it

Open Skyline Analysis and set an observer point on the map. Enter the observer height and run the analysis.

### Inputs and limits

Set the observer point on the map before running.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
- **Set skyline observer height** (`visibility.setHeight`)
  - Inputs · `meters` (required, number · 0~1000m)
  - Prerequisites · The Skyline panel that provides this tool must be open.
- **Run skyline analysis** (`visibility.run`)
  - Inputs · none
  - Prerequisites · The Skyline panel that provides this tool must be open. Set an observer point on the map first.
- **Clear active Viewshed or Skyline analysis** (`visibility.clear`)
  - Inputs · none
  - Prerequisites · The Viewshed or Skyline panel that provides this tool must be open.
<!-- generated:end facts -->

### Reading the result

Inspect the skyline displayed from the observer's perspective. The panel can capture this view.

### Limitations

The selected point and height change the viewing position.

The display uses the rendered depth and edges at the chosen point and height to highlight the boundary between the sky and scene objects. A capture helps compare viewpoints. The result does not provide building height or a compliance verdict.

### Questions you can ask

- How can I see the skyline from a location?
- Where do I set the skyline observer height?
- Can I capture the skyline view?
