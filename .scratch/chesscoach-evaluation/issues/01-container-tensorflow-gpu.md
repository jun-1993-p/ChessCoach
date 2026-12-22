# 01: 컨테이너에서 TensorFlow와 GPU 확인

**What to build:** Docker 컨테이너(Ubuntu 20.04)에서 TensorFlow 2.5.0을 실행하고, GTX 950을 쓸 수 있는지 확인해요. 추론에 GPU와 CPU 중 무엇을 쓸지 정하고 근거를 남겨요.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [x] 명령 하나로 평가용 컨테이너를 다시 만들 수 있어요.
- [x] 컨테이너 안에서 TensorFlow 버전과 인식된 장치 목록이 출력돼요.
- [x] GPU가 인식되면 작은 연산이 GPU에서 실제로 실행돼요.
- [x] GPU를 쓸 수 없으면 원인을 기록하고 CPU 연산이 되는지 확인해요.
- [x] TensorFlow 2.5.0이 동작하지 않으면 원인을 기록하고 대안을 질문해요. (동작해서 해당 없어요.)
- [x] 결정과 확인 출력이 `evaluation/`에 남아요.

## Comments

2026-12-22: 완료했어요(커밋 `3497e42`). 추론은 GTX 950을 써요. 근거는 `evaluation/device-check.md`에 있어요.

CPU에서는 `channels_first` 합성곱이 실패해서, 지금 구성으로는 CPU 대체 경로가 안 될 것으로 봐요. 03에서 GPU 메모리가 부족하면 먼저 대안을 정해야 해요.

2026-12-22: RTX 2080 PC에서 다시 확인했어요. `GPU usable: True`, `inference device: GPU`예요.
