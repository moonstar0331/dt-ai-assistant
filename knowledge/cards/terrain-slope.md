---
{
  "id": "terrain-slope",
  "kind": "service",
  "title": {
    "ko": "경사도 분석",
    "en": "Slope Analysis"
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
    "KSA-MFA/ksa-platform-front-terrain/src/components/SlopeAnalysis/SlopeAnalysis.tsx",
    "KSA-MFA/ksa-platform-front-terrain/src/components/SlopeAnalysis/SlopeAnalysisResultPanel.tsx",
    "KSA-MFA/ksa-platform-front-terrain/src/i18n/terrainI18n.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

선택한 지형 영역의 경사 크기와 분포를 보여 준다.

### 언제 쓰나

대상 부지의 완만한 구간과 가파른 구간을 살펴볼 때 쓴다.

### 사용 순서

경사도 분석을 열고 지도에서 영역을 지정한 뒤 분석을 실행한다.

### 입력과 제한

먼저 지형 영역을 지도에서 지정한다.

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

요약에서 전체 면적과 평균·최소·최대 경사를 보고, 표에서 경사 구간별 면적과 비율을 확인한다.

### 한계

지형 높이를 읽지 못하거나 분석 영역이 허용 범위를 벗어나면 결과를 만들 수 없다.

구간별 비율은 그 경사 구간에 분류된 격자 면적을 분석된 전체 면적으로 나눈 값이다. 평균 경사는 격자별 경사각의 평균이다. 위험 여부나 기준 적합성은 해당 사업에 적용되는 별도 기준으로 판단한다.

### 이렇게 물어볼 수 있다

- 경사도 분석은 무엇을 보여줘?
- 지도에서 경사도를 확인하려면 어떻게 해?
- 경사도 결과 표는 어떻게 읽어?

## English

### What it shows

Shows the steepness and distribution of slopes within the selected terrain area.

### When to use it

Use it to inspect gentler and steeper parts of a site.

### How to use it

Open Slope Analysis, select an area on the map, and run the analysis.

### Inputs and limits

Select the terrain area on the map before running.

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

Read total area and average, minimum, and maximum slope in the summary. The table shows area and proportion by slope band.

### Limitations

Unavailable terrain heights or an out-of-range area can prevent a result.

Each band's share is the area of cells in that slope band divided by the total analyzed area. Average slope is the mean of the cell angles. Use the applicable project criteria to judge risk or compliance.

### Questions you can ask

- What does Slope Analysis show?
- How do I check terrain slope on the map?
- How do I read the slope table?
