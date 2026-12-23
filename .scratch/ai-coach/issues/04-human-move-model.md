# 사람 수 예측 모델의 쓸모

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: None
Map: [AI 체스 코치 기획 지도](../map.md)

## Question

Maia 계열 모델로 '이 수준에서 흔한 실수인지'를 알 수 있나요?

현재 권장 버전, 라이선스, 실행 요구 사항, lichess 블리츠 1100~1400대에서의 정확도, 시간 방식별 차이를 확인해요.

## Answer

쓸모가 있어요. Maia-3를 첫 버전에 **선택 기능**으로 넣고, 없어도 코치가 동작하게 해요.

- Maia-3는 레이팅별로 각 합법수를 둘 확률을 줘요. 실수인지는 체스 엔진이 먼저 판단해야 해요.
- 블리츠 1400대에는 맞고 불릿 1100대에는 약해요. lichess 블리츠로만 학습했고 남은 시간을 입력받지 않아요.
- 확률은 그 레이팅대가 둘 법한 수를 뜻해요. 본인이 둘 확률, 수의 좋고 나쁨, 실수의 원인으로 읽지 않아요.
- 5M 모델을 CPU에서 돌리는 것부터 시험해요. 속도는 아직 재지 않았어요.
- 라이선스는 AGPL-3.0으로 보이지만 일부 모델 카드가 모호해서, 클라우드 장비에 올리기 전에 확인해요.

근거: 로컬 브랜치 `research/human-move-model`(커밋 `15b5618`)의 `.scratch/ai-coach/research/human-move-model.md`
