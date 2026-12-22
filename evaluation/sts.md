# 문제 풀이 평가 (STS)

## 결과

| 항목 | 값 |
| --- | --- |
| 문제 수 | 1,500 |
| 점수 | 10530 / 15000 (70.2%) |
| 추정 레이팅 | 2882 |
| 걸린 시간 | 372초 |

**추정 레이팅은 참고값이에요. 대국 평가의 상대 Elo와 비교하지 않아요.** 문제 풀이 점수를 직선식으로 환산한 값이고, 대국으로 잰 기력이 아니에요.

2026-12-22에 한 번 실행한 값이에요. `website/data.html`의 저장소 측정은 11번 재서 중앙값을 써요.

## 환산식

`추정 레이팅 = 445.23 × (점수 / 문제 수) − 242.85`

저장소의 `cpp/ChessCoach/SelfPlay.cpp`가 쓰는 식이고, 출처는 <https://github.com/fsmosca/STS-Rating/blob/master/sts_rating.py>예요.

## 조건

- 문제당 200ms (`-t 200`)
- `search_threads=2`, `search_parallelism=256`, `Hash=4096` (`speed.md`)
- 가중치 `chesscoach1_005600000` (`results/weights.txt`)
- RTX 2080 (`device-check.md`)
- 다른 평가와 동시에 실행하지 않았어요.

## 원본 출력과 재현 명령

- 전체: `results/sts.txt`
- 20문제 축소 실행: `results/sts-limit20.txt` (133 / 200)

저장소 루트에서 실행해요. 가중치 설치는 `build.md`를 참고해요.

```
docker compose -f evaluation/compose.yaml run --rm sts -l 20
docker compose -f evaluation/compose.yaml run --rm sts
```

`sts`는 `results/sts.txt`를 덮어써요.

## 티켓과 다른 점

티켓과 스펙에는 1,499문제라고 되어 있지만, 저장소의 `STS.epd`로 도구를 실행하면 1,500문제를 풀어요.
