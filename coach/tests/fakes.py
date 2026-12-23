"""바깥 프로그램 대신 정해진 답을 하는 대역이에요."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
