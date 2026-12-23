"""대국 하나를 뒤에서 분석해요. 진행 상황을 언제든 읽고 멈출 수 있어요."""

import asyncio
import contextlib
import threading
import time
import traceback
from collections import deque
from dataclasses import replace
from itertools import pairwise
from typing import Any, Literal

import chess
import chess.engine

from server.engine import Engine, EngineFailed, Evaluation
from server.games import Game, Move
from server.moments import Moment, pick, target_square
from server.questions import Answer, possible_aims, read_answer

MISTAKE = 140
"""내 승률이 한 번에 이만큼(천분율) 이상 떨어진 수가 실수예요."""
ONLY_GOOD = 140
"""두 번째로 좋은 수의 승률이 이만큼(천분율) 이상 낮으면 유일하게 좋은 수예요."""
ASK_FIRST = "먼저 질문에 답하거나 건너뛰어 주세요."

State = Literal["running", "done", "stopped", "failed"]


class NotYet(Exception):
    """아직 최선의 수를 보여줄 수 없는 이유예요."""


class Analysis:
    def __init__(self, game: Game, color: chess.Color, engine: Engine, answers: dict[int, Answer]) -> None:
        self._game = game
        self._color = color
        self._engine = engine
        self._answers = answers
        """몇 번째 수에 한 답인지예요. 다시 분석해도 남게 대국마다 하나를 함께 써요."""
        self._engine_name: str | None = None
        self._boards = _boards(game)
        self._evaluations: list[Evaluation | None] = [None] * len(self._boards)
        self._without_best: dict[int, Evaluation] = {}
        """내가 최선의 수를 뒀을 때, 그 수를 빼고 본 평가예요. 열쇠는 그 수가 몇 번째 수인지예요."""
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
            # 일부만 보고 고르면 분석이 이어질 때 바뀌어요. 끝난 뒤에만 골라요.
            "moments": self._moments_with_aims(wins) if state == "done" else None,
            "seconds": round(seconds, 1),
            "engine": self._engine_name,
            "nodes": self._engine.nodes,
        }

    def lines(self, ply: int) -> dict[str, list[Move]] | None:
        """실수 대신 둘 최선의 수부터의 수순과, 내 수 다음의 수순이에요. `ply`가 실수가 아니면 None이에요."""
        if self._state != "done":
            raise NotYet("분석이 끝나면 볼 수 있어요.")  # 물어봐야 하는 실수인지 아직 몰라요.
        if ply not in (mistake for mistake, _ in self._mistakes(self._wins())):
            return None
        if ply in self._picked() and ply not in self._answers:
            raise NotYet(ASK_FIRST)
        return {"best": self._line(ply - 1), "played": self._line(ply)}

    def answer(self, ply: int, value: dict[str, Any]) -> Answer | None:
        """최선의 수를 보기 전의 답을 남겨요. 이미 답했으면 처음 답을 지켜요. 자세히 볼 실수가 아니면 None이에요."""
        if ply not in self._picked():
            return None
        return self._answers.setdefault(ply, read_answer(value, self._aims(ply)))

    def explain_miss(self, ply: int, reason: str) -> Answer | None:
        """최선의 수를 본 뒤에 왜 놓쳤는지 남겨요. 다시 답하면 바뀌어요. 자세히 볼 실수가 아니면 None이에요."""
        if ply not in self._picked():
            return None
        if ply not in self._answers:
            raise NotYet(ASK_FIRST)
        self._answers[ply] = answer = replace(self._answers[ply], reason=reason)
        return answer

    def _picked(self) -> set[int]:
        """자세히 볼 실수가 몇 번째 수인지예요. 분석이 끝나지 않았으면 비어 있어요."""
        if self._state != "done":
            return set()
        return {mistake["ply"] for mistake in self._moments(self._wins())["mistakes"] if mistake["order"] is not None}

    def _line(self, ply: int) -> list[Move]:
        evaluation = self._evaluations[ply]
        board = self._boards[ply].copy(stack=False)
        line: list[Move] = []
        # 아직 답하지 않은 실수를 두기 전의 국면이에요. 수순이 여기에 닿으면 그다음 수가 그 실수의 최선의 수예요.
        hidden = {self._boards[mistake - 1].epd() for mistake in self._picked() - self._answers.keys()}
        for move in evaluation.line if evaluation else []:
            if line and board.epd() in hidden:
                break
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

    def _good_moves(self, wins: list[int | None]) -> list[tuple[int, int]]:
        """유일하게 좋은 수마다 몇 번째 수인지와 두 번째로 좋은 수보다 높은 승률(천분율)이에요."""
        found = []
        for ply, other in sorted(self._without_best.items()):
            before, after = wins[ply - 1], wins[ply]
            if before is None or after is None:
                continue
            # 엔진이 한 수 뒤에야 나쁜 점을 볼 수 있어서, 두기 전과 둔 뒤의 승률 중 낮은 쪽으로 비교해요.
            gap = min(before, after) - self._win(other)
            if gap >= ONLY_GOOD:
                found.append((ply, gap))
        return found

    def _moments(self, wins: list[int | None]) -> dict[str, Any]:
        return pick(
            [self._moment(ply, drop, wins) for ply, drop in self._mistakes(wins)],
            [self._moment(ply, gap, wins) for ply, gap in self._good_moves(wins)],
        )

    def _moments_with_aims(self, wins: list[int | None]) -> dict[str, Any]:
        """자세히 볼 실수에는 물어볼 노린 의도의 후보(`aims`)도 붙여요."""
        moments = self._moments(wins)
        for mistake in moments["mistakes"]:
            mistake["aims"] = [] if mistake["order"] is None else self._aims(mistake["ply"])
        return moments

    def _aims(self, ply: int) -> list[dict[str, str]]:
        return possible_aims(self._boards[ply - 1], self._boards[ply].peek())

    def _moment(self, ply: int, change: int, wins: list[int | None]) -> Moment:
        before, evaluation = wins[ply - 1], self._evaluations[ply]
        assert before is not None and evaluation is not None  # 두 국면을 모두 분석한 수만 골라요.
        return Moment(ply, change, before, self._clock_before(ply), target_square(self._boards[ply], evaluation.line))

    def _clock_before(self, ply: int) -> float | None:
        """`ply`수를 두기 전에 남은 시간이 처음 시간의 몇 배인지예요. 모르면 None이에요."""
        time = self._game.time
        if time is None or time.initial == 0:
            return None
        # 기보에는 둔 뒤의 시간만 있어서, 바로 앞의 내 수에 적힌 시간을 봐요.
        clock = self._game.moves[ply - 3].clock if ply > 2 else time.initial
        return None if clock is None else clock / time.initial

    def _is_best(self, ply: int) -> bool:
        evaluation = self._evaluations[ply - 1]
        return evaluation is not None and evaluation.line[:1] == [self._boards[ply].peek()]

    def _wins(self) -> list[int | None]:
        """수마다 둔 뒤의 내 승률(천분율)이에요."""
        return [None if evaluation is None else self._win(evaluation) for evaluation in self._evaluations]

    def _win(self, evaluation: Evaluation) -> int:
        """lichess와 같은 환산식을 써요."""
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
                board = self._boards[ply]
                evaluation = await engine.evaluate(board)
                if ply < len(self._game.moves) and board.turn == self._color:
                    played = self._boards[ply + 1].peek()
                    others = [move for move in board.legal_moves if move != played]
                    # 승률이 이보다 낮으면 두 번째로 좋은 수와 그만큼 차이 날 수 없어요.
                    if others and evaluation.line[0] == played and self._win(evaluation) >= ONLY_GOOD:
                        self._without_best[ply + 1] = await engine.evaluate(board, others)
                # 진행 상황은 이 값으로 세요. 이 국면에서 할 일을 모두 마친 뒤에 채워요.
                self._evaluations[ply] = evaluation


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
