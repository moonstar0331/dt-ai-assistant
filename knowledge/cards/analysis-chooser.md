---
{
  "id": "analysis-chooser",
  "kind": "assistant",
  "title": {
    "ko": "목적별 분석 선택",
    "en": "Choosing an Analysis"
  },
  "service": null,
  "related_tools": [],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-terrain/src/i18n/terrainI18n.ts",
    "KSA-MFA/ksa-platform-front-sunlight/src/components/SunlightAnalysis/SunlightResult.tsx",
    "KSA-MFA/ksa-platform-front-visibility/src/i18n/visibilityI18n.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/assetAnalysisControls.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

확인하고 싶은 결과에 따라 지도 분석 메뉴를 고르는 데 도움을 준다.

### 언제 쓰나

기능 이름보다 해결할 일이 먼저 떠오를 때 쓴다.

### 사용 순서

| 확인할 것 | 메뉴 |
| --- | --- |
| 경사의 크기 또는 방향 | 경사도 또는 경사 방향 |
| 선을 따라 변하는 고도 | 단면 |
| 기준고를 바탕으로 절토와 성토 | 토공량 |
| 부지의 일조 | 일조 분석 |
| 관측점에서의 시야 범위 또는 스카이라인 | 가시권 또는 스카이라인 |
| 고른 시점의 지도 장면 | 시선 분석 |
| 도시의 시설 유형 | 자산 분석 |

### 입력과 제한

선택한 분석의 영역, 지점 또는 도시 입력을 확인한다.

<!-- generated:start facts -->
- 레지스트리에 연결된 설정 도구가 없는 안내 카드입니다.
<!-- generated:end facts -->

### 결과 읽기

선택한 메뉴의 그림이나 표가 처음 확인하려던 결과를 보여 주는지 확인한다.

### 한계

목적별 메뉴 안내는 검토의 시작점이다.

목적이 겹치면 필요한 결과에 따라 분석 후보를 제시한다. 같은 관측점이라도 보이는 범위를 확인하려면 가시권, 하늘과 지형·건물의 윤곽을 확인하려면 스카이라인을 고른다.

### 이렇게 물어볼 수 있다

- 부지의 햇빛을 확인하려면 어떤 분석이 맞아?
- 지도에서 고도 변화와 경사를 각각 어떻게 봐?
- 관측 위치에서 무엇이 보이는지 확인하고 싶어.

## English

### What it shows

Helps choose a map analysis by the result you want.

### When to use it

Use this guide when you know the task and need a menu name.

### How to use it

| What to inspect | Menu |
| --- | --- |
| Slope magnitude or direction | Slope or Slope Direction |
| Elevation along a line | Terrain Profile |
| Cut and fill against a reference | Cut and Fill |
| Sunlight across a site | Sunlight Analysis |
| View area or skyline from a point | Viewshed or Skyline |
| Scene from a chosen viewpoint | Line of Sight |
| Facility types in a city | Asset Analysis |

### Inputs and limits

Check which areas, points, or city the chosen analysis requires.

<!-- generated:start facts -->
- This guidance card has no linked registry tools.
<!-- generated:end facts -->

### Reading the result

See whether the chosen menu's output answers your question.

### Limitations

Compare candidate tools by their output. Use Viewshed for visible areas and Skyline for the outline from the same viewpoint.

### Questions you can ask

- Which analysis can help me check sunlight on a site?
- Which tools show elevation changes and slope?
- How do I inspect what I can see from a location?
