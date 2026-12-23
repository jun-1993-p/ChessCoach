# lichess 링크와 FEN으로 시작하기

Status: resolved
Blocked by: 22
Spec: [AI 체스 코치](../spec.md)

## What to build

lichess 대국 링크나 FEN을 넣어도 복기를 시작해요. 대국 하나는 `/game/export/{id}`로 로그인 없이 받아요.

## Acceptance criteria

- [x] 링크를 넣으면 수순과 남은 시간을 읽어요
- [x] 색이 붙은 링크(`/black`)와 수 번호가 붙은 링크도 읽어요
- [x] 내가 어느 색인지 링크에서 알 수 없으면 골라요
- [x] 끝나지 않은 대국은 거절하고 이유를 알려줘요
- [x] 아이디를 저장하거나 로그에 남기지 않아요
- [x] FEN을 넣으면 그 국면 하나를 보여줘요
- [x] 받지 못하면 PGN을 붙여 넣으라고 안내해요

## Comments

2026-12-23: `coach-stage-1` 브랜치에서 구현했어요.

- 입력 칸 하나에 링크, PGN, FEN을 넣으면 서버가 알아서 구분해요.
- 내 대국 주소에 붙는 비밀 4글자는 lichess에 보내지 않아요.
- 끝나지 않은 대국은 PGN의 `Result`가 `*`인지로 구분해요. `Result`가 없는 PGN은 끝났는지 알 수 없어서 받아요.
- 테스트는 lichess 대역으로 해요. 실제 lichess의 공개 대국 하나도 브라우저에서 확인했어요.
