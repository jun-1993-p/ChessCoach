# RTX 5090에서 돌릴 로컬 LLM 후보

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: None
Map: [AI 체스 코치 기획 지도](../map.md)

## Question

RTX 5090 한 장(32GB)에서 한국어 체스 설명을 쓸 만한 공개 LLM은 무엇이고, 어떤 추론 서버로 돌려야 하나요?

모델별 메모리(양자화 포함), 한국어 품질, 구조화된 출력, 라이선스, 속도, RTX 5090 지원을 비교하고 시험할 후보 2~3개를 골라요.

## Answer

세 모델을 같은 의도 추출 결과로 직접 비교해요. 모두 Apache 2.0이고, 4비트로 줄이면 LLM이 GPU를 혼자 쓸 때 32GB에 들어가요.

| 모델 | 고른 이유 | 가장 큰 위험 |
| --- | --- | --- |
| Raon-1 mini (KRAFTON) | 비교표에서 한국어 대화 점수가 가장 높아요 (92.7) | KRAFTON이 고친 추론 서버가 필요해요 |
| Gemma 4 26B-A4B QAT | 가장 가벼워요 (14.44GB, 한국어 대화 90.6) | RTX 5090 속도 자료가 없어요 |
| Qwen3.8-27B | 수능 텍스트 문항이 가장 높고 RTX 5090 측정값이 있어요 (한국어 대화 90.1) | 생각 과정이 길면 느려져요 |

- 한국어 점수는 모두 KRAFTON이 잰 값이고 대화 평가는 비공개라, 순위를 그대로 믿지 않고 직접 시험해요.
- 추론 서버는 llama.cpp로 시작해요. Raon-1 mini만 KRAFTON 브랜치로 빌드해요. 느리면 vLLM이나 SGLang으로 옮기고, 이때는 CUDA 13과 드라이버 580 이상이 필요해요.
- 출력 형식을 강제해도 말로 지어낸 수는 막지 못해요. 수는 기호로만 쓰게 해서 코드가 채우고, 문장은 다시 검사해요.
- EXAONE 4.5는 출력물까지 상업적 이용을 금지해서 보류해요.

근거: 로컬 브랜치 `research/local-llm-candidates`(커밋 `6cf9030`)의 `.scratch/ai-coach/research/local-llm-candidates.md`
