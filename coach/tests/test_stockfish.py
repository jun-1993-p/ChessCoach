"""고정한 버전의 실제 Stockfish로 대역이 놓칠 수 있는 것을 확인해요."""

from collections.abc import Iterator

import pytest

from server.app import create_server
from server.engine import STOCKFISH, Engine
from tests.client import Client
from tests.conftest import running

pytestmark = pytest.mark.skipif(not STOCKFISH.exists(), reason="Stockfish를 내려받지 않았어요")


@pytest.fixture
def coach() -> Iterator[Client]:
    server = create_server(port=0, engine=Engine(nodes=50_000))
    with running(server):
        yield Client(server.server_address[1])


def test_고정한_버전의_엔진이_실수와_수순을_찾아요(coach: Client) -> None:
    analysis = coach.analyse("1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7#", "black")

    assert analysis["engine"] == "Stockfish 19"
    assert analysis["win"][-1] == 0
    assert [mistake["ply"] for mistake in analysis["mistakes"]] == [6]
    lines = coach.answer(analysis["id"], 6).json
    assert lines["best"][0]["san"] in ("g6", "Qe7", "Qf6")
    assert [move["san"] for move in lines["played"]] == ["Qxf7#"]


def test_같은_대국을_두_번_분석하면_결과가_같아요(coach: Client) -> None:
    moves = "1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. d3 Nf6 5. Bg5 h6 6. Bh4 d6 7. Nc3 Bg4 8. h3 Bh5 9. Qd2 Nd4 10. Nxd4 Bxd4 11. g4 Bg6"

    first, second = coach.analyse(moves), coach.analyse(moves)

    assert first["mistakes"] == second["mistakes"] != []
    assert first["win"] == second["win"]


def test_유일하게_좋은_수를_찾아요(coach: Client) -> None:
    analysis = coach.analyse("1. e4 e5 2. Nf3 Nc6 3. Nxe5 Nxe5", "black")

    # 나이트를 되잡지 않으면 폰만 잃어요.
    assert analysis["moments"]["good"]["ply"] == 6
