---
{
  "id": "terrain-aspect",
  "kind": "service",
  "title": {
    "ko": "경사 방향 분석",
    "en": "Slope Direction Analysis"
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
    "KSA-MFA/ksa-platform-front-terrain/src/components/SlopeDirectionAnalysis/SlopeDirectionAnalysis.tsx",
    "KSA-MFA/ksa-platform-front-terrain/src/components/SlopeDirectionAnalysis/SlopeDirectionAnalysisResult.tsx",
    "KSA-MFA/ksa-platform-front-terrain/src/i18n/terrainI18n.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

선택한 지형의 경사가 향하는 방향을 지도에 표시한다.

### 언제 쓰나

부지 안에서 지형이 어느 방향으로 기우는지 확인할 때 쓴다.

### 사용 순서

경사 방향 분석을 열고 지도에서 영역을 정한 뒤 실행한다.

### 입력과 제한

먼저 지도에서 분석 영역을 지정한다.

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

지도에서 방향 표현을 보고, 결과 패널에서 전체 면적과 평균 경사를 확인한다.

### 한계

평균 경사는 경사의 크기를 보여 주는 요약값이다.

화살표는 표본 고도 차로 계산한 경사 중 절댓값이 가장 큰 축에서 높은 쪽부터 낮은 쪽을 향한다. 평탄 여부로 화살표를 따로 숨기지 않으므로, 높이 차가 거의 없는 곳에서는 화살표만으로 뚜렷한 내리막을 판단하기 어렵다.

### 이렇게 물어볼 수 있다

- 지형이 어느 방향으로 기우는지 보려면?
- 경사 방향 분석은 어떻게 실행해?
- 결과에서 평균 경사는 어디서 봐?

## English

### What it shows

Displays the direction of terrain slopes within the selected area.

### When to use it

Use it to see which way the terrain tilts across a site.

### How to use it

Open Slope Direction Analysis, select an area on the map, and run it.

### Inputs and limits

Select the analysis area on the map first.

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

Inspect the direction shown on the map and check total area and average slope in the results panel.

### Limitations

Average slope summarizes slope magnitude.

The arrow points downhill along the axis with the largest absolute slope calculated from elevation samples. Flatness alone does not suppress the arrow, so a small height difference may not indicate a distinct downhill direction.

### Questions you can ask

- Which way does the terrain tilt?
- How do I run Slope Direction Analysis?
- Where is the average slope in the results?
