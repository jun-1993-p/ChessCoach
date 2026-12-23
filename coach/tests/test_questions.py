"""자세히 볼 실수에서 묻는 질문이에요. 답하거나 건너뛰기 전에는 최선의 수를 보내지 않아요."""

from typing import Any

import chess
import pytest

from tests.client import Client
from tests.fakes import FakeEngine


def _mistake(coach: Client, engine: FakeEngine) -> str:
    """첫 수가 실수인 대국을 분석해요. 최선의 수는 d4예요."""
    engine.answer("", "score cp 0 pv d2d4 d7d5 c2c4")
    engine.answer("e2e4", "score cp 300 pv e7e5 g1f3")
    return str(coach.analyse("1. e4 e5")["id"])


def test_답하기_전에는_최선의_수를_보내지_않아요(coach: Client, engine: FakeEngine) -> None:
    game = _mistake(coach, engine)

    refused = coach.lines(game, 1)

    assert refused.status == 409
    assert "d2d4" not in refused.text
    assert "d2d4" not in str(coach.analysis(game))


def test_건너뛰면_최선의_수를_보내요(coach: Client, engine: FakeEngine) -> None:
    game = _mistake(coach, engine)

    skipped = coach.answer(game, 1)

    assert skipped.status == 200
    assert skipped.json["answer"] == {"aim": None, "hurried": False, "slipped": False, "reason": None}
    assert [move["san"] for move in skipped.json["best"]] == ["d4", "d5", "c4"]
    assert [move["san"] for move in coach.lines(game, 1).json["best"]] == ["d4", "d5", "c4"]


def test_분석이_끝나기_전에는_최선의_수를_보내지_않아요(coach: Client, engine: FakeEngine) -> None:
    engine.answer("", "score cp 0 pv d2d4")
    engine.answer("e2e4", "score cp 300 pv e7e5")
    engine.answer("e2e4 e7e5", "hang")
    game = coach.add_game("1. e4 e5").json["id"]
    coach.start_analysis(game)
    coach.wait_analysis(game, lambda analysis: analysis["done"] == 2)

    assert coach.lines(game, 1).status == 409
    assert coach.answer(game, 1).status == 404
    # 멈추면 자세히 볼 실수를 고르지 않아서 물어볼 수도 없어요.
    coach.stop_analysis(game)
    assert coach.lines(game, 1).status == 409


def test_앞_실수의_수순으로_다음_실수의_최선의_수를_알려주지_않아요(coach: Client, engine: FakeEngine) -> None:
    # 흑이 실제로 둔 e5가 첫 실수 뒤의 가장 좋은 응수라서, 그 수순에 다음 실수의 최선의 수 Nf3이 들어 있어요.
    engine.answer("", "score cp 0 pv d2d4")
    engine.answer("e2e4", "score cp 300 pv e7e5 g1f3 b8c6")
    engine.answer("e2e4 e7e5", "score cp 0 pv g1f3 b8c6")
    engine.answer("e2e4 e7e5 a2a3", "score cp 300 pv g8f6")
    game = coach.analyse("1. e4 e5 2. a3 Nf6")["id"]

    before = coach.answer(game, 1).json["played"]
    coach.answer(game, 3)
    after = coach.lines(game, 1).json["played"]

    assert [move["san"] for move in before] == ["e5"]
    assert [move["san"] for move in after] == ["e5", "Nf3", "Nc6"]


def test_수순이_다른_길로_아직_답하지_않은_실수의_국면에_닿아도_거기서_멈춰요(coach: Client, engine: FakeEngine) -> None:
    # 첫 실수의 최선의 수순은 두 수 만에, 대국은 나이트를 되돌린 뒤 여섯 수 만에 같은 국면이 돼요.
    engine.answer("", "score cp 0 pv e2e4 e7e6 d2d4")
    engine.answer("g1f3", "score cp 300 pv h7h6")
    moves = "g1f3 g8f6 f3g1 f6g8 e2e4 e7e6"
    engine.answer(moves, "score cp 0 pv d2d4")
    engine.answer(f"{moves} a2a3", "score cp 300 pv h7h6")
    game = coach.analyse("1. Nf3 Nf6 2. Ng1 Ng8 3. e4 e6 4. a3 h6")["id"]

    assert [move["san"] for move in coach.answer(game, 1).json["best"]] == ["e4", "e6"]


def _aims(coach: Client, engine: FakeEngine, fen: str, san: str) -> list[str]:
    """`fen`에서 둔 `san`이 실수일 때 나오는 노린 의도의 후보예요."""
    board = chess.Board(fen)
    color = "white" if board.turn == chess.WHITE else "black"
    pgn = f'[FEN "{fen}"]\n\n{board.fullmove_number}{"." if board.turn == chess.WHITE else "..."} {san}'
    played = board.parse_san(san)
    engine.answer("", f"score cp 0 pv {next(move.uci() for move in board.legal_moves if move != played)}")
    board.push(played)
    engine.answer(played.uci(), f"score cp 500 pv {next(iter(board.legal_moves)).uci()}")
    aims = coach.analyse(pgn, color)["moments"]["mistakes"][0]["aims"]
    return [f"{aim['kind']} {aim['target']}" for aim in aims]


@pytest.mark.parametrize(
    ("fen", "san", "aims"),
    [
        ("4k3/8/8/3r4/8/8/8/2N1K3 w - - 0 1", "Nb3", []),
        ("4k3/8/8/3r4/8/8/8/1N2K3 w - - 0 1", "Nc3", ["attack d5"]),
        ("4k3/8/8/8/8/8/4N3/4RK2 w - - 0 1", "Nc3", ["attack e8"]),
        ("4k3/8/8/8/3P3r/8/8/2B1K3 w - - 0 1", "Be3", ["defend d4"]),
        ("4k3/8/8/8/3P3r/8/8/2B1K3 w - - 0 1", "Bf4", ["defend d4"]),
        ("4k3/8/2p5/3N4/8/8/8/4K3 w - - 0 1", "Nb4", ["defend d5", "attack c6"]),
        ("4k3/8/8/1q6/8/8/PP6/4K3 w - - 0 1", "b3", ["defend b2"]),
        ("4k3/8/1p6/2b5/8/8/8/R1BQK3 w - - 0 1", "Be3", ["attack c5", "defend d1", "defend a1"]),
        ("4k3/8/8/8/3p4/8/8/3RK3 w - - 0 1", "Rxd4", ["capture d4"]),
        ("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1", "exd6", ["capture d5"]),
        ("7k/6pp/8/8/8/6R1/8/4K3 w - - 0 1", "Ra3", ["mate h8"]),
        ("7k/8/2r1q3/1b3p2/8/5N2/8/K7 w - - 0 1", "Nd4", ["attack e6", "attack c6", "attack b5"]),
    ],
    ids=["없음", "공격", "길을_열어_체크", "지키기", "길_막기", "피하기", "지켜지는_칸으로_옮기기", "공격받지_않는_기물은_나중에", "잡기", "앙파상", "메이트_위협", "3개까지만"],
)
def test_둔_수에서_노린_의도의_후보를_만들어요(coach: Client, engine: FakeEngine, fen: str, san: str, aims: list[str]) -> None:
    assert _aims(coach, engine, fen, san) == aims


@pytest.mark.parametrize(
    "aim",
    [
        {"kind": "capture", "target": "e5"},
        {"kind": "not_found"},
        {"kind": "forgotten"},
        {"kind": "written", "text": "  <img src=x onerror=alert(1)>\n🙂 중앙을 \"넓게\" "},
    ],
    ids=["후보", "못_찾음", "기억_안_남", "직접_쓰기"],
)
def test_답을_그대로_남겨요(coach: Client, engine: FakeEngine, aim: dict[str, str]) -> None:
    engine.answer("e2e4 e7e5 g1f3 a7a6", "score cp 0 pv d2d4")
    engine.answer("e2e4 e7e5 g1f3 a7a6 f3e5", "score cp 300 pv d7d6")
    game = coach.analyse("1. e4 e5 2. Nf3 a6 3. Nxe5")["id"]

    answered = coach.answer(game, 5, aim, hurried=True)

    assert answered.json["answer"] == {"aim": aim, "hurried": True, "slipped": False, "reason": None}


@pytest.mark.parametrize(
    "aim",
    [
        "forgotten",
        {"kind": "unknown"},
        {"kind": "attack", "target": "e5"},
        {"kind": ["attack"], "target": {}},
        {"kind": "written"},
        {"kind": "written", "text": " \n"},
        {"kind": "written", "text": "가" * 501},
        {"kind": "written", "text": "\ud800"},
    ],
)
def test_받을_수_없는_답은_거절하고_최선의_수도_보내지_않아요(coach: Client, engine: FakeEngine, aim: Any) -> None:
    game = _mistake(coach, engine)

    assert coach.answer(game, 1, aim).status == 400
    assert coach.answer(game, 1, hurried="yes").status == 400
    assert coach.lines(game, 1).status == 409


def test_최선의_수를_본_뒤에는_노린_의도를_바꿀_수_없어요(coach: Client, engine: FakeEngine) -> None:
    game = _mistake(coach, engine)
    first = coach.answer(game, 1, {"kind": "forgotten"}).json

    assert coach.answer(game, 1, {"kind": "not_found"}).json == first


def test_왜_놓쳤는지는_최선의_수를_본_뒤에_답하고_바꿀_수_있어요(coach: Client, engine: FakeEngine) -> None:
    game = _mistake(coach, engine)

    assert coach.reason(game, 1, "unseen").status == 409
    coach.answer(game, 1, {"kind": "forgotten"})
    assert coach.reason(game, 1, "unseen").json["answer"]["reason"] == "unseen"
    assert coach.reason(game, 1, "rejected").json["answer"] == {
        "aim": {"kind": "forgotten"}, "hurried": False, "slipped": False, "reason": "rejected",
    }
    assert coach.reason(game, 1, "lazy").status == 400
    assert coach.reason(game, 2, "unseen").status == 404


def test_자세히_볼_실수가_아니면_묻지_않고_최선의_수를_보내요(coach: Client, engine: FakeEngine) -> None:
    # 백의 수마다 승률이 50.0%에서 떨어져요. 가장 적게 떨어진 첫 실수만 빠져요.
    moves = "a2a3 a7a6 b2b3 b7b6 c2c3 c7c6 d2d3 d7d6".split()
    for index, score in zip(range(1, 8, 2), (200, 300, 400, 500)):
        engine.answer(" ".join(moves[:index]), f"score cp {score} pv h7h6")
    analysis = coach.analyse("1. a3 a6 2. b3 b6 3. c3 c6 4. d3 d6")

    assert [mistake["ply"] for mistake in analysis["moments"]["mistakes"] if mistake["order"] is None] == [1]
    assert coach.answer(analysis["id"], 1).status == 404
    assert coach.lines(analysis["id"], 1).status == 200


def test_다시_분석해도_답이_남아요(coach: Client, engine: FakeEngine) -> None:
    game = _mistake(coach, engine)
    coach.answer(game, 1, {"kind": "forgotten"})

    coach.start_analysis(game)
    coach.finish_analysis(game)

    assert coach.lines(game, 1).status == 200
