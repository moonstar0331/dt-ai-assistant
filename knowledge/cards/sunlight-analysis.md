---
{
  "id": "sunlight-analysis",
  "kind": "service",
  "title": {
    "ko": "일조 분석",
    "en": "Sunlight Analysis"
  },
  "service": "sunlight",
  "related_tools": [
    "service.open",
    "sunlight.setDate",
    "sunlight.setTimeRange",
    "sunlight.setGrid",
    "sunlight.run",
    "sunlight.clear"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-sunlight/src/components/SunlightAnalysis/SunlightAnalysis.tsx",
    "KSA-MFA/ksa-platform-front-sunlight/src/components/SunlightAnalysis/SunlightResult.tsx",
    "KSA-MFA/ksa-platform-front-sunlight/src/i18n/sunlightI18n.ts",
    "KSA-MFA/ksa-platform-front-sunlight/src/components/SunlightAnalysis/SunlightAnalyzer.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

지정한 영역을 격자로 나눠 선택한 날짜와 시간대의 일조를 확인한다.

### 언제 쓰나

부지의 어느 부분이 햇빛을 더 많이 받는지 살펴볼 때 쓴다.

### 사용 순서

일조 분석을 열고 지도에 영역을 그린다. 날짜, 시간 범위, 격자를 정한 뒤 실행한다.

### 입력과 제한

영역 선택은 지도에서 한다. 화면에서는 격자의 가로와 세로를 따로 조절할 수 있다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
- **일조 분석 날짜 설정** (`sunlight.setDate`)
  - 입력 · `date` (필수, 날짜 · YYYY-MM-DD)
  - 사전 조건 · 해당 도구가 제공되는 일조 분석 메뉴가 열려 있어야 한다.
- **일조 분석 시간 범위 설정** (`sunlight.setTimeRange`)
  - 입력 · `start` (필수, 시각 · HH:mm, 종료보다 이른 시작) / `end` (필수, 시각 · HH:mm, 시작보다 늦은 종료)
  - 사전 조건 · 해당 도구가 제공되는 일조 분석 메뉴가 열려 있어야 한다.
- **일조 분석 격자 설정** (`sunlight.setGrid`)
  - 입력 · `size` (필수, 숫자 · 1~20 정수, 가로·세로에 같은 값 적용)
  - 사전 조건 · 해당 도구가 제공되는 일조 분석 메뉴가 열려 있어야 한다.
- **일조 분석 실행** (`sunlight.run`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 일조 분석 메뉴가 열려 있어야 한다. 지도에서 분석 영역을 지정하고 시작 시각을 종료 시각보다 이르게 설정해야 한다.
- **일조 분석 영역·결과 지우기** (`sunlight.clear`)
  - 입력 · 없음
  - 사전 조건 · 해당 도구가 제공되는 일조 분석 메뉴가 열려 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

결과에서 분석 기간과 화면에 표시된 평균 일조 강도를 확인한다. 표에는 강도 구간별 구성 비율이 표시된다.

### 한계

결과는 선택한 영역과 시간 범위에 해당한다.

각 격자에서 조사한 시각 중 어느 꼭짓점도 그림자에 들지 않은 시각의 비율을 계산한다. 평균 일조 강도는 이 비율을 격자별로 평균한 값이고, 표의 구성 비율은 같은 구간에 속한 격자 칸의 비율이다.

분석은 태양의 위치만 계산하며 날씨와 구름은 반영하지 않는다. 선택한 하루의 시간 범위를 15분 간격으로 확인하고, 그림자는 지금 지도에 올라와 있는 지형과 건물 등이 만든다. 아직 지도에 없는 계획 건물의 영향은 이 분석으로 알 수 없다.
### 이렇게 물어볼 수 있다

- 일조 분석이 뭐야?
- 부지의 햇빛을 보려면 어떤 값을 정해?
- 일조 결과의 구성 비율은 어디서 봐?

## English

### What it shows

Checks sunlight across a grid in the selected area for a chosen date and time range.

### When to use it

Use it to see which parts of a site receive more sunlight.

### How to use it

Open Sunlight Analysis and draw the area on the map. Set the date, time range, and grid, then run the analysis.

### Inputs and limits

Draw the area on the map. The panel lets you set grid width and height separately.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
- **Set sunlight analysis date** (`sunlight.setDate`)
  - Inputs · `date` (required, date · YYYY-MM-DD)
  - Prerequisites · The Sunlight Analysis panel that provides this tool must be open.
- **Set sunlight analysis time range** (`sunlight.setTimeRange`)
  - Inputs · `start` (required, time · HH:mm, start before end) / `end` (required, time · HH:mm, end after start)
  - Prerequisites · The Sunlight Analysis panel that provides this tool must be open.
- **Set sunlight analysis grid** (`sunlight.setGrid`)
  - Inputs · `size` (required, number · 1~20 integers, used for both width and height)
  - Prerequisites · The Sunlight Analysis panel that provides this tool must be open.
- **Run sunlight analysis** (`sunlight.run`)
  - Inputs · none
  - Prerequisites · The Sunlight Analysis panel that provides this tool must be open. Select the analysis area on the map and set the start time before the end time.
- **Clear sunlight analysis area and results** (`sunlight.clear`)
  - Inputs · none
  - Prerequisites · The Sunlight Analysis panel that provides this tool must be open.
<!-- generated:end facts -->

### Reading the result

Check the analysis period and displayed average sunlight intensity. The table shows the share in each intensity band.

### Limitations

Results apply to the selected area and time range.

For each cell, the analysis calculates the share of sampled times when none of its corners is shaded. The displayed average is the mean of these cell values. The distribution shows the share of cells in each range.

The analysis uses only the sun's position and does not account for weather or clouds. It checks the time range of one selected day at 15-minute intervals, and shadows come from the terrain and buildings currently on the map. The effect of a planned building that is not yet on the map cannot be determined with this analysis.

### Questions you can ask

- What is Sunlight Analysis?
- What should I set to check sunlight on a site?
- Where is the distribution shown in the sunlight results?
