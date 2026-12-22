# 속도 측정과 설정

## 정한 설정

| 설정 | 값 | 저장소 기본값 |
| --- | --- | --- |
| `search_threads` | 2 | 8 |
| `search_parallelism` | 256 | 256 |
| `Hash` (예측 캐시, MiB) | 4096 | 8192 |

`eval.dockerfile`이 `config.toml`에 이 값을 넣어서 모든 평가가 똑같이 써요. 추론은 GPU(RTX 2080)를 써요. 하드웨어는 `device-check.md`에 있어요.

UCI 탐색에서는 `search_parallelism`이 한 번에 예측하는 배치 크기예요. `prediction_batch_size`는 자가 대국에서 쓰는 값이라 바꾸지 않았어요.

## 측정 방법

설정마다 `ChessCoachUci`를 새로 띄우고, 첫 탐색은 버린 뒤 세 국면을 10초씩 탐색해 NPS를 평균했어요. 탐색에서 나온 수는 Stockfish의 perft로 합법인지 확인했어요. 원본 값은 `results/speed.txt`에 있어요.

## 결과 (`Hash=4096`)

| 스레드 \ 병렬도 | 128 | 256 | 512 |
| --- | --- | --- | --- |
| 1 | 6902 | 7992 | 8248 |
| 2 | 7875 | **8507** | 8637 |
| 4 | 7515 | 7883 | 5881 |

`2 × 256`에서 캐시를 1024, 4096, 8192MiB로 바꿨을 때는 8700, 8389, 8468이었어요. 같은 설정을 다시 재도 1% 남짓 달라서, 이 차이는 측정 오차로 봤어요.

`2 × 512`는 평균이 1.5% 높지만 국면 하나에서 3737로 떨어졌고 GPU 메모리를 7315MiB까지 썼어요. 그래서 `2 × 256`을 골랐어요. 모든 조합에서 메모리 부족은 없었어요.

국면에 따라 NPS가 4천에서 1만 5천까지 차이가 나요.

## 다시 재는 명령

인자는 `threads:parallelism:hash_mib`예요. 결과는 `results/speed.txt`에 이어 붙여요.

```
docker compose -f evaluation/compose.yaml run --rm bench 2:256:4096
```
