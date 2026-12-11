---
{
  "id": "asset-analysis",
  "kind": "service",
  "title": {
    "ko": "자산 분석",
    "en": "Asset Analysis"
  },
  "service": "asset",
  "related_tools": [
    "service.open",
    "asset.selectCity",
    "asset.setFacilityType"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/assetAnalysisControls.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantPlanApp.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantTargets.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantPlan.ts",
    "asset-analysis/partner-front-asset/src/utils/loadCity.ts",
    "asset-analysis/partner-front-asset/src/components/AssetMonitoring/panels/RightPanel.tsx"
  ]
}
---

## 한국어

### 무엇을 알려 주나

시를 선택해 이용할 수 있는 시설을 보고, 시설 유형으로 표시 대상을 좁힌다.

### 언제 쓰나

특정 도시에서 공원이나 학교 같은 시설만 보고 싶을 때 쓴다.

### 사용 순서

자산 분석을 열고 사용 가능한 도시를 고른다. 도시 자료를 불러온 뒤 시설 유형을 선택한다.

### 입력과 제한

선택 가능한 도시는 현재 이용 범위에 따라 달라진다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
- **도시 선택** (`asset.selectCity`)
  - 입력 · `amana` (필수, 목록 선택 · 선택 가능한 도시)
  - 사전 조건 · 자산 분석 서비스가 열려 있어야 한다. 선택할 수 있는 도시여야 한다.
- **시설 유형 필터** (`asset.setFacilityType`)
  - 입력 · `assetType` (필수, 허용값 · `park`, `school`, `hospital`, `mosque`, `all`)
  - 사전 조건 · 자산 분석 서비스가 열려 있어야 한다. 도시가 선택되어 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

도시와 유형을 함께 확인하고 지도에 표시되는 시설을 본다.

### 한계

선택한 도시를 불러오지 못하면 이후 필터 단계가 중단된다.

현재 채팅의 도시 선택은 메카와 메디나를 대상으로 한다. 화면은 선택 도시에서 불러온 공원·학교·병원·모스크 목록에 지자체와 시설 유형 필터를 적용한다. 같은 도시를 다시 고르면 앱이 기억한 목록을 재사용할 수 있어, 화면을 연 시각만으로 원본 자료의 갱신일을 알 수는 없다.

### 이렇게 물어볼 수 있다

- 한 도시에서 공원만 어떻게 확인해?
- 시설 유형을 고르기 전에 무엇을 선택해?
- 자산 분석에서 도시 자료가 안 뜨면 어떻게 돼?

## English

### What it shows

Shows available facilities for a selected city and lets you narrow the display by facility type.

### When to use it

Use it to see facilities such as parks or schools in a city.

### How to use it

Open Asset Analysis and choose an available city. After its data loads, choose the facility type.

### Inputs and limits

Selectable cities depend on the current scope.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
- **Select city** (`asset.selectCity`)
  - Inputs · `amana` (required, catalog choice · selectable cities)
  - Prerequisites · The Asset Analysis panel must be open. The city must be available for selection.
- **Filter facility type** (`asset.setFacilityType`)
  - Inputs · `assetType` (required, allowed values · `park`, `school`, `hospital`, `mosque`, `all`)
  - Prerequisites · The Asset Analysis panel must be open. A city must be selected.
<!-- generated:end facts -->

### Reading the result

Check the selected city and type together, then inspect the facilities shown on the map.

### Limitations

If the city data cannot be loaded, later filtering stops.

Chat city selection covers Makkah and Madinah. The panel filters the loaded parks, schools, hospitals, and mosques by municipality and facility type. Reselecting a city can reuse the list in memory, so opening the panel does not establish when the source data was updated.

### Questions you can ask

- How can I see only parks in a city?
- What do I select before filtering facilities?
- What happens if the selected city does not load?
