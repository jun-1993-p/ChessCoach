# 체스 코치

둔 수의 **의도**를 설명하는 코치예요. 스펙은 [`.scratch/ai-coach/spec.md`](../.scratch/ai-coach/spec.md)에 있어요.

[uv](https://docs.astral.sh/uv/)가 필요해요. 명령은 `coach/`에서 실행해요.

```
uv run python -m server     # 코치를 켜고 브라우저를 열어요
uv run python -m tests      # 타입 검사와 테스트를 돌려요
```

## 체스 엔진

분석에는 [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19)를 써요. 저장소에는 없으니 `coach/`의 PowerShell에서 한 번 내려받아요(약 78 MiB, 풀면 약 98 MiB).

```
$zip = "engine/stockfish.zip"
New-Item -ItemType Directory -Force engine
Invoke-WebRequest https://github.com/official-stockfish/Stockfish/releases/download/sf_19/stockfish-windows-x86-64-universal.zip -OutFile $zip
(Get-FileHash $zip).Hash -eq "3c8bf1f9ea66a09350a40df4f632288285ac206d99f33ab5842c408fc30b48a7"   # True여야 해요
Expand-Archive $zip engine
Remove-Item $zip
```

다른 곳에 있는 UCI 엔진은 `uv run python -m server --engine <경로>`로 써요. 버전을 올릴 때는 `server/engine.py`의 경로와 이 문서를 함께 고치고 평가 국면을 다시 돌려요.
