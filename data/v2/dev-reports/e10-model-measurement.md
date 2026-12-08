# E-10 로컬 4B 모델 측정

## 하드웨어와 시작 조건

- RTX 3060 Ti 8,192 MiB, 드라이버 610.88, Windows WDDM. 최초 `nvidia-smi`는 5,483 MiB 사용을 표시했다. 별도 시작 샘플은 5,517 MiB 사용과 2,508 MiB 여유를 표시했다. 모델별 실제 조건은 아래 표에 적었다.
- Windows 전용 메모리 카운터에서 큰 항목은 `dwm` PID 2012 약 2,618 MiB, 사용자 `python` PID 2728 약 1,635 MiB, Chrome PID 19404 약 1,476 MiB였다. WDDM 프로세스별 `nvidia-smi` 사용량은 N/A였고 카운터를 단순 합산하지 않았다. 사용자에게 앱을 직접 닫아 달라고 요청했고 측정 코드에서 사용자 프로세스를 종료하지 않았다.
- 드라이버가 보고한 CUDA UMD 13.3과 호환되는 CUDA 12.4 Windows x64의 b13056 한 종류를 사용했다. `--version`은 1.1.1-dev / d7e1e799b였다. `--list-devices`에서 CUDA0를 확인했다. 측정은 `127.0.0.1`의 순차 단일 슬롯으로 제한했다. [공식 b13056 릴리스](https://github.com/ggml-org/llama.cpp/releases/tag/b13056)

## 받은 파일과 무결성

| 위치 | 크기 (바이트) | SHA-256 | 게시값 대조 |
| --- | ---: | --- | --- |
| `.ai-poc/llama-cpp/llama-b13056-bin-win-cuda-12.4-x64.zip` | 376,890,746 | `784b39ee721631fdb149415d634531bf5f4cfe79b454bfbfadb64027d4efeecc` | 일치 ([공식 파일](https://github.com/ggml-org/llama.cpp/releases/download/b13056/llama-b13056-bin-win-cuda-12.4-x64.zip)) |
| `.ai-poc/llama-cpp/cudart-llama-bin-win-cuda-12.4-x64.zip` | 391,443,627 | `8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6` | 일치 ([공식 파일](https://github.com/ggml-org/llama.cpp/releases/download/b13056/cudart-llama-bin-win-cuda-12.4-x64.zip)) |
| `.ai-poc/llm-gguf/Qwen3.5-4B-Q4_K_M.gguf` | 2,740,937,888 | `00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4` | 일치 ([공식 파일](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/blob/720bb03/Qwen3.5-4B-Q4_K_M.gguf)) |
| `.ai-poc/llm-gguf/gemma-4-E4B-it-Q4_K_M.gguf` | 4,977,171,584 | `85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87` | 일치 ([공식 파일](https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF/blob/bfc15c3/gemma-4-E4B-it-Q4_K_M.gguf)) |
| `.ai-poc/llama-cpp/b13056-cuda-12.4-x64/llama-server.exe` | 10,240 | `103137abf94da0c9cf075c1e40035b13da12296c530dec5a776e085f557f4ee6` | 검증된 ZIP에서 추출 |

GGUF 전체 전송이 중단돼 같은 공식 파일의 범위 전송으로 재시도했다. Gemma에서 제한 시간을 넘긴 구간은 남은 바이트를 이어받았다. 합친 두 모델 파일의 크기와 SHA-256을 확인했다.

## 측정 방법

- 같은 시스템 지시와 사례별 후보 5개를 제공했다. dev 5행의 순서를 고정하고 제약 없음과 스키마 강제를 번갈아 각각 15회 요청했다. 최초 자유 생성 1회는 워밍업으로 뺐다.
- `temperature=0`, `seed=42`, `max_tokens=160`, `cache_prompt=false`로 요청했다. 제약 모드에서만 `response_format=json_schema`를 추가했다. JSON 비율은 응답 전체의 파싱 성공, 계약 비율은 의도와 대상 구조까지 맞는 응답이다.
- 서버 `--reasoning off`, 요청 `enable_thinking=false` 및 `reasoning_effort=none`을 적용했다. 응답의 `reasoning_content`, 사고 토큰 수 및 본문의 사고 태그를 확인했다. B 예산 0은 Gemma 사고 출력 확인 후 `--reasoning-budget 0 --offline`을 추가한 별도 재측정이다.
- 지연은 스트림 종료까지, TTFT는 처음 비어 있지 않은 생성 델타까지의 시간이다. tok/s와 사용 토큰은 서버가 보고한 값이다.
- VRAM은 `nvidia-smi` 100 ms 샘플의 장치 전체 전용 메모리다. Windows 공유 메모리와 페이징은 여기에 포함되지 않는다. free는 JSON 제약 없음, schema는 JSON 스키마 강제다. P95는 선형 보간으로 계산했다.

### 시스템 지시

```text
Interpret one map command in Korean, English, or Arabic. Output exactly one JSON object with keys intent and target, with no Markdown or explanation.
Intents: SHOW_LAYER (show a layer), HIDE_LAYER (hide a layer), FLY_TO_LAYER (move the camera to a layer), SELECT_BASEMAP (change the base map), OPEN_SERVICE (open a service), SET_ASSET_TYPE (filter facilities), MULTIPLE_ACTIONS (more than one action), UNSUPPORTED (question, prohibition, or unsupported action).
For an explicit target, output {"kind":"named","text":"exact words from the user's sentence"}. Candidate names help identify targets. Keep the user's original spelling and omit surrounding grammatical particles. For a previous layer, use {"kind":"previous_layer","text":"exact reference"}. For a missing target, MULTIPLE_ACTIONS or UNSUPPORTED, use {"kind":"none"}. Never output a candidate ID.
```

## 모델 로드와 VRAM

| 모델 | 시작 사용 / 여유 (MiB) | 로드 시간 (초) | 로드 직후 / 로드 중 최대 (MiB) | 전체 최대 (MiB) | 오프로드 또는 오류 |
| --- | ---: | ---: | ---: | ---: | --- |
| A | 5518 / 2507 | 60.00 | 7665 / 7670 | 7678 | 보조 로그에서 33/33 확인 |
| B | 4148 / 3877 | 17.76 | 7217 / 7252 | 7578 | 보조 로그에서 43/43 확인 |
| B 예산 0 | 3852 / 4173 | 2.35 | 7078 / 7078 | 7173 | B와 같은 GPU 오프로드 인자 |

모델 A 명령

```text
D:\dt-cloud\dt-ai-assistant\.ai-poc\llama-cpp\b13056-cuda-12.4-x64\llama-server.exe -m D:\dt-cloud\dt-ai-assistant\.ai-poc\llm-gguf\Qwen3.5-4B-Q4_K_M.gguf --host 127.0.0.1 --port 53395 -ngl 99 -c 4096 -np 1 --fit off --reasoning off --no-webui --no-mmproj --no-warmup --no-cache-prompt
```

모델 B 명령

```text
D:\dt-cloud\dt-ai-assistant\.ai-poc\llama-cpp\b13056-cuda-12.4-x64\llama-server.exe -m D:\dt-cloud\dt-ai-assistant\.ai-poc\llm-gguf\gemma-4-E4B-it-Q4_K_M.gguf --host 127.0.0.1 --port 51223 -ngl 99 -c 4096 -np 1 --fit off --reasoning off --no-webui --no-mmproj --no-warmup --no-cache-prompt
```

모델 B 예산 0 명령

```text
D:\dt-cloud\dt-ai-assistant\.ai-poc\llama-cpp\b13056-cuda-12.4-x64\llama-server.exe -m D:\dt-cloud\dt-ai-assistant\.ai-poc\llm-gguf\gemma-4-E4B-it-Q4_K_M.gguf --host 127.0.0.1 --port 55371 -ngl 99 -c 4096 -np 1 --fit off --reasoning off --no-webui --no-mmproj --no-warmup --no-cache-prompt --reasoning-budget 0 --offline
```

원본 수치는 앱이 돌아가는 Windows의 모델별 실제 시작 조건이다. 로드 순서·디스크 캐시·WDDM 사용량이 달라 로드 시간과 총 GPU 사용량을 모델 크기 차이로 해석하지 않는다.

## 전체 요청과 D7

| 모델 | 시작 여유 VRAM (MiB) | 제약 | 성공/요청 | 지연 P50/P95 (초) | TTFT P50/P95 (초) | 생성 중앙값 (tok/s) | 프롬프트 / 출력 토큰 중앙값 (범위) | JSON 유효 | 계약 유효 | 사고 출력 | 요청 최대 VRAM (MiB) | D7 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- | ---: | --- |
| A | 2507 | free | 15/15 | 0.339 / 0.354 | 0.135 / 0.152 | 98.19 | 250 (244~254) / 21 (14~22) | 15/15 | 15/15 | 0/15 | 7642 | 충족 |
| A | 2507 | schema | 15/15 | 0.338 / 0.382 | 0.140 / 0.162 | 97.78 | 250 (244~254) / 21 (14~22) | 15/15 | 15/15 | 0/15 | 7642 | 충족 |
| B | 3877 | free | 15/15 | 0.338 / 0.435 | 0.086 / 0.131 | 82.20 | 257 (256~276) / 21 (20~25) | 15/15 | 15/15 | 0/15 | 7496 | 충족 |
| B | 3877 | schema | 15/15 | 0.989 / 1.607 | 0.157 / 0.217 | 82.52 | 257 (256~276) / 74 (46~121) | 15/15 | 15/15 | 12/15 | 7578 | 충족 |
| B 예산 0 | 4173 | free | 15/15 | 0.367 / 0.431 | 0.093 / 0.117 | 73.51 | 257 (256~276) / 21 (20~25) | 15/15 | 15/15 | 0/15 | 7110 | 충족 |
| B 예산 0 | 4173 | schema | 15/15 | 0.848 / 0.918 | 0.243 / 0.268 | 69.02 | 257 (256~276) / 50 (29~54) | 15/15 | 15/15 | 0/15 | 7110 | 충족 |

## 아랍어 행 별도 보기

| 모델 | 시작 여유 VRAM (MiB) | 제약 | 성공/요청 | 지연 P50/P95 (초) | TTFT P50/P95 (초) | 생성 중앙값 (tok/s) | 프롬프트 / 출력 토큰 중앙값 (범위) | JSON 유효 | 계약 유효 | 사고 출력 | 요청 최대 VRAM (MiB) | D7 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- | ---: | --- |
| A | 2507 | free | 3/3 | 0.333 / 0.353 | 0.132 / 0.152 | 99.47 | 254 (254~254) / 21 (21~21) | 3/3 | 3/3 | 0/3 | 7415 | 충족 |
| A | 2507 | schema | 3/3 | 0.338 / 0.340 | 0.132 / 0.134 | 97.37 | 254 (254~254) / 21 (21~21) | 3/3 | 3/3 | 0/3 | 7415 | 충족 |
| B | 3877 | free | 3/3 | 0.404 / 0.496 | 0.096 / 0.195 | 79.89 | 276 (276~276) / 25 (25~25) | 3/3 | 3/3 | 0/3 | 7488 | 충족 |
| B | 3877 | schema | 3/3 | 1.579 / 1.662 | 0.164 / 0.167 | 82.52 | 276 (276~276) / 121 (121~121) | 3/3 | 3/3 | 3/3 | 7565 | 충족 |
| B 예산 0 | 4173 | free | 3/3 | 0.426 / 0.440 | 0.099 / 0.117 | 73.90 | 276 (276~276) / 25 (25~25) | 3/3 | 3/3 | 0/3 | 7109 | 충족 |
| B 예산 0 | 4173 | schema | 3/3 | 0.914 / 0.926 | 0.264 / 0.271 | 68.48 | 276 (276~276) / 54 (54~54) | 3/3 | 3/3 | 0/3 | 7109 | 충족 |

## 워밍업

| 모델 | 시작 여유 VRAM (MiB) | 지연 (초) | TTFT (초) | tok/s | 프롬프트·출력 토큰 | JSON 유효 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| A | 2507 | 2.082 | 1.971 | 94.39 | 254 / 22 | True |
| B | 3877 | 1.150 | 0.874 | 79.79 | 266 / 23 | True |
| B 예산 0 | 4173 | 1.027 | 0.719 | 72.93 | 266 / 23 | True |

## dev 문장과 응답 (참고)

| 행 ID | 언어 | 사용자 문장 | 후보 이름 5개 | 개발 정답 의도·대상 |
| --- | --- | --- | --- | --- |
| v2v-001 | ko | 도시 외곽도 확인해야 해요. 타이프 정사영상 레이어를 표시해 주세요. | 등고선 · 위성영상 · 타이프 정사영상 · 자산 분석 · 학교 | SHOW_LAYER · 타이프 정사영상 |
| v2v-014 | en | Would you switch off Dammam Parcels until I start the next task? | Contour Lines · Aerial · Dammam Parcels · Asset Analysis · School | HIDE_LAYER · Dammam Parcels |
| v2v-034 | ko | 도로 이름을 볼 거라 배경은 일반 지도로 부탁해. | 등고선 · 위성영상 · 일반 지도 · 자산 분석 · 학교 | SELECT_BASEMAP · 일반 지도 |
| v2v-038 | en | I'm reviewing the shade around the buildings. Could you launch Sunlight Analysis? | Contour Lines · Aerial · Sunlight Analysis · Asset Analysis · School | OPEN_SERVICE · Sunlight Analysis |
| v2v-045 | ar | هل يمكنك ضبط مرشح نوع المرفق في تحليل الأصول على «مستشفيات» فقط؟ | خطوط الكنتور · صور الأقمار الصناعية · مستشفيات · تحليل الأصول · مدرسة | SET_ASSET_TYPE · مستشفيات |

| 모델 | 시작 여유 VRAM (MiB) | 모드 | 행 ID | 응답 (같은 원문은 묶음) | 의도 일치 | 대상 일치 |
| --- | ---: | --- | --- | --- | ---: | ---: |
| A | 2507 | free | v2v-001 | {"intent":"SHOW_LAYER","target":{"kind":"named","text":"타이프 정사영상"}} ×3 | 3/3 | 3/3 |
| A | 2507 | free | v2v-014 | {"intent":"HIDE_LAYER","target":{"kind":"named","text":"Dammam Parcels"}} ×3 | 3/3 | 3/3 |
| A | 2507 | free | v2v-034 | {"intent":"MULTIPLE_ACTIONS","target":{"kind":"none"}} ×3 | 0/3 | 0/3 |
| A | 2507 | free | v2v-038 | {"intent":"OPEN_SERVICE","target":{"kind":"named","text":"Sunlight Analysis"}} ×3 | 3/3 | 3/3 |
| A | 2507 | free | v2v-045 | {"intent":"SET_ASSET_TYPE","target":{"kind":"named","text":"مستشفيات"}} ×3 | 3/3 | 3/3 |
| A | 2507 | schema | v2v-001 | {"intent":"SHOW_LAYER","target":{"kind":"named","text":"타이프 정사영상"}} ×3 | 3/3 | 3/3 |
| A | 2507 | schema | v2v-014 | {"intent":"HIDE_LAYER","target":{"kind":"named","text":"Dammam Parcels"}} ×3 | 3/3 | 3/3 |
| A | 2507 | schema | v2v-034 | {"intent":"MULTIPLE_ACTIONS","target":{"kind":"none"}} ×3 | 0/3 | 0/3 |
| A | 2507 | schema | v2v-038 | {"intent":"OPEN_SERVICE","target":{"kind":"named","text":"Sunlight Analysis"}} ×3 | 3/3 | 3/3 |
| A | 2507 | schema | v2v-045 | {"intent":"SET_ASSET_TYPE","target":{"kind":"named","text":"مستشفيات"}} ×3 | 3/3 | 3/3 |
| B | 3877 | free | v2v-001 | {"intent":"SHOW_LAYER","target":{"kind":"named","text":"타이프 정사영상"}} ×3 | 3/3 | 3/3 |
| B | 3877 | free | v2v-014 | {"intent":"HIDE_LAYER","target":{"kind":"named","text":"Dammam Parcels"}} ×3 | 3/3 | 3/3 |
| B | 3877 | free | v2v-034 | {"intent":"SELECT_BASEMAP","target":{"kind":"named","text":"일반 지도"}} ×3 | 3/3 | 3/3 |
| B | 3877 | free | v2v-038 | {"intent":"OPEN_SERVICE","target":{"kind":"named","text":"Sunlight Analysis"}} ×3 | 3/3 | 3/3 |
| B | 3877 | free | v2v-045 | {"intent":"SET_ASSET_TYPE","target":{"kind":"named","text":"مستشفيات"}} ×3 | 3/3 | 3/3 |
| B | 3877 | schema | v2v-001 | {"intent":"SHOW_LAYER","target":{"kind":"named","text":"타이프 정사영상"}} ×3 | 3/3 | 3/3 |
| B | 3877 | schema | v2v-014 | {<br>  "intent": "HIDE_LAYER",<br>  "target": {<br>    "kind": "named",<br>    "text": "Dammam Parcels"<br>  }<br>} ×3 | 3/3 | 3/3 |
| B | 3877 | schema | v2v-034 | {"intent":"SELECT_BASEMAP","target":{"kind":"named","text":"일반 지도"}} ×3 | 3/3 | 3/3 |
| B | 3877 | schema | v2v-038 | {<br>  "intent": "OPEN_SERVICE",<br>  "target": {<br>    "kind": "named",<br>    "text": "Sunlight Analysis"<br>  }<br>} ×3 | 3/3 | 3/3 |
| B | 3877 | schema | v2v-045 | {<br>  "intent": "SET_ASSET_TYPE",<br>  "target": {<br>    "kind": "named",<br>    "text": "مستشفيات"<br>  }<br>} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | free | v2v-001 | {"intent":"SHOW_LAYER","target":{"kind":"named","text":"타이프 정사영상"}} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | free | v2v-014 | {"intent":"HIDE_LAYER","target":{"kind":"named","text":"Dammam Parcels"}} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | free | v2v-034 | {"intent":"SELECT_BASEMAP","target":{"kind":"named","text":"일반 지도"}} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | free | v2v-038 | {"intent":"OPEN_SERVICE","target":{"kind":"named","text":"Sunlight Analysis"}} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | free | v2v-045 | {"intent":"SET_ASSET_TYPE","target":{"kind":"named","text":"مستشفيات"}} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | schema | v2v-001 | {<br>  "intent": "SHOW_LAYER",<br>  "target": {<br>    "kind": "named",<br>    "text": "타이프 정사영상"<br>  }<br>} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | schema | v2v-014 | {<br>  "intent": "HIDE_LAYER",<br>  "target": {<br>    "kind": "named",<br>    "text": "Dammam Parcels"<br>  }<br>} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | schema | v2v-034 | {"intent":"SELECT_BASEMAP","target":{"kind":"named","text":"일반 지도"}} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | schema | v2v-038 | {<br>  "intent": "OPEN_SERVICE",<br>  "target": {<br>    "kind": "named",<br>    "text": "Sunlight Analysis"<br>  }<br>} ×3 | 3/3 | 3/3 |
| B 예산 0 | 4173 | schema | v2v-045 | {<br>  "intent": "SET_ASSET_TYPE",<br>  "target": {<br>    "kind": "named",<br>    "text": "مستشفيات"<br>  }<br>} ×3 | 3/3 | 3/3 |

## 문제와 한계

- 5개 문장과 같은 문장의 반복이므로 의도·대상 일치는 참고로만 본다. 실제 WDDM 메모리 경쟁에 따라 로드와 지연이 달라질 수 있다.

### 전체 GPU 오프로드 확인

실제 측정과 같은 인자에 `--verbose --offline`만 추가해 모델을 순서대로 다시 로드했다. 이 보조 실행에서는 생성 요청을 보내지 않았다.

- 모델 A /health 준비 True. `0.02.167.287 I load_tensors: offloaded 33/33 layers to GPU`, `0.02.167.293 I load_tensors:   CPU_Mapped model buffer size =   497.31 MiB`, `0.02.167.294 I load_tensors:        CUDA0 model buffer size =  2603.50 MiB`, `0.03.148.058 I llama_kv_cache:      CUDA0 KV buffer size =   128.00 MiB`, `0.03.150.328 I llama_memory_recurrent:      CUDA0 RS buffer size =    50.25 MiB`, `0.03.160.357 I sched_reserve:      CUDA0 compute buffer size =    78.02 MiB`
- 모델 B /health 준비 True. `0.00.943.726 I load_tensors: offloaded 43/43 layers to GPU`, `0.00.943.729 I load_tensors:   CPU_Mapped model buffer size =  1848.00 MiB`, `0.00.943.730 I load_tensors:   CPU_Mapped model buffer size =   360.00 MiB`, `0.00.943.731 I load_tensors:        CUDA0 model buffer size =  2883.51 MiB`, `0.02.013.450 I llama_kv_cache:      CUDA0 KV buffer size =    64.00 MiB`, `0.02.015.532 I llama_kv_cache:      CUDA0 KV buffer size =    40.00 MiB`, `0.02.027.439 I sched_reserve:      CUDA0 compute buffer size =   113.04 MiB`

두 모델 모두 레이어 전체를 CUDA에 오프로드했다. 로그의 CPU 매핑 버퍼는 별도로 존재한다.
- Gemma 스키마 강제 응답의 사고 출력은 처음 12/15, 예산 0 적용 후 0/15이었다. P95는 1.607초에서 0.918초로 낮아졌다. 두 시작 VRAM 조건이 달라 차이를 예산 설정 하나의 효과로 해석하기는 어렵다.
- 모델 A은 VRAM 샘플 677개를 얻었다. 서버 종료 후 장치 사용/여유는 4148/3877 MiB였고, 요청 오류 0건과 출력 상한 도달 0건이 있었다.
- 모델 B은 VRAM 샘플 387개를 얻었다. 서버 종료 후 장치 사용/여유는 4122/3903 MiB였고, 요청 오류 0건과 출력 상한 도달 0건이 있었다.
- 모델 B 예산 0은 VRAM 샘플 201개를 얻었다. 서버 종료 후 장치 사용/여유는 3842/4183 MiB였고, 요청 오류 0건과 출력 상한 도달 0건이 있었다.

## E-11 후보 의견

E-11의 첫 기준 모델로 Qwen 4B를 제안한다. 스키마를 켠 상태의 P95가 0.382초였고 CUDA 모델 버퍼가 약 2,604 MiB였다. Gemma 예산 0은 스키마 P95 0.918초로 D7을 충족했고, 다섯 문장의 참고 비교에서 Qwen이 놓친 한국어 배경 지도 행까지 맞혔다. Gemma는 같은 조건에서 비교할 두 번째 후보로 남긴다. 최종 선택은 더 넓은 dev 결과를 함께 검토한 뒤 사용자가 정한다.
