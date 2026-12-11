---
{
  "id": "map-place-search",
  "kind": "map",
  "title": {
    "ko": "장소 검색과 이동",
    "en": "Place Search and Navigation"
  },
  "service": null,
  "related_tools": [
    "map.findPlace"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/AssistantChat.tsx"
  ]
}
---

## 한국어

### 무엇을 알려 주나

장소 이름이나 주소를 검색해 지도에서 해당 위치로 이동한다.

### 언제 쓰나

레이어 이름 대신 찾을 장소나 주소를 알고 있을 때 쓴다.

### 사용 순서

장소나 주소를 입력한다. 결과가 여러 개면 채팅에 표시된 후보에서 고른다.

### 입력과 제한

검색할 장소나 주소를 제공한다.

<!-- generated:start facts -->
- **장소나 주소로 이동** (`map.findPlace`)
  - 입력 · `query` (필수, 문자열 · 빈 값 제외, 최대 100자)
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

맞는 후보를 골랐는지 이름과 주소를 확인한 뒤 카메라가 해당 위치에 도착하는지 본다.

### 한계

이동할 수 있는 결과를 찾지 못하면 위치를 바꾸지 않는다.

### 이렇게 물어볼 수 있다

- 장소 이름으로 지도에서 찾아갈 수 있어?
- 주소를 입력하면 그 위치로 이동해?
- 장소 검색 결과가 여러 개면 어떻게 골라?

## English

### What it shows

Searches for a place name or address and moves the map to it.

### When to use it

Use it when you know a place or address instead of a layer name.

### How to use it

Enter a place or address. If several matches are found, choose one from the chat results.

### Inputs and limits

Provide the place name or address to search for.

<!-- generated:start facts -->
- **Search for a place or address and move to it** (`map.findPlace`)
  - Inputs · `query` (required, text · non-empty, up to 100 characters)
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Check the candidate name and address, then see where the camera arrives.

### Limitations

The map stays in place if no usable result is found.

### Questions you can ask

- Can I find a location by name?
- Can I move the map by entering an address?
- How do I choose among several place results?
