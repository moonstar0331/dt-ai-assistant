---
{
  "id": "map-screenshot",
  "kind": "map",
  "title": {
    "ko": "지도 스크린샷",
    "en": "Map Screenshot"
  },
  "service": null,
  "related_tools": [
    "map.openScreenshot"
  ],
  "reviewed": true,
  "reviewed_by": "김문성",
  "reviewed_at": "2026-12-10",
  "sources": [
    "dt-ai-assistant/registry/features.json",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/AssistantChat/assistantMapTools.ts",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/components/shell/RightNavCtrl/Tools/ScreenshotPanel.tsx",
    "KSA-MFA/ksa-platform-front-map/map-sdk/src/managers/ScreenshotManager.ts"
  ]
}
---

## 한국어

### 무엇을 알려 주나

현재 지도 장면을 이미지 파일로 내려받는다.

### 언제 쓰나

화면에 보이는 지도 장면을 공유용 이미지로 저장할 때 쓴다.

### 사용 순서

스크린샷 패널을 열고 너비와 높이를 확인한 뒤 다운로드를 누른다.

### 입력과 제한

이미지 크기는 화면에서 정한다.

<!-- generated:start facts -->
- **스크린샷 패널 열기** (`map.openScreenshot`)
  - 입력 · 없음
  - 사전 조건 · 현재 지도를 사용할 수 있어야 한다.
<!-- generated:end facts -->

### 결과 읽기

다운로드한 이미지에서 의도한 지도 장면이 포함됐는지 확인한다.

### 한계

채팅은 설정 패널을 열고 실제 다운로드 버튼은 사용자가 누른다.

### 이렇게 물어볼 수 있다

- 지금 지도 화면을 이미지로 저장하려면?
- 스크린샷 크기는 어디서 바꿔?
- 스크린샷 패널을 열면 어떻게 내려받아?

## English

### What it shows

Downloads the current map scene as an image file.

### When to use it

Use it to save a map view as an image to share.

### How to use it

Open the screenshot panel, check the width and height, then select Download.

### Inputs and limits

Set the image size in the panel.

<!-- generated:start facts -->
- **Open screenshot settings for the user** (`map.openScreenshot`)
  - Inputs · none
  - Prerequisites · The current map must be available.
<!-- generated:end facts -->

### Reading the result

Open the downloaded image and check that it shows the intended map scene.

### Limitations

Chat opens the settings panel. Select Download in the panel to save the file.

### Questions you can ask

- How do I save the current map view as an image?
- Where do I change the screenshot size?
- How do I download an image from the screenshot panel?
