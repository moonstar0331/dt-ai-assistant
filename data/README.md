# 초기 모델 학습 자료

[v1 보관 폴더](archive/v1/)에는 초기 LoRA 모델의 분할 원본, 학습·보강 파일, 잠긴 T13 최종 평가셋이 있다. 출처와 해시는 [데이터 매니페스트](MANIFEST.md), 재현 명령은 [도구 안내](../tools/README.md#과거-실험-재현)에 있다.

초기 기록에 나오는 루트의 `map-assistant-training-examples.jsonl`과 `data/` 바로 아래 분할·보강 파일은 `data/archive/v1/`에서 같은 이름으로 찾을 수 있다. 지도 명령과 지식 답변 평가 자료의 위치는 [평가 안내](../evaluation/README.md)에 있다. T03, T05처럼 `T`로 시작하는 번호는 초기 PoC의 작업 번호이며, 당시 기록은 `git show 6d11192:docs/archive.md`로 볼 수 있다.
