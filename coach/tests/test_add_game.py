from pathlib import Path

import pytest

from tests.client import Client

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def test_pgn을_넣으면_수마다_국면을_돌려줘요(coach: Client) -> None:
    reply = coach.add_game("1. e4 e5 2. Nf3 *")

    assert reply.status == 200
    assert reply.json["start"] == START
    assert [move["san"] for move in reply.json["moves"]] == ["e4", "e5", "Nf3"]
    assert reply.json["moves"][2]["uci"] == "g1f3"
    assert reply.json["moves"][2]["fen"] == "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2"


GAMES = (Path(__file__).parents[1] / "positions" / "games.txt").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("line", GAMES, ids=lambda line: f"대국{line.split('|')[0]}")
def test_평가용_대국을_끝까지_읽어요(coach: Client, line: str) -> None:
    moves = line.split("|")[4]

    reply = coach.add_game(moves)

    assert [move["san"] for move in reply.json["moves"]] == moves.split()


@pytest.mark.parametrize(
    ("pgn", "placement"),
    [
        ("1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. O-O", "r1bqk1nr/pppp1ppp/2n5/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQ1RK1"),
        ("1. e4 a6 2. e5 d5 3. exd6", "rnbqkbnr/1pp1pppp/p2P4/8/8/8/PPPP1PPP/RNBQKBNR"),
        ('[SetUp "1"]\n[FEN "7k/P7/8/8/8/8/8/K7 w - - 0 1"]\n\n1. a8=N', "N6k/8/8/8/8/8/8/K7"),
    ],
    ids=["캐슬링", "앙파상", "승진"],
)
def test_특수한_수_뒤의_국면이_맞아요(coach: Client, pgn: str, placement: str) -> None:
    assert coach.add_game(pgn).json["moves"][-1]["fen"].split()[0] == placement


def test_해설과_변화수와_시간_표시는_본_수순에_섞이지_않아요(coach: Client) -> None:
    pgn = '[Event "?"]\n\n1. e4! {[%clk 0:05:00] 좋은 수} (1. d4 d5 (1... Nf6 2. c4)) 1... e5 $1 ; 줄 끝 해설\n2. Nf3 1-0'

    assert [move["san"] for move in coach.add_game(pgn).json["moves"]] == ["e4", "e5", "Nf3"]


@pytest.mark.parametrize(
    ("pgn", "message"),
    [
        ("", "lichess 대국 링크, PGN, FEN 가운데 하나를 넣어 주세요."),
        ("안녕하세요", "'안녕하세요'를 수로 읽을 수 없어요. PGN을 다시 확인해 주세요."),
        ('[Event "?"]\n\n*', "PGN에 수가 없어요."),
        ("1. e4 e5 2. Ke3 Nf6", "2수째 백의 'Ke3'은(는) 둘 수 없는 수예요."),
        ("1. e4 Nf5", "1수째 흑의 'Nf5'은(는) 둘 수 없는 수예요."),
        ("1. e4 e5 2. N3", "'N3'를 수로 읽을 수 없어요. PGN을 다시 확인해 주세요."),
        ("1. e4 e5 1-0\n\n1. d4 d5 0-1", "대국이 두 개 이상 있어요. 하나만 넣어 주세요."),
        ('[FEN "zzz"]\n\n1. e4', "PGN의 시작 국면(FEN)이 잘못됐어요."),
        ('[Variant "Atomic"]\n\n1. e4 e5', "일반 체스 대국만 넣을 수 있어요."),
    ],
)
def test_잘못된_pgn은_이유를_알려줘요(coach: Client, pgn: str, message: str) -> None:
    reply = coach.add_game(pgn)

    assert reply.status == 400
    assert reply.json == {"error": message}
