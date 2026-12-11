---
{
  "id": "assistant-usage",
  "kind": "assistant",
  "title": {
    "ko": "지도 AI Assistant 사용법",
    "en": "Using the Map Assistant"
  },
  "service": null,
  "related_tools": [
    "service.open",
    "layer.show"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/AssistantChat.tsx",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/BottomPanel/TimeControl.tsx",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantPlanApp.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

채팅으로 레이어나 지도 도구를 조작하고 사용 가능한 분석 메뉴를 열 수 있다.

### 언제 쓰나

여러 지도 동작을 순서대로 요청하거나 메뉴를 직접 찾기 어려울 때 쓴다.

### 사용 순서

시간 컨트롤의 Assistant를 열어 명령을 보낸다. 복합 계획은 목록을 확인하고 실행 또는 취소한다. 미리보기에서 실행 버튼에 포커스가 있으면 Enter로 실행하고 Esc로 취소한다.

### 입력과 제한

서비스, 레이어 이름과 바꿀 값을 구체적으로 말한다.

<!-- generated:start facts -->
- **서비스 열기** (`service.open`)
  - 입력 · `service` (필수, 목록 선택 · 사용 가능한 서비스)
  - 사전 조건 · 사용 가능한 서비스 목록에 대상이 있어야 한다.
- **레이어 표시** (`layer.show`)
  - 입력 · `layer` (필수, 목록 선택 · 사용 가능한 레이어)
  - 사전 조건 · 사용 가능한 레이어 목록에 대상이 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

화면의 완료·중단 메시지와 지도에서 실제로 바뀐 상태를 확인한다.

### 한계

분석 영역이나 관측점이 필요한 작업은 지도에서 먼저 지정한다.

### 이렇게 물어볼 수 있다

- 지도 도우미로 레이어를 켜려면?
- 위성 배경으로 바꾸고 빌딩 레이어를 보여줘.
- 계획 미리보기에서 키보드로 실행하거나 취소하려면?

## English

### What it shows

Uses chat to operate layers and map tools or open available analysis panels.

### When to use it

Use it to request map actions in order or to open a menu without navigating to it manually.

### How to use it

Open the Assistant from the time controls and submit a command. For a multi-step plan, review the list and choose Run or Cancel. With focus on Run, press Enter to run or Esc to cancel the preview.

### Inputs and limits

Name the service or layer and specify any value you want to set.

<!-- generated:start facts -->
- **Open service** (`service.open`)
  - Inputs · `service` (required, catalog choice · available services)
  - Prerequisites · The service must be in the available service list.
- **Show layer** (`layer.show`)
  - Inputs · `layer` (required, catalog choice · available layers)
  - Prerequisites · The layer must be in the available layer list.
<!-- generated:end facts -->

### Reading the result

Check the completion or stop message and look at the map state.

### Limitations

Mark the analysis area or observer point on the map when the task requires it.

### Questions you can ask

- How can I show a layer with the map assistant?
- Switch to a satellite basemap and show the buildings layer.
- How do I run or cancel a plan preview with the keyboard?
