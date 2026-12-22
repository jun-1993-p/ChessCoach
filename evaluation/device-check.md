# 평가 환경의 장치 확인

## 결정

**추론은 GPU(RTX 2080)를 써요.** TensorFlow 2.5.0이 컨테이너에서 GPU를 인식하고, 행렬 곱과 `channels_first` 합성곱이 GPU에서 실제로 실행됐어요.

## 다시 확인하는 명령

저장소 루트에서 실행해요. NVIDIA GPU를 컨테이너에 넘길 수 있는 Docker가 필요해요.

```
docker compose -f evaluation/compose.yaml run --rm --build device-check
```

컨테이너를 다시 빌드하고 확인 출력을 `evaluation/results/device-check.txt`에 덮어써요.

## 확인한 환경 (2026-12-22)

호스트와 CPU 항목은 `docker info`와 Windows에서 따로 확인했고, 나머지는 확인 출력에 있어요.

| 항목 | 값 |
| --- | --- |
| 호스트 | Windows 11, Docker Desktop (Engine 29.10.2, WSL2), 드라이버 621.47 |
| CPU | Intel Xeon E5-2698 v3 (논리 프로세서 32개) |
| 메모리 | 64GB (Docker에 할당된 양은 약 31GB) |
| 컨테이너 | Ubuntu 20.04, Python 3.8.10, CUDA 11.2, cuDNN 8.1 |
| TensorFlow | 2.5.0 |
| GPU | RTX 2080, compute capability 7.5 |
| GPU 메모리 | 전체 8192MiB, 실행 직전 여유 7254MiB, TensorFlow 장치 5913MB |

GPU 메모리는 데스크톱과 나눠 써서 실행할 때마다 달라요.

처음에는 GTX 950(2GB) PC에서 확인했고, 그때의 출력은 커밋 `3497e42`에 남아 있어요.

## 확인 결과

| 연산 | GPU | CPU |
| --- | --- | --- |
| 행렬 곱 | 성공 | 성공 |
| `channels_first`(NCHW) 합성곱 | 성공 | **실패** |

## CPU 대체 경로의 제약

스펙은 GPU를 쓸 수 없으면 CPU로 추론하기로 했지만, **지금 구성으로는 CPU 추론이 안 될 것으로 봐요.** `py/model.py`는 모든 합성곱을 `channels_first`로 만들고, TensorFlow 2.5.0의 CPU 합성곱은 이 형식을 지원하지 않아요.

```
UnimplementedError: The Conv2D op currently only supports the NHWC tensor format on the CPU.
```

확인한 것은 합성곱 연산 하나이고, 공개 가중치를 CPU에서 읽어 실행해 보지는 않았어요. GPU 메모리가 부족해서 CPU로 바꿔야 하면 먼저 대안을 정해야 해요. 신경망 코드를 고치는 방법은 스펙에서 먼저 질문하기로 한 범위예요.

## 로그에서 무시해도 되는 메시지

- `could not open file to read NUMA node`: WSL2 커널에는 NUMA 정보가 없어요.
- `Couldn't invoke ptxas`: 이미지에 `ptxas`가 없어서 드라이버가 대신 컴파일해요. GPU 연산은 성공했어요.

## GPU 없이 실행하기

`device-check`는 GPU를 요구해서 GPU를 넘길 수 없는 PC에서는 컨테이너가 뜨지 않아요. 이때는 아래 명령을 실행해요.

```
docker compose -f evaluation/compose.yaml run --rm --build device-check-cpu
```

출력은 `evaluation/results/device-check-cpu.txt`에 남아요. 원인은 `Could not load dynamic library`와 `failed call to cuInit` 줄에 있어요.

2026-12-22에 GTX 950 PC에서 실행했을 때는 GPU를 넘기지 않아 `libcuda.so.1`을 불러오지 못했고, CPU 합성곱이 실패해 `inference device: none`과 종료 코드 1로 끝났어요.
