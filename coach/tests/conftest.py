import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import HTTPServer
from pathlib import Path

import pytest

from server.app import create_server
from server.engine import Engine
from tests.client import Client
from tests.fakes import FakeEngine, FakeLichess


@contextmanager
def running(server: HTTPServer) -> Iterator[None]:
    thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    try:
        yield
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.fixture
def lichess() -> Iterator[FakeLichess]:
    server = FakeLichess()
    with running(server):
        yield server


@pytest.fixture
def engine(tmp_path: Path) -> FakeEngine:
    return FakeEngine(tmp_path)


@pytest.fixture
def coach(lichess: FakeLichess, engine: FakeEngine) -> Iterator[Client]:
    """실제 HTTP로 이야기하는 코치 서버예요. 비어 있는 포트를 써요."""
    server = create_server(port=0, lichess=lichess.url, engine=Engine(engine.command, timeout=5, processes=2))
    with running(server):
        yield Client(server.server_address[1])
