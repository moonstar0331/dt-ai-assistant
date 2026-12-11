---
{
  "id": "map-split-compare",
  "kind": "map",
  "title": {
    "ko": "분할 화면 영상 비교",
    "en": "Split-screen Imagery Comparison"
  },
  "service": null,
  "related_tools": [
    "map.setSplit"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/Swip/Swip.tsx"
  ]
}
---

## 한국어

### 무엇을 알려 주나

같은 지도 위치에서 왼쪽과 오른쪽에 선택한 정사영상을 비교한다.

### 언제 쓰나

이용 가능한 영상 사이에서 같은 위치를 살펴볼 때 쓴다.

### 사용 순서

분할 비교를 켜고 좌우에 각각 정사영상을 고른다. 경계 손잡이를 끌어 비교 위치를 조절한다.

### 입력과 제한

비교할 정사영상이 선택 목록에 있어야 한다.

<!-- generated:start facts -->
- **분할 화면 비교 설정** (`map.setSplit`)
  - 입력 · `enabled` (필수, 허용값 · `true`, `false`)
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

경계 양쪽에 표시된 영상과 각 영상의 이름을 확인한다.

### 한계

채팅은 분할 비교를 켜거나 끈다. 비교할 영상은 화면에서 고른다.

### 이렇게 물어볼 수 있다

- 두 정사영상을 같은 위치에서 비교하려면?
- 분할 화면의 왼쪽과 오른쪽 영상은 어디서 골라?
- 비교 경계는 어떻게 움직여?

## English

### What it shows

Compares selected orthophotos on the left and right at the same map location.

### When to use it

Use it to inspect the same place in different available imagery.

### How to use it

Enable split comparison and pick an orthophoto on each side. Drag the divider to adjust the comparison.

### Inputs and limits

The orthophotos must be offered in the selection lists.

<!-- generated:start facts -->
- **Enable or disable split-screen comparison** (`map.setSplit`)
  - Inputs · `enabled` (required, allowed values · `true`, `false`)
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Check the imagery and its name on each side of the divider.

### Limitations

Chat toggles split comparison. Choose the imagery in the on-screen controls.

### Questions you can ask

- How do I compare orthophotos at the same location?
- Where do I choose the left and right imagery?
- How do I move the comparison divider?
