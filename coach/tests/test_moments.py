"""자세히 볼 수를 고르는 규칙이에요. 승률은 엔진 대역의 점수를 lichess의 환산식으로 바꾼 값이에요.

백의 점수가 0이면 50.0%, -200이면 32.4%, -300이면 24.9%, -400이면 18.7%, -500이면 13.7%예요.
"""

from typing import Any

import chess

from tests.client import Client
from tests.fakes import FakeEngine

QUIET = "a3 a6 b3 b6 c3 c6 d3 d6 e3 e6 f3 f6"


def _analyse(coach: Client, engine: FakeEngine, sans: str, scores: dict[int, int], lines: dict[int, str] | None = None, headers: str = "") -> Any:
    """`sans`를 두고 백으로 분석해요.

    `scores`는 몇 번째 수를 둔 뒤의 백의 점수예요. 적지 않으면 0이에요.
    `lines`는 그 뒤의 수순이에요. 적지 않으면 실제로 둔 수가 아닌 아무 수예요.
    """
    board = chess.Board()
    played: list[str] = []
    for ply, san in enumerate([*sans.split(), None]):
        move = board.parse_san(san) if san else None
        line = (lines or {}).get(ply) or next(other.uci() for other in board.legal_moves if other != move)
        score = scores.get(ply, 0) * (1 if board.turn == chess.WHITE else -1)
        engine.answer(" ".join(played), f"score cp {score} pv {line}")
        if move:
            board.push(move)
            played.append(move.uci())
    return coach.analyse(f"{headers}\n\n{sans}")


def _picked(analysis: Any) -> list[int]:
    """자세히 볼 실수를 고른 순서대로 알려줘요."""
    chosen = [mistake for mistake in analysis["moments"]["mistakes"] if mistake["order"] is not None]
    return [mistake["ply"] for mistake in sorted(chosen, key=lambda mistake: mistake["order"])]


def test_승률이_크게_떨어진_순서로_실수를_3개까지_골라요(coach: Client, engine: FakeEngine) -> None:
    analysis = _analyse(coach, engine, QUIET, {1: -200, 5: -400, 7: -300, 11: -500})

    assert [mistake["ply"] for mistake in analysis["moments"]["mistakes"]] == [1, 5, 7, 11]
    assert _picked(analysis) == [11, 5, 7]


def test_이어진_내_수에서_같은_칸을_노리게_한_실수는_처음_것으로_묶여요(coach: Client, engine: FakeEngine) -> None:
    # 1, 3, 5번째 수 뒤에는 흑이 결국 e4에서 백의 기물을 잡아요. 7번째 수 뒤에는 d4에서 잡아요.
    lines = {1: "d7d5 a2a3 d5e4", 3: "d5e4", 5: "d5e4", 7: "c5d4"}
    analysis = _analyse(coach, engine, "e4 d5 h3 Nf6 a3 c5 d4 e6", {1: -200, 3: -500, 5: -400, 7: -300}, lines)

    assert [mistake["same_as"] for mistake in analysis["moments"]["mistakes"]] == [None, 1, 1, None]
    assert _picked(analysis) == [7, 1]


def test_사이에_잘_둔_수가_있으면_같은_칸이라도_따로_봐요(coach: Client, engine: FakeEngine) -> None:
    analysis = _analyse(coach, engine, "e4 d5 h3 Nf6 a3 c5", {1: -200, 5: -300}, {1: "d7d5 a2a3 d5e4", 5: "d5e4"})

    assert [mistake["same_as"] for mistake in analysis["moments"]["mistakes"]] == [None, None]


def test_잡히는_기물이_없으면_같은_원인으로_보지_않아요(coach: Client, engine: FakeEngine) -> None:
    # 3번째 수 뒤의 수순에서는 백만 기물을 잡아요. 상대가 노린 칸이 아니에요.
    analysis = _analyse(coach, engine, "e4 d5 h3 Nf6 a3 c5", {1: -200, 3: -300, 5: -400}, {3: "a7a6 e4d5", 5: "a7a6 e4d5"})

    assert [mistake["same_as"] for mistake in analysis["moments"]["mistakes"]] == [None, None, None]


def test_이미_크게_이긴_뒤의_실수는_뒤로_밀려요(coach: Client, engine: FakeEngine) -> None:
    # 두기 전 승률이 3번째 수는 97.5%, 7번째 수는 89.8%예요. 3번째 수가 가장 크게 떨어지지만 뒤로 밀려요.
    # 두기 전 승률이 10%보다 낮으면 14%p가 떨어질 수 없어서, 크게 진 뒤에는 실수가 없어요.
    scores = {2: 1000, 3: -1000, 5: -200, 6: 590, 7: -500, 9: -300}
    analysis = _analyse(coach, engine, QUIET, scores)

    assert [mistake["decided"] for mistake in analysis["moments"]["mistakes"]] == [True, False, False, False]
    assert _picked(analysis) == [7, 9, 5]


def test_먼저_볼_실수가_모자라면_뒤로_밀린_실수도_골라요(coach: Client, engine: FakeEngine) -> None:
    analysis = _analyse(coach, engine, QUIET, {2: 1000, 3: -1000, 5: -200})

    assert _picked(analysis) == [5, 3]


CLOCKS = "1. a3 {[%clk 0:05:00]} a6 2. b3 {[%clk 0:00:30]} b6 3. c3 {[%clk 0:00:29]} c6 4. d3 {[%clk 0:00:20]} d6"
"""괄호 안은 그 수를 둔 뒤에 남은 시간이에요."""


def test_시간이_거의_없을_때_둔_실수는_뒤로_밀려요(coach: Client, engine: FakeEngine) -> None:
    # 5분 대국의 10%는 30초예요. 두기 전에 5번째 수는 30초, 7번째 수는 29초가 남아 있었어요.
    # 3번째 수는 오래 생각해서 30초가 남았을 뿐, 급하게 둔 수가 아니에요.
    _analyse(coach, engine, "a3 a6 b3 b6 c3 c6 d3 d6", {1: -200, 3: -300, 5: -400, 7: -500})

    analysis = coach.analyse(f'[TimeControl "300+3"]\n\n{CLOCKS}')

    assert [mistake["hurried"] for mistake in analysis["moments"]["mistakes"]] == [False, False, False, True]
    assert _picked(analysis) == [5, 3, 1]


def test_남은_시간이나_시간_설정이_없으면_시간으로_미루지_않아요(coach: Client, engine: FakeEngine) -> None:
    without_clocks = _analyse(coach, engine, "a3 a6 b3 b6 c3 c6 d3 d6", {7: -500}, headers='[TimeControl "300+3"]')
    without_control = coach.analyse(CLOCKS)

    assert [mistake["hurried"] for mistake in without_clocks["moments"]["mistakes"]] == [False]
    assert [mistake["hurried"] for mistake in without_control["moments"]["mistakes"]] == [False]


def test_실수가_없으면_억지로_고르지_않아요(coach: Client, engine: FakeEngine) -> None:
    analysis = _analyse(coach, engine, QUIET, {})

    assert analysis["moments"]["mistakes"] == []


def test_분석이_끝나기_전에는_고르지_않아요(coach: Client, engine: FakeEngine) -> None:
    _analyse(coach, engine, "a3 a6 b3", {1: -300})
    engine.answer("a2a3 a7a6 b2b3", "hang")
    game = coach.add_game("a3 a6 b3").json["id"]
    coach.start_analysis(game)
    running = coach.wait_analysis(game, lambda analysis: analysis["done"] == 3)

    assert [mistake["ply"] for mistake in running["mistakes"]] == [1]
    assert running["moments"] is None
    assert coach.stop_analysis(game).json["moments"] is None


def test_유일하게_좋은_수를_찾았으면_잘_둔_수로_골라요(coach: Client, engine: FakeEngine) -> None:
    # 1번째 수는 다른 수보다 13.9%p, 3번째 수는 17.6%p, 5번째 수는 25.1%p 좋아요.
    engine.answer("-a2a3", "score cp -155 pv b2b3")
    engine.answer("a2a3 a7a6 -b2b3", "score cp -200 pv c2c3")
    engine.answer("a2a3 a7a6 b2b3 b7b6 -c2c3", "score cp -300 pv d2d3")

    first = _analyse(coach, engine, "a3 a6", {}, {0: "a2a3"})
    all_three = _analyse(coach, engine, QUIET, {}, {0: "a2a3", 2: "b2b3", 4: "c2c3"})

    assert first["moments"]["good"] is None
    assert all_three["moments"]["good"] == {"ply": 5, "gap": 25.1}


def test_최선이_아닌_수와_상대의_수는_잘_둔_수로_고르지_않아요(coach: Client, engine: FakeEngine) -> None:
    engine.answer("-a2a3", "score cp -300 pv b2b3")
    engine.answer("a2a3 -a7a6", "score cp -300 pv b7b6")

    assert _analyse(coach, engine, "a3 a6", {}, {0: "b2b3", 1: "a7a6"})["moments"]["good"] is None


def test_둘_수_있는_수가_하나뿐이면_잘_둔_수가_아니에요(coach: Client, engine: FakeEngine) -> None:
    engine.default(-300)
    # 백은 g1로만 갈 수 있어요.
    engine.answer("", "score cp 0 pv h1g1")
    engine.answer("h1g1", "score cp 0 pv g8h8")

    analysis = coach.analyse('[FEN "6k1/8/8/8/8/8/r7/7K w - - 0 1"]\n\n1. Kg1')

    assert analysis["state"] == "done"
    assert analysis["moments"]["good"] is None


def test_두고_보니_나빠진_수는_잘_둔_수가_아니에요(coach: Client, engine: FakeEngine) -> None:
    # 엔진이 한 수 뒤에야 나쁜 점을 봤어요.
    engine.answer("-a2a3", "score cp -300 pv b2b3")

    assert _analyse(coach, engine, "a3 a6", {1: -300}, {0: "a2a3"})["moments"]["good"] is None


def test_이미_크게_이긴_국면보다_승부가_남은_국면의_잘_둔_수를_골라요(coach: Client, engine: FakeEngine) -> None:
    engine.answer("-a2a3", "score cp -200 pv b2b3")
    engine.answer("a2a3 a7a6 -b2b3", "score cp -500 pv c2c3")

    analysis = _analyse(coach, engine, "a3 a6 b3", {2: 1000, 3: 1000}, {0: "a2a3", 2: "b2b3"})

    assert analysis["moments"]["good"] == {"ply": 1, "gap": 17.6}
