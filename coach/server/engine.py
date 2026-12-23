"""UCI 체스 엔진으로 국면의 평가와 수순을 얻어요."""

import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path

import chess
import chess.engine

STOCKFISH = Path(__file__).parents[1] / "engine" / "stockfish" / "stockfish-windows-x86-64-universal.exe"
HASH_MIB = 64
SHORT_LINE = 4


class EngineFailed(Exception):
    """엔진을 쓸 수 없어요. 사용자에게 그대로 보여줄 수 있어요."""


@dataclass(frozen=True)
class Evaluation:
    score: chess.engine.PovScore
    line: list[chess.Move]
    """이 국면에서 양쪽이 가장 잘 두는 수순이에요. 첫 수가 최선의 수예요."""


@dataclass(frozen=True)
class Engine:
    command: list[str] = field(default_factory=lambda: [str(STOCKFISH)])
    nodes: int = 1_500_000
    timeout: float = 120
    """엔진이 켜지거나 한 국면에 답할 때까지 기다리는 시간(초)이에요. 탐색량은 `nodes`로만 정해요."""
    processes: int = max(1, min(4, (os.cpu_count() or 1) // 2))
    """엔진 하나는 스레드 하나만 써요. 그래야 다시 분석해도 결과가 같아요."""

    @asynccontextmanager
    async def open(self) -> AsyncIterator[EngineProcess]:
        try:
            async with asyncio.timeout(self.timeout):
                transport, protocol = await chess.engine.popen_uci(self.command)
        except TimeoutError:
            raise EngineFailed("체스 엔진이 켜지지 않아요. 다시 분석해 주세요.") from None
        except FileNotFoundError:
            raise EngineFailed("체스 엔진을 찾을 수 없어요. coach/README.md를 보고 Stockfish를 내려받아 주세요.") from None
        except (OSError, chess.engine.EngineError):
            raise EngineFailed("체스 엔진을 켤 수 없어요. coach/README.md를 보고 Stockfish를 다시 내려받아 주세요.") from None
        try:
            if "Hash" in protocol.options:
                await protocol.configure({"Hash": HASH_MIB})
            yield EngineProcess(protocol, self)
        except chess.engine.EngineTerminatedError:
            raise EngineFailed("분석하다가 체스 엔진이 꺼졌어요. 다시 분석해 주세요.") from None
        except chess.engine.EngineError:
            raise EngineFailed("체스 엔진의 답을 읽을 수 없어요. 다시 분석해 주세요.") from None
        finally:
            transport.close()
            await protocol.returncode


class EngineProcess:
    def __init__(self, protocol: chess.engine.UciProtocol, settings: Engine) -> None:
        self.name = protocol.id.get("name", "이름 없는 엔진")
        self._protocol = protocol
        self._settings = settings

    async def evaluate(self, board: chess.Board, moves: list[chess.Move] | None = None) -> Evaluation:
        """`moves`를 주면 그 가운데에서만 최선의 수를 찾아요."""
        try:
            async with asyncio.timeout(self._settings.timeout):
                return await self._search(board, moves)
        except TimeoutError:
            raise EngineFailed("체스 엔진이 답하지 않아요. 다시 분석해 주세요.") from None

    async def _search(self, board: chess.Board, moves: list[chess.Move] | None) -> Evaluation:
        # 국면마다 새 대국으로 알려서 엔진이 앞에서 본 것을 잊게 해요. 분석하는 순서가 결과를 바꾸지 않아요.
        limit = chess.engine.Limit(nodes=self._settings.nodes)
        analysis = await self._protocol.analysis(board, limit, game=object(), root_moves=moves)
        found: Evaluation | None = None
        async for info in analysis:
            score, line = info.get("score"), info.get("pv")
            # 노드를 다 쓰면 마지막 깊이의 점수는 "이보다 높거나 낮다"는 값일 수 있어요. 확정된 점수만 써요.
            if score is None or not line or "lowerbound" in info or "upperbound" in info:
                continue
            # 마지막 깊이의 수순이 잘렸으면 같은 첫 수의 앞 깊이 수순을 써요.
            if found and len(line) < SHORT_LINE and not score.is_mate() and found.line[0] == line[0] and len(found.line) > len(line):
                line = found.line
            found = Evaluation(score, line)
        if found is None:
            raise chess.engine.EngineError("no exact score")
        return found
