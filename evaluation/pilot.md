# 예비 대국

## 결과

| 항목 | 값 |
| --- | --- |
| 판수 | 20 |
| ChessCoach 승 / 무 / 패 | 13 / 6 / 1 (80%) |
| 상대 Elo | +241 ± 159 (20판이라 참고용이에요) |
| 시간패 / 비정상 종료·정지 / 반칙 수 | 0 / 0 / 0 |
| 판당 시간 | 평균 239초 |
| 서로 다른 수순 | 20판 모두 달라요 |

2026-12-22에 실행했어요. 환경 문제는 없었어요.

## 본 대국에 쓸 조건

| 항목 | 값 |
| --- | --- |
| 상대 | Stockfish 13, `UCI_LimitStrength=true`, `UCI_Elo=2850` |
| 상대 스레드 / 해시 | 1 / 256MiB |
| 시간 | 60초+0.6초, `timemargin` 5000ms |
| 동시 대국 | 1판 |
| Syzygy | 쓰지 않아요 |
| 오프닝 북 | 쓰지 않아요 (시작 국면에서 둬요) |
| ChessCoach 설정 | `speed.md` |

`UCI_Elo`는 2850이 최댓값이라 강도를 제한한 상대로는 이보다 높일 수 없어요. 점수가 80%로 한쪽에 치우쳤지만 100판이면 오차가 약 ±65 Elo로 스펙의 예상 범위예요.

**100판은 약 6시간 40분으로 예상해요.**

## 원본 출력과 재현 명령

- 기보: `results/pilot.pgn`
- cutechess 출력: `results/pilot.log`
- 요약: `results/pilot-summary.txt`
- 2판 축소 실행: `results/smoke.pgn`, `results/smoke.log`, `results/smoke-summary.txt` (0승 2무 0패)

저장소 루트에서 실행해요. 같은 이름의 기보가 있으면 실행하지 않으니 다른 이름을 써요.

```
docker compose -f evaluation/compose.yaml run --rm match smoke2 --games 2
docker compose -f evaluation/compose.yaml run --rm match pilot2 --games 20
```
