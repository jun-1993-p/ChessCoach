# 02: 엔진 빌드와 `ChessCoachTest` 실행

**What to build:** 컨테이너에서 ChessCoach 엔진과 평가 도구를 빌드하고, 기존 `ChessCoachTest`를 실행해 빌드를 믿을 수 있는지 확인해요.

**Blocked by:** 01

**Status:** ready-for-agent

- [x] 엔진(UCI), 문제 풀이 평가 도구, 테스트 프로그램이 컨테이너에서 빌드돼요.
- [x] 클라우드 전용 구성 없이 빌드돼요.
- [x] `ChessCoachTest`의 통과와 실패 개수를 `evaluation/`에 남겨요. 실패가 있으면 원인을 적어요.
- [x] 설정과 빌드 파일만 수정했어요. 그 밖의 수정이 필요하면 먼저 질문해요.

## Comments

2026-12-22: 완료했어요. 36개 테스트가 모두 통과했어요. 근거는 `evaluation/build.md`에 있어요.
