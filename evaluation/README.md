# ChessCoach 기력 평가 결과

## 요약

| 항목 | 값 |
| --- | --- |
| **상대 Elo** | **+100 ± 50** (95% 구간 +52 ~ +151, 기준: `UCI_Elo=2850`으로 제한한 Stockfish 13) |
| ChessCoach 승 / 무 / 패 | 40 / 48 / 12 (100판, 64%) |
| 시간패 / 비정상 종료·정지 / 반칙 수 | 0 / 0 / 0 |
| 추정 레이팅 (STS, 참고값) | 2882 (10530 / 15000) |
| NPS | 평균 8507 (국면에 따라 약 4천~1만 5천) |

상대 Elo는 이 하드웨어와 시간 조건에서의 값이에요. 강도를 제한한 Stockfish의 Elo는 근사값이라 2850에 더해서 절대 레이팅으로 읽지 않아요. 추정 레이팅과도 비교하지 않아요.

## 대국 평가

| 색 | 판수 | 승 / 무 / 패 |
| --- | --- | --- |
| 백 | 51 | 27 / 21 / 3 |
| 흑 | 49 | 13 / 27 / 9 |

### Elo 계산

| 방법 | 상대 Elo |
| --- | --- |
| 점수 비율의 로지스틱 환산 (cutechess-cli와 같은 식) | +100 ± 50 |
| BayesElo (저장소의 도구, `mm`, `exactdist`) | +82 |

BayesElo는 무승부와 선수(先手) 이점을 따로 모형에 넣고 사전 분포를 써서 값이 달라요. BayesElo 출력의 `+28 -27`은 엔진별 구간이라 두 엔진 차이의 오차가 아니에요. 위의 대표값은 로지스틱 환산이에요.

### 상대와 조건

| 항목 | 값 |
| --- | --- |
| 상대 | Stockfish 13, `UCI_LimitStrength=true`, `UCI_Elo=2850` |
| 상대 스레드 / 해시 | 1 / 256MiB |
| 시간 | 60초+0.6초, `timemargin` 5000ms |
| 동시 대국 | 1판 |
| Syzygy / 오프닝 북 | 쓰지 않아요 |

100판의 수순은 모두 달라요. 판당 시간은 두 번째 실행에서 평균 247초였어요.

### 두 번에 나눠 실행했어요

| 실행 | 판수 | 승 / 무 / 패 | 기보 |
| --- | --- | --- | --- |
| 2026-12-23 | 9 | 6 / 3 / 0 | `results/full.pgn` |
| 2026-12-24 ~ 25 | 91 | 34 / 45 / 12 | `results/full-part2.pgn` |

첫 실행은 Windows 업데이트가 PC를 다시 시작해서 멈췄어요. 두 번째 실행은 같은 이미지와 설정으로 남은 판을 뒀어요. 끝나지 않은 10번째 대국은 기보에 없고 계산에서도 빠져요. 예비 대국 20판(`pilot.md`)은 합치지 않았어요.

## 하드웨어와 설정

| 항목 | 값 |
| --- | --- |
| 호스트 | Windows 11, Docker Desktop (Engine 29.10.2, WSL2) |
| CPU | Intel Xeon E5-2698 v3 (논리 프로세서 32개) |
| 메모리 | 64GB (Docker에 약 31GB) |
| GPU | RTX 2080 8GB, 추론에 사용, 드라이버 621.47 |
| TensorFlow | 2.5.0 (CUDA 11.2, cuDNN 8.1) |
| 가중치 | 공개 가중치 v1.0.0, `chesscoach1_005600000` (`results/weights.txt`) |
| ChessCoach | `search_threads=2`, `search_parallelism=256`, `Hash=4096` |

자세한 내용은 `device-check.md`, `build.md`, `speed.md`, `sts.md`, `pilot.md`에 있어요.

## 원본 출력

- 기보: `results/full.pgn`, `results/full-part2.pgn`
- cutechess 출력: `results/full.log`, `results/full-part2.log`
- 두 번째 실행의 요약: `results/full-part2-summary.txt`
- BayesElo 입력과 출력: `results/full-bayeselo.input`, `results/full-bayeselo.txt`

## 재현 명령

저장소 루트에서 실행해요.

```
docker compose -f evaluation/compose.yaml build engine-test
docker compose -f evaluation/compose.yaml run --rm install-weights
docker compose -f evaluation/compose.yaml run --rm engine-test
docker compose -f evaluation/compose.yaml run --rm bench 2:256:4096
docker compose -f evaluation/compose.yaml run --rm sts
docker compose -f evaluation/compose.yaml run --rm match full2 --games 100
```

같은 이름의 기보가 있으면 `match`가 실행되지 않으니 다른 이름을 써요. 100판은 약 7시간 걸려요. 대국 결과는 실행할 때마다 달라요.

이번 기보로 BayesElo를 다시 계산하는 명령은 PowerShell 기준이에요.

```
docker run --rm -v "${PWD}/evaluation/results:/r" -w /r --entrypoint bash chesscoach-engine -c "bayeselo < full-bayeselo.input"
```

## 평가 대상이 원본인지 확인

원저작자의 마지막 커밋 `99108a2`와 비교해 `cpp/`와 `py/`에 바뀐 파일이 없어요. 평가를 위해 컨테이너 안에서만 바꾼 설정은 `build.md`에 있어요.

```
git diff --stat 99108a2 -- cpp py
```
