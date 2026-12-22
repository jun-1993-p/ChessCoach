# 다른 PC에서 평가 이어가기

2026-12-22 기준이에요. GTX 950(2GB) PC에서 티켓 01까지 끝내고 다른 하드웨어로 옮기기로 했어요.

## 지금까지 한 것

| 티켓 | 내용 | 상태 |
| --- | --- | --- |
| 01 | 컨테이너에서 TensorFlow와 GPU 확인 | 완료 ([기록](device-check.md)) |
| 02 | 엔진 빌드와 `ChessCoachTest` 실행 | **다음 작업** |
| 03 | 공개 가중치로 속도 측정과 설정 고정 | 대기 |
| 04 | 문제 풀이 평가 (STS) | 대기 |
| 05 | 예비 대국 | 대기 |
| 06 | 본 대국 100판과 상대 Elo | 대기 |

스펙과 티켓은 [`.scratch/chesscoach-evaluation/`](../.scratch/chesscoach-evaluation/)에 있어요.

## 새 PC 준비

- **NVIDIA GPU**가 필요해요. 신경망의 합성곱이 `channels_first` 형식이라 CPU에서는 실패해요.
- **x86_64** CPU(AVX 지원)가 필요해요.
- **Git**과 **Docker**를 설치해요.
  - Windows: NVIDIA 드라이버와 Docker Desktop(WSL2)
  - Linux: NVIDIA 드라이버, Docker, Docker Compose, NVIDIA Container Toolkit
- 첫 빌드에서 수 GB를 내려받으니 디스크 공간을 넉넉히 둬요.

TensorFlow 2.5.0과 CUDA 11.2는 2021년 버전이라 최신 GPU에서는 동작하지 않을 수 있어요. 특히 RTX 40 시리즈 이후는 확인한 적이 없어요.

## 시작하기

```
git clone https://github.com/jun-1993-p/ChessCoach
cd ChessCoach
docker compose -f evaluation/compose.yaml run --rm --build device-check
```

`evaluation/results/device-check.txt` 끝부분이 아래처럼 나오면 다음으로 넘어가요.

```
GPU usable: True
inference device: GPU
```

- 첫 GPU 연산이 오래 걸리고 `not built with CUDA kernel binaries compatible` 경고가 보이면, TensorFlow가 이 GPU용 커널을 그 자리에서 컴파일하는 중이에요. 끝까지 기다려 보고, 걸린 시간을 기록해요.
- 컨테이너가 뜨지 않거나 `GPU usable: False`면 [GPU 없이 실행하기](device-check.md#gpu-없이-실행하기)로 원인을 남겨요. 의존성 버전을 바꿔야 하면 스펙에 따라 먼저 대안을 정해요.

## 확인한 뒤 고칠 것

GTX 950을 전제로 적은 내용이 남아 있어요.

- [`device-check.md`](device-check.md): 환경 표와 GPU 메모리 값
- [`spec.md`](../.scratch/chesscoach-evaluation/spec.md): "Implementation Decisions"의 GTX 950, "Further Notes"의 Maxwell 위험과 예상 시간
- 티켓 01: 새 PC에서 확인한 결과를 `## Comments`에 덧붙여요.

`device-check`를 실행하면 이 PC의 확인 출력은 덮어써져요. GTX 950 때의 출력은 Git 기록(커밋 `3497e42`)에 남아 있어요.

## 티켓 02 이어가기

Claude Code를 쓴다면 저장소 루트에서 실행해요.

```
/implement .scratch/chesscoach-evaluation/issues/02-build-engine-and-run-tests.md
```

`/implement`, `/code-review`, `/tdd` 스킬은 저장소가 아니라 이전 PC의 `~/.claude/skills/`에 있어요. 새 PC에 없으면 그 폴더를 복사하거나, 티켓 파일을 읽고 진행해 달라고 요청해요.

빌드할 때 참고할 것:

- 저장소의 `base.dockerfile`은 클라우드 도구(`google-cloud-sdk`)를 설치해요. 평가 환경에는 넣지 않기로 했으니 `evaluation/eval.dockerfile`에서 이어가요.
- `eval.dockerfile`에는 TensorFlow만 있어요. 빌드 도구(`meson`, `g++`, protobuf 3.13.0 등)는 아직 없어요. 필요한 목록은 `setup.sh`를 참고해요.
- `requirements-all.txt`의 `tensorflow-text`, `tf-models-official` 등도 아직 설치하지 않았어요.
- 설정과 빌드 파일 밖의 수정이 필요하면 먼저 정해야 해요.
