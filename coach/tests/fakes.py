"""바깥 프로그램 대신 정해진 답을 하는 대역이에요."""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


class FakeLichess(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self) -> None:
        self.games: dict[str, str] = {}
        self.status = 200
        self.requests: list[str] = []
        super().__init__(("127.0.0.1", 0), _LichessHandler)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


class _LichessHandler(BaseHTTPRequestHandler):
    server: FakeLichess

    def do_GET(self) -> None:
        self.server.requests.append(self.path)
        path = self.path.split("?")[0]
        pgn = self.server.games.get(path.removeprefix("/game/export/"))
        status = self.server.status if self.server.status != 200 else 200 if pgn else 404
        data = (pgn or "").encode() if status == 200 else b""
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: Any) -> None:
        pass


class FakeEngine:
    """UCI 엔진 대역이에요. 답을 정하지 않은 국면은 모두 `default`점이라고 해요."""

    def __init__(self, folder: Path) -> None:
        self._file = folder / "answers.json"
        self._answers: dict[str, list[str]] = {}
        self.default(0)
        self.command = [sys.executable, str(Path(__file__).with_name("fake_engine.py")), str(self._file)]

    def default(self, score: int) -> None:
        self._answers["*"] = [str(score)]
        self._save()

    def answer(self, moves: str, *infos: str) -> None:
        """`moves`(UCI) 뒤의 국면에서 할 말이에요. 끝에 `-e2e4`를 붙이면 그 수를 빼고 찾을 때의 답이에요. 점수는 UCI대로 둘 차례인 쪽에서 본 값이에요.

        `crash`는 엔진이 꺼지고, `hang`은 아무 답도 하지 않아요.
        """
        self._answers[moves] = list(infos)
        self._save()

    def _save(self) -> None:
        self._file.write_text(json.dumps(self._answers), encoding="utf-8")
