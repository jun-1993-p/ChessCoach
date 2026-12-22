# 03: 공개 가중치로 속도 측정과 설정 고정

**What to build:** 공개 가중치 v1.0.0을 설치해 엔진이 실제로 수를 두게 하고, 짧은 속도 측정으로 이 PC의 설정값을 정해요.

**Blocked by:** 02

**Status:** ready-for-agent

- [x] 공개 가중치의 크기와 해시를 기록해요. 가중치 파일은 저장소에 넣지 않아요.
- [x] 엔진이 UCI로 주어진 국면에서 합법적인 수를 돌려줘요.
- [x] 균일 가중치가 아니라 공개 가중치를 읽었음을 확인해요.
- [x] 탐색 스레드, 병렬도, 예측 배치 크기, 캐시 크기를 바꿔 NPS를 비교하고, 메모리 부족 없이 쓸 값을 정해요.
- [x] 정한 설정, NPS, 하드웨어, GPU/CPU 사용 여부를 `evaluation/`에 남겨요.
- [x] CPU 추론을 쓰게 되면 대국 평가 전에 예상 속도를 알리고 진행 여부를 질문해요. (GPU를 써서 해당 없어요.)

## Comments

2026-12-22: 완료했어요. 설정과 측정값은 `evaluation/speed.md`, 가중치 기록은 `evaluation/results/weights.txt`에 있어요. UCI에서는 `search_parallelism`이 예측 배치 크기라서 `prediction_batch_size`는 따로 재지 않았어요.
