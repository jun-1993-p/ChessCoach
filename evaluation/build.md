# 엔진 빌드와 테스트

## 결과

**36개 테스트가 모두 통과했어요** (2026-12-22, RTX 2080). 출력은 `evaluation/results/chesscoach-test.txt`에 있어요.

엔진(`ChessCoachUci`), 문제 풀이 평가 도구(`ChessCoachStrengthTest`), 테스트 프로그램(`ChessCoachTest`)이 컨테이너에서 빌드돼요.

## 다시 실행하는 명령

저장소 루트에서 실행해요. 가중치는 한 번만 설치하면 Docker 볼륨 `chesscoach-eval_chesscoach-data`에 남아요.

```
docker compose -f evaluation/compose.yaml build engine-test
docker compose -f evaluation/compose.yaml run --rm install-weights
docker compose -f evaluation/compose.yaml run --rm engine-test
```

## 가중치가 없을 때의 실패

가중치를 설치하기 전에는 `Network.EvaluationColorSymmetry`가 `Missing network weights` 예외를 내고 프로세스가 종료 코드 139로 끝났어요. 이 테스트는 실제 신경망으로 예측해요. 그때의 출력은 `evaluation/results/chesscoach-test-no-weights.txt`에 있어요.

이 테스트를 빼면 나머지 35개가 통과했고, 가중치를 설치한 뒤에는 36개가 모두 통과했어요.

## 저장소의 빌드 구성과 다른 점

수정한 것은 `evaluation/`의 설정과 빌드 파일뿐이에요. 탐색 로직과 신경망 코드는 그대로예요.

- `google-cloud-sdk`를 설치하지 않아요.
- protobuf 3.13.0을 빌드할 때 `make check`를 실행하지 않아요.
- 컨테이너 안에서만 소스의 줄 끝을 CRLF에서 LF로 바꿔요.
- `config.toml`의 `cloud_data_root`를 비워서 클라우드 저장소에 접속하지 않아요.
- `config.toml`의 `allow_uniform`을 `false`로 바꿔서, 가중치를 못 읽으면 균일 예측으로 넘어가지 않고 실패해요.
- `evaluation/requirements.txt`에 `toml`을 추가했어요. 해설 기능에 필요한 `tensorflow-text`, `tf-models-official`은 설치하지 않았어요.
