# lichess 링크와 FEN으로 시작하기

Status: ready-for-agent
Blocked by: 22
Spec: [AI 체스 코치](../spec.md)

## What to build

lichess 대국 링크나 FEN을 넣어도 복기를 시작해요. 대국 하나는 `/game/export/{id}`로 로그인 없이 받아요.

## Acceptance criteria

- [ ] 링크를 넣으면 수순과 남은 시간을 읽어요
- [ ] 색이 붙은 링크(`/black`)와 수 번호가 붙은 링크도 읽어요
- [ ] 내가 어느 색인지 링크에서 알 수 없으면 골라요
- [ ] 끝나지 않은 대국은 거절하고 이유를 알려줘요
- [ ] 아이디를 저장하거나 로그에 남기지 않아요
- [ ] FEN을 넣으면 그 국면 하나를 보여줘요
- [ ] 받지 못하면 PGN을 붙여 넣으라고 안내해요
