---
{
  "id": "terrain-profile",
  "kind": "service",
  "title": {
    "ko": "단면 분석",
    "en": "Terrain Profile"
  },
  "service": "terrain",
  "related_tools": [
    "service.open",
    "terrain.run",
    "terrain.clear"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-terrain/src/components/SectionAnalysis/SectionAnalysis.tsx",
    "KSA-MFA/ksa-platform-front-terrain/src/i18n/terrainI18n.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

지도에서 정한 직선 구간의 지형 고도 변화를 그래프로 보여 준다.

### 언제 쓰나

경로를 따라 오르내림을 살펴볼 때 쓴다.

### 사용 순서

선 그리기를 누른 뒤 지도에서 시작점과 끝점을 찍는다. 끝점을 선택하면 분석이 시작된다.

### 입력과 제한

선의 지점은 지도에서 직접 선택한다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
- **선택한 지형 분석 실행** (`terrain.run`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 지형 분석 메뉴가 열려 있어야 한다.
- **지형 분석 결과·선택 초기화** (`terrain.clear`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 지형 분석 메뉴가 열려 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

그래프는 왼쪽부터 구간을 따라 고도를 읽은 표본 순서로 표시하며, 세로 값은 표본의 지형 고도다. 그래프를 가리키면 지도에서 해당 위치를 확인할 수 있다.

### 한계

차트는 선택한 직선 구간의 지형 표본을 사용한다.

선은 고도를 읽은 표본을 매끄럽게 이어 표시한다. 표본 사이의 요철까지 측정한 값은 아니므로, 작은 고도 차가 중요한 곳은 별도로 확인한다.

### 이렇게 물어볼 수 있다

- 경로를 따라 고도가 어떻게 바뀌는지 보려면?
- 단면 분석의 시작점과 끝점은 어디서 정해?
- 단면 그래프의 축은 무엇을 뜻해?

## English

### What it shows

Plots terrain elevation along a straight line drawn on the map.

### When to use it

Use it to inspect rises and falls along a route segment.

### How to use it

Choose Draw Line and click the start and end points. Selecting the end point starts the analysis.

### Inputs and limits

Pick the line points on the map.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
- **Run active Terrain analysis** (`terrain.run`)
  - Inputs · none
  - Prerequisites · The Terrain panel that provides this tool must be open.
- **Clear active Terrain selection and results** (`terrain.clear`)
  - Inputs · none
  - Prerequisites · The Terrain panel that provides this tool must be open.
<!-- generated:end facts -->

### Reading the result

The chart orders samples from left to right along the line and shows their elevations vertically. Hover over a sample to find its location on the map.

### Limitations

The chart uses terrain samples along the selected straight line.

The line is smoothed between elevation samples. It does not measure every change between samples. Verify locations separately when small elevation differences matter.

### Questions you can ask

- How can I see elevation changes along a route?
- Where do I pick the profile start and end points?
- What do the profile chart axes mean?
