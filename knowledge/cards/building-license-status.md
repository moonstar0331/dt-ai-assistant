---
{
  "id": "building-license-status",
  "kind": "service",
  "title": {
    "ko": "건물 인허가 현황(NCBM)",
    "en": "Building License Status (NCBM)"
  },
  "service": "ncbm",
  "related_tools": [
    "service.open"
  ],
  "reviewed": false,
  "reviewed_by": null,
  "reviewed_at": null,
  "sources": [
    "dt-partner-front/ksa-platform-front-bvd/src/components/ncbm/license/NcbmLicenseRightPanel.tsx",
    "dt-partner-front/ksa-platform-front-bvd/src/components/ncbm/license/NcbmLicenseLeftPanel.tsx",
    "dt-partner-front/ksa-platform-front-bvd/src/store/ncbmStore.ts",
    "dt-partner-front/ksa-platform-front-bvd/src/services/ncbm.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

도시의 전체 건물 수와 인허가 자료가 연결된 건물, 연결되지 않은 건물의 수를 보여 준다.

### 언제 쓰나

도시의 건물 인허가 현황을 전체나 건물 용도별로 비교할 때 쓴다.

### 사용 순서

NCBM 화면을 열고 도시를 고른다. 오른쪽 Building Statistics에서 전체 수를, 그 아래 차트에서 용도별 수를 본다.

### 입력과 제한

도시를 먼저 골라야 한다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

Licensed는 건물 위치에 인허가 자료가 연결된 건물이고 Unlicensed는 연결되지 않은 건물이다. Unlicensed가 불법 건물이라는 뜻은 아니다. 화살표로 두 차트를 바꿔 본다.

### 한계

숫자는 정착지를 뺀 배치 집계 결과이며 실시간 값이 아니다. 제다는 건물 통계 카드가 나오지 않는다.

TODO(감수): 이 화면의 메뉴 이름이 사용자에게 NCBM으로 보이는가?

### 이렇게 물어볼 수 있다

- 건물 인허가 현황은 어디서 봐?
- 인허가가 없는 건물은 불법이라는 뜻이야?
- 제다의 건물 통계는 왜 안 보여?

## English

### What it shows

Shows how many buildings a city has, and how many do or do not have a linked license record.

### When to use it

Use it to compare building license status for a city, in total or by building purpose.

### How to use it

Open the NCBM screen and choose a city. Read the totals under Building Statistics on the right and the figures by purpose in the chart below.

### Inputs and limits

A city must be chosen first.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
<!-- generated:end facts -->

### Reading the result

Licensed means a license record is linked to the building location. Unlicensed means none is linked. It does not mean the building is illegal. Use the arrows to switch between the two charts.

### Limitations

The figures come from a batch calculation, exclude informal settlements and are not live. Building statistics cards are not shown for Jeddah.

### Questions you can ask

- Where can I see building license status?
- Does unlicensed mean the building is illegal?
- Why are there no building statistics for Jeddah?
