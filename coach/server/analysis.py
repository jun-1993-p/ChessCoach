"""대국 하나를 뒤에서 분석해요. 진행 상황을 언제든 읽고 멈출 수 있어요."""

import asyncio
import contextlib
import threading
import time
import traceback
from collections import deque
from itertools import pairwise
from typing import Any, Literal

import chess
import chess.engine

from server.engine import Engine, EngineFailed, Evaluation
from server.games import Game, Move

MISTAKE = 140
"""내 승률이 한 번에 이만큼(천분율) 이상 떨어진 수가 실수예요."""

State = Literal["running", "done", "stopped", "failed"]


class Analysis:
    def __init__(self, game: Game, color: chess.Color, engine: Engine) -> None:
        self._color = color
        self._engine = engine
        self._engine_name: str | None = None
        self._boards = _boards(game)
        self._evaluations: list[Evaluation | None] = [None] * len(self._boards)
        self._waiting: deque[int] = deque()
        for ply, board in enumerate(self._boards):
            self._evaluations[ply] = _finished(board, last=ply == len(game.moves))
            if self._evaluations[ply] is None:
                self._waiting.append(ply)
        self._state: State = "running"
        self._error: str | None = None
        self._started = time.monotonic()
        self._seconds: float | None = None
        self._loop = asyncio.new_event_loop()
        # 오류는 `_run`이 모두 알려줘요. 멈출 때 끊긴 탐색이 남기는 "never retrieved" 로그는 숨겨요.
        self._loop.set_exception_handler(lambda loop, context: None)
        self._task = self._loop.create_task(self._evaluate_all())
        self._thread = threading.Thread(target=self._run, name="analysis", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """분석을 멈추고 엔진이 꺼질 때까지 기다려요. 이미 끝났으면 아무 일도 하지 않아요."""
        with contextlib.suppress(RuntimeError):  # 그사이에 분석이 끝나서 루프가 닫혔어요.
            self._loop.call_soon_threadsafe(self._task.cancel)
        self._thread.join()

    def view(self) -> dict[str, Any]:
        # 상태를 먼저 읽어요. 끝났다고 읽었으면 나머지 값도 모두 채워져 있어요.
        state = self._state
        wins = self._wins()
        seconds = self._seconds if self._seconds is not None else time.monotonic() - self._started
        return {
            "state": state,
            "error": self._error,
            "done": sum(win is not None for win in wins),
            "total": len(wins),
            "win": [None if win is None else win / 10 for win in wins],
            "mistakes": [{"ply": ply, "drop": drop / 10} for ply, drop in self._mistakes(wins)],
            "seconds": round(seconds, 1),
            "engine": self._engine_name,
            "nodes": self._engine.nodes,
        }

    def lines(self, ply: int) -> dict[str, list[Move]] | None:
        """실수 대신 둘 최선의 수부터의 수순과, 내 수 다음의 수순이에요. `ply`가 실수가 아니면 None이에요."""
        if ply not in (mistake for mistake, _ in self._mistakes(self._wins())):
            return None
        return {"best": self._line(ply - 1), "played": self._line(ply)}

    def _line(self, ply: int) -> list[Move]:
        evaluation = self._evaluations[ply]
        board = self._boards[ply].copy(stack=False)
        line = []
        for move in evaluation.line if evaluation else []:
            san = board.san(move)
            board.push(move)
            line.append(Move(san, move.uci(), board.fen(), None))
        return line

    def _mistakes(self, wins: list[int | None]) -> list[tuple[int, int]]:
        """실수마다 몇 번째 수인지와 떨어진 승률(천분율)이에요."""
        mistakes = []
        for ply, (before, after) in enumerate(pairwise(wins), start=1):
            if before is None or after is None or self._boards[ply - 1].turn != self._color:
                continue
            # 최선의 수를 두고도 승률이 떨어지면 엔진이 늦게 본 것이에요. 대신 둘 수가 없으니 실수가 아니에요.
            if before - after >= MISTAKE and not self._is_best(ply):
                mistakes.append((ply, before - after))
        return mistakes

    def _is_best(self, ply: int) -> bool:
        evaluation = self._evaluations[ply - 1]
        return evaluation is not None and evaluation.line[:1] == [self._boards[ply].peek()]

    def _wins(self) -> list[int | None]:
        return [self._win(ply) for ply in range(len(self._boards))]

    def _win(self, ply: int) -> int | None:
        """`ply`수를 둔 뒤의 내 승률(천분율)이에요. lichess와 같은 환산식을 써요."""
        evaluation = self._evaluations[ply]
        if evaluation is None:
            return None
        return evaluation.score.pov(self._color).wdl(model="lichess").wins

    def _run(self) -> None:
        state: State = "failed"
        try:
            self._loop.run_until_complete(self._task)
            state = "done"
        except* asyncio.CancelledError:
            state = "stopped"
        except* EngineFailed as errors:
            self._error = str(errors.exceptions[0])
        except* Exception:
            traceback.print_exc()
            self._error = "분석하다가 문제가 생겼어요. 다시 분석해 주세요."
        finally:
            self._loop.close()
            self._seconds = time.monotonic() - self._started
            self._state = state

    async def _evaluate_all(self) -> None:
        async with asyncio.TaskGroup() as group:
            for _ in range(min(self._engine.processes, len(self._waiting))):
                group.create_task(self._evaluate_waiting())

    async def _evaluate_waiting(self) -> None:
        async with self._engine.open() as engine:
            self._engine_name = engine.name
            while self._waiting:
                ply = self._waiting.popleft()
                self._evaluations[ply] = await engine.evaluate(self._boards[ply])


def _boards(game: Game) -> list[chess.Board]:
    """시작 국면부터 수마다의 국면이에요. 엔진이 반복을 알 수 있게 앞에 둔 수도 남겨요."""
    board = chess.Board(game.start)
    boards = [board.copy()]
    for move in game.moves:
        board.push_uci(move.uci)
        boards.append(board.copy())
    return boards


def _finished(board: chess.Board, last: bool) -> Evaluation | None:
    """이미 끝난 국면이면 엔진 대신 결과로 평가해요."""
    if board.is_checkmate():
        return Evaluation(chess.engine.PovScore(chess.engine.Mate(0), board.turn), [])
    # 세 번 반복과 50수는 비기자고 해야 끝나요. 대국이 이어졌으면 끝난 국면이 아니에요.
    if board.is_game_over() or (last and (board.is_repetition(3) or board.is_fifty_moves())):
        return Evaluation(chess.engine.PovScore(chess.engine.Cp(0), board.turn), [])
    return None
