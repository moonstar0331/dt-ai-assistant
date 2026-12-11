---
{
  "id": "terrain-earthwork",
  "kind": "service",
  "title": {
    "ko": "토공량 분석",
    "en": "Cut and Fill Analysis"
  },
  "service": "terrain",
  "related_tools": [
    "service.open",
    "terrain.setBaseHeight",
    "terrain.run",
    "terrain.clear"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-terrain/src/components/EarthworkQuantity/EarthworkQuantity.tsx",
    "KSA-MFA/ksa-platform-front-terrain/src/components/EarthworkQuantity/EarthworkQuantityResultPanel.tsx",
    "KSA-MFA/ksa-platform-front-terrain/src/i18n/terrainI18n.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

선택한 지형을 기준고와 비교해 절토량과 성토량을 계산한다.

### 언제 쓰나

부지를 일정 기준 높이에 맞출 때 잘라낼 양과 채울 양을 구분해 보고 싶을 때 쓴다.

### 사용 순서

토공량 분석을 열고 영역을 지정한다. 기준고를 입력하거나 고도 측정 도구로 정한 뒤 분석을 실행한다.

### 입력과 제한

영역은 지도에서 지정한다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
- **토공 분석 기준고 설정** (`terrain.setBaseHeight`)
  - 입력 · `meters` (필수, 숫자 · -500~9000m)
  - 사전 조건 · 해당 도구가 제공되는 지형 분석 메뉴가 열려 있어야 한다.
- **선택한 지형 분석 실행** (`terrain.run`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 지형 분석 메뉴가 열려 있어야 한다.
- **지형 분석 결과·선택 초기화** (`terrain.clear`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 지형 분석 메뉴가 열려 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

결과 화면에서 분석 면적과 기준고를 확인하고, 절토량과 성토량을 각각 읽는다.

### 한계

영역이나 기준고를 바꾸면 비교 기준도 달라진다.

각 격자의 모서리와 중심에서 읽은 평균 고도를 기준고와 비교하고, 높이 차에 격자 면적을 곱해 절토량과 성토량을 각각 합산한다. 고도를 읽을 수 없는 위치에는 기본값이 들어가므로 설계나 물량 산정에 쓰기 전에 현장 고도와 계산 범위를 확인한다.

### 이렇게 물어볼 수 있다

- 절토량과 성토량은 어떤 기능으로 확인해?
- 토공량 분석에서 기준고는 어떻게 정해?
- 결과에서 절토량과 성토량은 어디서 봐?

## English

### What it shows

Compares selected terrain with a reference elevation and calculates cut and fill volumes.

### When to use it

Use it to distinguish how much terrain would be removed and added relative to a chosen level.

### How to use it

Open Cut and Fill Analysis and select the area. Enter a reference elevation or use the elevation inspector, then run the analysis.

### Inputs and limits

Select the area on the map.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
- **Set earthwork reference elevation** (`terrain.setBaseHeight`)
  - Inputs · `meters` (required, number · -500~9000m)
  - Prerequisites · The Terrain panel that provides this tool must be open.
- **Run active Terrain analysis** (`terrain.run`)
  - Inputs · none
  - Prerequisites · The Terrain panel that provides this tool must be open.
- **Clear active Terrain selection and results** (`terrain.clear`)
  - Inputs · none
  - Prerequisites · The Terrain panel that provides this tool must be open.
<!-- generated:end facts -->

### Reading the result

Check the analysis area and reference elevation, then read the cut and fill volumes separately.

### Limitations

Changing the area or reference elevation changes the calculation basis.

Cut and fill are estimated from sampled cell heights, the reference elevation, and cell area. Missing heights use a fallback. Verify elevations and boundaries before using these estimates for design.

### Questions you can ask

- Which tool shows cut and fill volumes?
- How do I set the reference elevation?
- Where do I find the cut and fill values?
