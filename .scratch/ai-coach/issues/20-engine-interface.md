# 체스 엔진 연결 방식

Type: grilling
Label: wayfinder:grilling
Status: resolved
Blocked by: 08
Map: [AI 체스 코치 기획 지도](../map.md)

## Question

코치가 체스 엔진에 요구하는 기능은 무엇이고, ChessCoach는 언제 어떤 역할로 연결하나요?

## Answer

**기본 엔진**: 구현할 때의 최신 안정판 Stockfish를 쓰고 버전을 고정해요. 엔진을 올릴 때는 평가 국면을 먼저 다시 돌려요. 시제품은 Stockfish 13을 썼어요.

**요구하는 기능**: UCI로 국면(FEN) 넣기, 탐색량(`nodes`) 정하기, 특정 수만 보기(`searchmoves`), 후보 수 여러 개(`MultiPV`)예요.

**ChessCoach**: 첫 버전을 완성한 뒤 두 번째 의견으로 연결해요. Stockfish와 최선의 수가 다를 때만 보여주고, 실수 판정은 계속 Stockfish가 해요. `cpp/ChessCoachUci/ChessCoachUci.cpp`에는 `fen`, `nodes`, `searchmoves` 처리가 있고 `MultiPV`는 찾지 못했어요. 이미 찾은 수를 빼고 `searchmoves`로 다시 물으면 엔진을 고치지 않고 대신할 수 있어요.
