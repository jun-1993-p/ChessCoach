import pytest

from tests.client import Client
from tests.fakes import FakeLichess

PGN = """[Event "Rated Blitz game"]
[Site "https://lichess.org/AbCd1234"]
[White "비밀아이디하나"]
[Black "비밀아이디둘"]
[Result "1-0"]
[Variant "Standard"]
[TimeControl "300+3"]
[Termination "Normal"]

1. e4 { [%clk 0:05:00] } 1... e5 { [%clk 0:04:58] } 2. Nf3 { [%clk 0:00:09] } 1-0
"""


@pytest.mark.parametrize(
    ("link", "color"),
    [
        ("https://lichess.org/AbCd1234", None),
        ("  lichess.org/AbCd1234/  ", None),
        ("https://lichess.org/AbCd1234/black", "black"),
        ("https://lichess.org/AbCd1234/white#23", "white"),
        ("https://lichess.org/AbCd1234#5", None),
        ("https://lichess.org/AbCd1234?utm=x", None),
        ("https://lichess.org/AbCd1234wxyz", None),
    ],
)
def test_lichess_링크로_대국을_받아요(coach: Client, lichess: FakeLichess, link: str, color: str | None) -> None:
    lichess.games["AbCd1234"] = PGN

    reply = coach.add_game(link)

    assert reply.status == 200
    assert [move["san"] for move in reply.json["moves"]] == ["e4", "e5", "Nf3"]
    assert reply.json["color"] == color


def test_내_대국_링크의_비밀_글자는_lichess에_보내지_않아요(coach: Client, lichess: FakeLichess) -> None:
    lichess.games["AbCd1234"] = PGN

    coach.add_game("https://lichess.org/AbCd1234wxyz")

    assert len(lichess.requests) == 1
    assert "wxyz" not in lichess.requests[0]


def test_남은_시간을_읽어요(coach: Client) -> None:
    game = coach.add_game(PGN).json

    assert game["time"] == {"initial": 300, "increment": 3}
    assert [move["clock"] for move in game["moves"]] == [300, 298, 9]


@pytest.mark.parametrize("control", ["-", "?", "40/7200:3600", "1/86400"])
def test_시간이_없거나_다른_방식이면_비워_둬요(coach: Client, control: str) -> None:
    game = coach.add_game(f'[TimeControl "{control}"]\n\n1. e4 e5').json

    assert game["time"] is None
    assert [move["clock"] for move in game["moves"]] == [None, None]


@pytest.mark.parametrize("by_link", [True, False])
def test_끝나지_않은_대국은_거절해요(coach: Client, lichess: FakeLichess, by_link: bool) -> None:
    ongoing = PGN.replace("1-0", "*")
    lichess.games["AbCd1234"] = ongoing

    reply = coach.add_game("https://lichess.org/AbCd1234" if by_link else ongoing)

    assert reply.status == 400
    assert reply.json == {"error": "아직 끝나지 않은 대국은 넣을 수 없어요. 대국이 끝난 뒤에 다시 넣어 주세요."}


def test_대국자의_아이디를_응답과_로그에_남기지_않아요(
    coach: Client, lichess: FakeLichess, capfd: pytest.CaptureFixture[str]
) -> None:
    lichess.games["AbCd1234"] = PGN
    lichess.games["Broken12"] = PGN.replace("Nf3", "Nf6")

    replies = [coach.add_game(source) for source in ("lichess.org/AbCd1234", "lichess.org/Broken12", PGN)]

    seen = "".join(reply.text for reply in replies) + "".join(capfd.readouterr())
    assert "비밀아이디" not in seen
    assert "AbCd1234" not in seen


def test_fen은_국면_하나로_열려요(coach: Client) -> None:
    fen = "8/6k1/5ppp/3q4/5Q1P/5PK1/8/8 w - - 0 42"

    game = coach.add_game(f" {fen}\n").json

    assert game == {"id": game["id"], "start": fen, "moves": [], "color": "white", "time": None}


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("8/8/8/8/8/8/8/8 w - - 0 1", "이 FEN은 둘 수 있는 국면이 아니에요."),
        ("9/8/8/8/8/8/8/K6k w - - 0 1", "FEN을 읽을 수 없어요. 다시 확인해 주세요."),
        ("https://lichess.org/study/AbCd1234", "lichess 대국 링크가 아니에요. 대국 화면의 주소를 넣어 주세요."),
        ("https://lichess.org/@/someone", "lichess 대국 링크가 아니에요. 대국 화면의 주소를 넣어 주세요."),
        ("https://lichess.org.evil.example/AbCd1234", "lichess 대국 링크만 받을 수 있어요. 다른 곳의 대국은 PGN을 붙여 넣어 주세요."),
        ("https://www.chess.com/game/live/1", "lichess 대국 링크만 받을 수 있어요. 다른 곳의 대국은 PGN을 붙여 넣어 주세요."),
        ("https://lichess.org/ZZZZ9999", "lichess에서 대국을 찾을 수 없어요. 링크를 확인하거나 PGN을 붙여 넣어 주세요."),
    ],
)
def test_열_수_없는_입력은_이유를_알려줘요(coach: Client, source: str, message: str) -> None:
    reply = coach.add_game(source)

    assert reply.status == 400
    assert reply.json == {"error": message}


@pytest.mark.parametrize("status", [429, 500])
def test_lichess에서_받지_못하면_pgn을_넣으라고_안내해요(coach: Client, lichess: FakeLichess, status: int) -> None:
    lichess.status = status

    reply = coach.add_game("https://lichess.org/AbCd1234")

    assert reply.status == 502
    assert "PGN을 붙여 넣어 주세요" in reply.json["error"]


def test_lichess에_연결할_수_없어도_안내해요(coach: Client, lichess: FakeLichess) -> None:
    lichess.shutdown()
    lichess.server_close()

    reply = coach.add_game("https://lichess.org/AbCd1234")

    assert reply.status == 502
    assert "PGN을 붙여 넣어 주세요" in reply.json["error"]
