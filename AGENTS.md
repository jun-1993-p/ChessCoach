# AGENTS.md

## 언어와 말투

- 답변은 한국어로, "~해요" 체를 사용해요.
- 새로 쓰거나 고치는 코드 주석도 한국어 "~해요" 체로 써요.
- 코드 식별자, 명령어, 로그, 오류 메시지는 원문 그대로 둬요.
- 손대지 않는 코드의 기존 영어 주석은 그대로 둬요.

## 코치

`coach/`에서 일할 때는 `coach/README.md`를 먼저 읽어요. 실행, 검사, 화면 확인, 엔진 설치 방법이 있어요.

## Agent skills

### Issue tracker

이슈와 스펙은 `.scratch/<feature-slug>/` 아래의 로컬 마크다운 파일로 관리해요. `docs/agents/issue-tracker.md`를 참고해요.

### Triage labels

기본 라벨 5개(`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`)를 그대로 써요. `docs/agents/triage-labels.md`를 참고해요.

### Domain docs

단일 컨텍스트 구조예요(루트의 `GLOSSARY.md`와 `docs/adr/`). `docs/agents/domain.md`를 참고해요.
