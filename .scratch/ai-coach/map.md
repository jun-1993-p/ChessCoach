# AI 체스 코치 기획 지도

Label: wayfinder:map

## Destination

본인이 쓸 AI 체스 **코치**의 구현 스펙(`.scratch/ai-coach/spec.md`)이에요. 한 수 설명, 교본 RAG, 대국 복기를 다루고, 더 정할 것 없이 구현을 시작할 수 있어야 해요.

## Notes

- 세션마다 `grilling`, `domain-modeling` 스킬을 쓰고 `GLOSSARY.md`의 용어를 따라요.
- 모든 작업은 `coach-planning` 브랜치에서 해요. `main`에서는 엔진 평가가 진행 중이에요.
- 기획만 해요. 시제품은 결정을 위한 것이고 버려요.
- 지도를 그리며 정한 전제예요.
  - 사용자는 본인 한 명이에요. lichess 불릿 1100대, 블리츠 1400대예요.
  - 코치는 기존 C++/TensorFlow 코드와 분리된 프로그램이에요. ChessCoach는 선택해서 연결하는 엔진이에요.
  - 수의 좋고 나쁨은 체스 엔진이 판단하고, LLM은 근거를 말로 풀어요.
  - LLM은 클라우드의 RTX 5090 한 장에서 돌리는 로컬 모델만 써요. Claude API는 쓰지 않아요.
  - 화면은 내 PC에서 여는 웹 페이지예요. 체스판에 의도를 화살표와 색칠로 표시해요.
  - 입력은 끝난 대국의 lichess 링크나 PGN, 또는 국면 하나(FEN)예요.
  - 처음에는 피드백을 모으기 위해 설명을 아끼지 않아요. 확신이 낮다고 침묵하지 않아요.
  - 가진 교본은 없어요. 공개 자료에서 찾아요.

## Decisions so far

- [RTX 5090에서 돌릴 로컬 LLM 후보](issues/01-local-llm-candidates.md): Raon-1 mini, Gemma 4 26B-A4B, Qwen3.8-27B를 llama.cpp로 직접 비교해요.
- [의도 추출의 선행 연구와 재사용할 도구](issues/02-intent-extraction-prior-art.md): 완성된 도구는 없어요. 전술은 엔진과 규칙으로 뽑고, 조용한 수는 달라진 점만 설명해요. 의도를 고르는 역할은 시제품 뒤에 바꿨어요.
- [교본 RAG에 쓸 자료와 저작권](issues/03-textbook-sources.md): 첫 교본은 *Chess Fundamentals*의 Chessage 판이고, 전술 예시는 lichess 퍼즐이에요. 가공한 교본 자료는 공유하지 않아요.
- [사람 수 예측 모델의 쓸모](issues/04-human-move-model.md): Maia-3를 선택 기능으로 넣어요. 블리츠에는 맞고 불릿에는 약하며, 실수 판정은 체스 엔진이 해요.
- [내가 노린 의도를 알아내는 방법](issues/17-player-intent.md): 한 판에서 중요한 실수 최대 3개만 정답을 보여주기 전에 객관식으로 묻고, 나머지는 추측으로 표시해요.
- [주도권과 공간 우위를 판정하는 방법](issues/16-initiative-and-space.md): 공간 우위는 "공간을 넓히는 폰 수"로 좁히면 쓸 만하고, 주도권은 실험 단계예요. Stockfish의 같은 이름 항목은 뜻이 달라요.
- [개념 태그 목록](issues/07-concept-tags.md): 전술 10개와 전략 8개를 6단계로 나눠 만들어요. 공간을 넓히는 폰 수는 "추측"으로 표시하고, 주도권은 보조 의도에만 써요.
- [교본의 범위와 조각 구조](issues/12-textbook-scope.md): 전술은 Wikibooks와 lichess 퍼즐, 전략은 *Chess Fundamentals*를 써요. 개념 하나를 한 조각으로 만들고 개념 태그로 먼저 걸러요.
- [평가 국면 20~30개 모으기](issues/06-evaluation-positions.md): 본인 블리츠 대국의 실수 30개예요. 30개 가운데 7개는 시간 부족 때문이고, 12개에는 궁금한 점이 적혀 있어요.
- [설명의 형식과 말투](issues/09-explanation-format.md): 한 줄 요약, 내 생각, 놓친 것, 최선의 수가 하는 일, 수순의 순서예요. 노린 의도는 정답 전에, 놓친 이유는 정답 뒤에 물어요.
- [의도 추출이 실제 국면에서 통하는지](issues/08-intent-extraction-prototype.md): 규칙만으로는 16/30이에요. 코드가 엔진으로 둬 봐서 성립하는 후보를 만들고, LLM이 주된 의도를 골라요. 조용한 수는 판에서 달라진 것을 설명해요.
- [복기에서 설명할 순간 고르기](issues/13-review-key-moments.md): 승률이 14%p 이상 떨어진 수를 표시하고 최대 3개를 자세히 다뤄요. 잘 둔 수 1개와 직접 누른 수도 설명해요.
- [화면 구성](issues/15-screen.md): 큰 판과 수 목록, 설명을 나란히 두고 위에 승률 그래프를 붙여요. 좁은 화면에서는 한 단계씩 넘겨요.
- [피드백과 품질 판단 방법](issues/14-feedback-and-quality.md): 틀린 사실 0개, 주된 의도 80%, "이해됐어요" 80%가 합격이에요. 피드백은 규칙과 지시문을 고치는 데 써요.
- [교본이 설명을 낫게 하는지 확인하는 방법](issues/18-textbook-benefit.md): 교본은 별도 칸에만 보여주고, "도움됐어요"가 60%보다 낮으면 접어 둬요.
- [복기 기록의 저장](issues/19-saved-records.md): 내 PC의 SQLite 파일 하나에 버전과 함께 저장하고, 예전 설명은 눌러야 다시 만들어요.
- [체스 엔진 연결 방식](issues/20-engine-interface.md): 고정한 버전의 Stockfish가 판단하고, ChessCoach는 첫 버전 뒤에 두 번째 의견으로 연결해요.
- [구현 순서와 완료 조건](issues/21-build-order.md): 복기의 뼈대, 의도 후보, LLM 설명, 교본, 넓히기 순서예요. `coach/`에 Python으로 만들고, LLM이 없으면 연결을 요구해요. [스펙](spec.md)을 썼고, 1단계는 구현 티켓 22~29로 나눴어요.

## Not yet specified

- LLM이 쓴 설명 글에 근거에 없는 수나 위협이 섞였는지 거르는 방법. 의도의 확인 방법은 정했고, 모델이 정해져야 보여요.

## Out of scope

- 개인 코치(반복되는 약점 진단, 훈련 문제 추천): 복기 기록이 쌓인 뒤 새 기획으로 다뤄요.
- 설명 뒤의 추가 질문 대화: 개발 속도를 위해 미뤄요.
- Claude API를 비롯한 외부 LLM API: RTX 5090 전용으로 정했어요.
- 여러 사용자와 공개 서비스: 첫 사용자가 본인 한 명이에요.
- 진행 중인 대국 분석: 부정행위가 될 수 있어요.
- 기존 ChessCoach 엔진의 수정과 재학습: 코치와 분리했어요.
- 모은 피드백으로 모델을 추가 학습시키는 일: 한 사람의 피드백은 학습에 쓰기에 적어요.
