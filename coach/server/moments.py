"""실수와 잘 둔 수 가운데 자세히 볼 수를 골라요."""

from dataclasses import dataclass
from typing import Any

import chess

MAX_MISTAKES = 3
DECIDED = 900
"""두기 전 내 승률(천분율)이 이보다 높으면 이미 크게 이긴 국면이에요.

크게 진 국면(100 미만)은 따로 보지 않아요. 거기서는 승률이 실수만큼(140) 떨어질 수 없어요.
"""
HURRIED = 0.1
"""남은 시간이 처음 시간의 이 비율보다 적으면 시간이 거의 없는 수예요."""


@dataclass(frozen=True)
class Moment:
    ply: int
    change: int
    """실수면 이 수로 떨어진 내 승률이고, 잘 둔 수면 두 번째로 좋은 수보다 높은 승률이에요(천분율)."""
    before: int
    """두기 전의 내 승률(천분율)이에요."""
    clock: float | None
    """두기 전에 남은 시간이 처음 시간의 몇 배인지예요. 기보에 시간이 없으면 None이에요."""
    target: chess.Square | None
    """이 수 뒤에 상대가 노리는 칸이에요. 잡히는 기물이 없으면 None이에요."""

    @property
    def decided(self) -> bool:
        return self.before > DECIDED

    @property
    def hurried(self) -> bool:
        return self.clock is not None and self.clock < HURRIED

    @property
    def rank(self) -> tuple[bool, bool, int]:
        """작을수록 먼저 봐요."""
        return self.decided, self.hurried, -self.change


def pick(mistakes: list[Moment], good: list[Moment]) -> dict[str, Any]:
    """실수마다 몇 번째로 볼지(`order`)와 어느 실수와 원인이 같은지(`same_as`)를 정하고, 잘 둔 수를 하나까지 골라요.

    자세히 보지 않는 실수의 `order`는 None이에요. 뒤로 미룬 이유는 `decided`(이미 크게 이겼어요)와
    `hurried`(시간이 거의 없었어요)예요.
    """
    same = _same_causes(mistakes)
    chosen = sorted((moment for moment in mistakes if moment.ply not in same), key=lambda moment: moment.rank)[:MAX_MISTAKES]
    orders = {moment.ply: order for order, moment in enumerate(chosen, start=1)}
    best = min(good, key=lambda moment: moment.rank, default=None)
    return {
        "good": best and {"ply": best.ply, "gap": best.change / 10},
        "mistakes": [
            {
                "ply": moment.ply,
                "order": orders.get(moment.ply),
                "same_as": same.get(moment.ply),
                "decided": moment.decided,
                "hurried": moment.hurried,
            }
            for moment in mistakes
        ],
    }


def target_square(board: chess.Board, line: list[chess.Move]) -> chess.Square | None:
    """상대가 둘 차례인 국면의 수순에서 내 기물이 처음 잡히는 칸이에요."""
    board = board.copy(stack=False)
    opponent = board.turn
    for move in line:
        if board.turn == opponent and board.is_capture(move):
            return move.to_square
        board.push(move)
    return None


def _same_causes(mistakes: list[Moment]) -> dict[int, int]:
    """바로 앞의 내 수도 실수였고 상대가 노리는 칸이 같으면, 그 묶음의 첫 실수를 가리켜요."""
    same: dict[int, int] = {}
    before: Moment | None = None
    for moment in mistakes:
        if before and moment.ply == before.ply + 2 and moment.target is not None and moment.target == before.target:
            same[moment.ply] = same.get(before.ply, before.ply)
        before = moment
    return same
