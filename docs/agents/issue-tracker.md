# 이슈 트래커: 로컬 마크다운

이 저장소의 이슈와 스펙은 `.scratch/` 아래의 마크다운 파일로 관리해요.

## 규칙

- 기능 하나당 디렉터리 하나를 써요: `.scratch/<feature-slug>/`
- 스펙은 `.scratch/<feature-slug>/spec.md`예요.
- 구현 이슈는 티켓마다 `.scratch/<feature-slug>/issues/<NN>-<slug>.md` 파일 하나로 만들고 `01`부터 번호를 매겨요. 여러 티켓을 한 파일에 합치지 않아요.
- 트리아지 상태는 각 이슈 파일 상단의 `Status:` 줄에 기록해요(라벨 문자열은 `triage-labels.md` 참고).
- 댓글과 대화 기록은 파일 끝의 `## Comments` 제목 아래에 덧붙여요.

## 구현 티켓을 끝낼 때

완료 조건을 확인한 것만 체크하고, `Status: resolved`로 바꾸고, 구현하며 정한 것과 남긴 것을 `## Comments`에 날짜와 함께 적어요. 이 변경은 구현과 같은 커밋에 넣어요.

## 스킬이 "publish to the issue tracker"라고 할 때

`.scratch/<feature-slug>/` 아래에 새 파일을 만들어요(디렉터리가 없으면 함께 만들어요).

## 스킬이 "fetch the relevant ticket"이라고 할 때

참조된 경로의 파일을 읽어요. 보통 사용자가 경로나 이슈 번호를 직접 알려줘요.

## Wayfinding 작업

`/wayfinder`가 사용해요. **map** 파일 하나와 티켓마다 하나씩인 **child** 파일로 구성해요.

- **Map**: `.scratch/<effort>/map.md` (Notes / Decisions-so-far / Fog 본문).
- **Child 티켓**: `.scratch/<effort>/issues/NN-<slug>.md`, `01`부터 번호를 매기고 본문에 질문을 적어요. `Type:` 줄에는 티켓 종류(`research`/`prototype`/`grilling`/`task`)를, `Status:` 줄에는 `claimed`/`resolved`를 기록해요.
- **Blocking**: 상단에 `Blocked by: NN, NN` 줄을 둬요. 나열된 파일이 모두 `resolved`면 차단이 풀려요.
- **Frontier**: `.scratch/<effort>/issues/`에서 열려 있고, 차단되지 않았고, 선점되지 않은 파일을 찾아요. 번호가 가장 빠른 것이 우선이에요.
- **Claim**: 작업 전에 `Status: claimed`로 바꾸고 저장해요.
- **Resolve**: `## Answer` 제목 아래에 답을 덧붙이고 `Status: resolved`로 바꾼 뒤, `map.md`의 Decisions-so-far에 요약과 링크를 추가해요.
