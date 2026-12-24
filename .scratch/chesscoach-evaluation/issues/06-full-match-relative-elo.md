# 06: 본 대국 100판과 상대 Elo

**What to build:** 예비 대국에서 정한 조건으로 100판을 두고, 오차 범위가 있는 상대 Elo를 계산해 평가 결과를 마무리해요.

**Blocked by:** 05

**Status:** ready-for-agent

- [x] 60초+0.6초, 100판을 둬요. 중간에 끊겨도 그때까지의 기보가 남아요.
- [x] 상대 Elo, 오차 범위, 승·무·패, 기준 상대의 설정이 남아요.
- [x] 시간패, 비정상 종료, 반칙 수의 횟수가 남아요.
- [x] `evaluation/`의 요약 문서에 하드웨어, 설정, NPS, 문제 풀이 평가 결과(있으면), 상대 Elo, 재현 명령을 모아요.
- [x] 탐색 로직과 신경망 코드가 바뀌지 않았음을 git 변경 목록으로 확인해요.

## Comments

2026-12-23: 100판 중 9판(6승 3무 0패)을 둔 뒤, 00:37에 Windows 업데이트가 PC를 다시 시작해서 멈췄어요. 기보는 `evaluation/results/full.pgn`이에요.

이어서 하려면 Windows 업데이트를 일시 중지하고 Docker Desktop을 켠 뒤, 저장소 루트에서 남은 91판을 실행해요(약 6시간).

```
docker compose -f evaluation/compose.yaml run -d --rm --name chesscoach-full match full-part2 --games 91
```

끝나면 `full.pgn`과 `full-part2.pgn`을 합쳐 상대 Elo를 계산해요.

2026-12-25: 완료했어요. 남은 91판을 `full-part2`로 두었어요. 합계 40승 48무 12패, 상대 Elo +100 ± 50이고 환경 문제는 없었어요. 결과는 `evaluation/README.md`에 있어요.
