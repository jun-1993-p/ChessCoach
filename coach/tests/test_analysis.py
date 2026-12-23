import pytest

from tests.client import Client
from tests.fakes import FakeEngine


def test_국면마다_내_승률을_알려줘요(coach: Client, engine: FakeEngine) -> None:
    # 점수는 둘 차례인 쪽에서 본 값이에요. 승률은 lichess의 환산식으로 구한 값이에요.
    engine.answer("", "score cp 100 pv e2e4")
    engine.answer("e2e4", "score cp 0 pv e7e5")
    engine.answer("e2e4 e7e5", "score cp -200 pv g1f3")

    white = coach.analyse("1. e4 e5", "white")
    black = coach.analyse("1. e4 e5", "black")

    assert white["state"] == "done"
    assert white["win"] == [59.1, 50.0, 32.4]
    assert black["win"] == [40.9, 50.0, 67.6]


def test_한_번에_14퍼센트포인트_이상_떨어진_내_수가_실수예요(coach: Client, engine: FakeEngine) -> None:
    # 백의 승률은 50.0 → 35.9 → 50.0 → 36.1이에요. 백의 두 수는 14.1과 13.9만큼 떨어졌고, 흑의 수는 14.1만큼 떨어졌어요.
    engine.answer("", "score cp 0 pv d2d4")
    engine.answer("e2e4", "score cp 157 pv c7c5")
    engine.answer("e2e4 e7e5", "score cp 0 pv d2d4")
    engine.answer("e2e4 e7e5 g1f3", "score cp 155 pv b8c6")

    white = coach.analyse("1. e4 e5 2. Nf3", "white")
    black = coach.analyse("1. e4 e5 2. Nf3", "black")

    assert white["win"] == [50.0, 35.9, 50.0, 36.1]
    assert white["mistakes"] == [{"ply": 1, "drop": 14.1}]
    assert black["mistakes"] == [{"ply": 2, "drop": 14.1}]


def test_최선의_수를_뒀으면_승률이_떨어져도_실수가_아니에요(coach: Client, engine: FakeEngine) -> None:
    # 엔진이 한 수 뒤에야 나쁜 점을 보면 이런 일이 생겨요.
    engine.answer("", "score cp 0 pv e2e4")
    engine.answer("e2e4", "score cp 300 pv e7e5")

    assert coach.analyse("1. e4 e5")["mistakes"] == []


def _mistake(engine: FakeEngine) -> None:
    engine.answer("", "score cp 0 pv d2d4 d7d5 c2c4")
    engine.answer("e2e4", "score cp 300 pv e7e5 g1f3")


def test_실수의_최선의_수와_내_수_다음의_수순을_가지고_있어요(coach: Client, engine: FakeEngine) -> None:
    _mistake(engine)
    game = coach.analyse("1. e4 e5")["id"]

    lines = coach.lines(game, 1)

    assert lines.status == 200
    assert [move["san"] for move in lines.json["best"]] == ["d4", "d5", "c4"]
    assert [move["san"] for move in lines.json["played"]] == ["e5", "Nf3"]
    assert lines.json["best"][0]["uci"] == "d2d4"
    assert lines.json["best"][0]["fen"] == "rnbqkbnr/pppppppp/8/8/3P4/8/PPP1PPPP/RNBQKBNR b KQkq - 0 1"
    assert lines.json["played"][0]["fen"].startswith("rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w")


def test_요청하기_전에는_최선의_수를_보내지_않아요(coach: Client, engine: FakeEngine) -> None:
    _mistake(engine)

    assert "d2d4" not in str(coach.analyse("1. e4 e5"))


def test_실수가_아닌_수의_수순은_404예요(coach: Client, engine: FakeEngine) -> None:
    _mistake(engine)
    game = coach.analyse("1. e4 e5")["id"]

    assert coach.lines(game, 2).status == 404
    assert coach.lines(game, 99).status == 404


def test_확정되지_않은_점수와_잘린_수순은_쓰지_않아요(coach: Client, engine: FakeEngine) -> None:
    engine.answer(
        "",
        "score cp 100 pv d2d4 d7d5 c2c4 e7e6 b1c3",
        "score cp 200 pv d2d4 d7d5",
        "score cp 900 lowerbound pv d2d4",
    )

    analysis = coach.analyse("1. e4 e5")

    assert analysis["win"][0] == 67.6
    assert [move["san"] for move in coach.lines(analysis["id"], 1).json["best"]] == ["d4", "d5", "c4", "e6", "Nc3"]


@pytest.mark.parametrize(
    ("pgn", "last"),
    [
        ("1. f3 e5 2. g4 Qh4#", 0.0),
        ('[FEN "7k/8/6K1/8/8/8/8/5Q2 w - - 0 1"]\n\n1. Qf7', 50.0),
        ('[FEN "7k/8/8/8/8/8/8/KQ6 w - - 0 1"]\n\n1. Qb2+ Kg8 2. Qb1 Kh8 3. Qb2+ Kg8 4. Qb1 Kh8 5. Qb2+', 50.0),
        ('[FEN "7k/8/8/8/8/8/8/KQ6 w - - 99 80"]\n\n1. Qb2+', 50.0),
    ],
    ids=["체크메이트", "스테일메이트", "세 번 반복", "50수"],
)
def test_대국이_끝난_국면은_엔진에_묻지_않고_결과를_써요(coach: Client, engine: FakeEngine, pgn: str, last: float) -> None:
    engine.default(300)

    analysis = coach.analyse(pgn)

    assert analysis["state"] == "done"
    assert analysis["win"][-1] == last


def test_마지막_수로_비겨서_승리를_놓친_것도_실수예요(coach: Client, engine: FakeEngine) -> None:
    engine.answer("", "score mate 3 pv f1f6")

    analysis = coach.analyse('[FEN "7k/8/6K1/8/8/8/8/5Q2 w - - 0 1"]\n\n1. Qf7')

    assert [mistake["ply"] for mistake in analysis["mistakes"]] == [1]
    assert coach.lines(analysis["id"], 1).json["played"] == []


def test_분석하는_동안_진행_상황을_보고_멈출_수_있어요(coach: Client, engine: FakeEngine) -> None:
    engine.answer("e2e4 e7e5", "hang")
    game = coach.add_game("1. e4 e5").json["id"]
    coach.start_analysis(game)
    running = coach.wait_analysis(game, lambda analysis: analysis["done"] == 2)

    stopped = coach.stop_analysis(game).json

    assert (running["state"], running["done"], running["total"]) == ("running", 2, 3)
    assert running["win"] == [50.0, 50.0, None]
    assert (stopped["state"], stopped["error"]) == ("stopped", None)
    assert coach.analysis(game) == stopped


def test_멈춘_뒤에_다시_분석할_수_있어요(coach: Client, engine: FakeEngine) -> None:
    engine.answer("e2e4", "hang")
    game = coach.add_game("1. e4 e5").json["id"]
    coach.start_analysis(game)
    coach.stop_analysis(game)
    engine.answer("e2e4", "score cp 0 pv e7e5")

    assert coach.start_analysis(game).status == 202
    assert coach.finish_analysis(game)["state"] == "done"


def test_다른_대국을_분석하면_앞의_분석은_멈춰요(coach: Client, engine: FakeEngine) -> None:
    engine.answer("e2e4", "hang")
    first = coach.add_game("1. e4 e5").json["id"]
    coach.start_analysis(first)

    coach.analyse("1. d4 d5")

    assert coach.analysis(first)["state"] == "stopped"


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ("crash", "분석하다가 체스 엔진이 꺼졌어요. 다시 분석해 주세요."),
        ("hang", "체스 엔진이 답하지 않아요. 다시 분석해 주세요."),
        ("score cp 0 lowerbound pv e7e5", "체스 엔진의 답을 읽을 수 없어요. 다시 분석해 주세요."),
    ],
    ids=["꺼짐", "답하지_않음", "점수_없음"],
)
def test_엔진에_문제가_생기면_이유를_알려줘요(coach: Client, engine: FakeEngine, answer: str, message: str) -> None:
    engine.answer("e2e4", answer)

    analysis = coach.analyse("1. e4 e5")

    assert (analysis["state"], analysis["error"]) == ("failed", message)


def test_엔진이_없으면_내려받으라고_알려줘요(coach: Client, engine: FakeEngine) -> None:
    engine.command[0] = "none/stockfish.exe"

    analysis = coach.analyse("1. e4 e5")

    assert analysis["state"] == "failed"
    assert analysis["error"] == "체스 엔진을 찾을 수 없어요. coach/README.md를 보고 Stockfish를 내려받아 주세요."


def test_분석한_시간과_엔진을_기록해요(coach: Client) -> None:
    analysis = coach.analyse("1. e4 e5")

    assert 0 < analysis["seconds"] < 20
    assert coach.analysis(analysis["id"])["seconds"] == analysis["seconds"]
    assert analysis["engine"] == "Fake Engine"


def test_분석할_수_없는_요청은_거절해요(coach: Client) -> None:
    game = coach.add_game("1. e4 e5").json["id"]

    assert coach.start_analysis(game, "red").status == 400
    assert coach.start_analysis("none").status == 404
    assert coach.request("GET", f"/api/games/{game}/analysis").status == 404
    assert coach.request("DELETE", f"/api/games/{game}/analysis/mistakes/1/reveal").status == 404
