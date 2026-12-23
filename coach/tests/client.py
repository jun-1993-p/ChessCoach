import http.client
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    text: str

    @property
    def json(self) -> Any:
        return json.loads(self.text)


class Client:
    def __init__(self, port: int) -> None:
        self.port = port

    def request(self, method: str, path: str, body: bytes | None = None, headers: dict[str, str] | None = None) -> Response:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, path, body, headers or {})
            reply = connection.getresponse()
            return Response(reply.status, {k.lower(): v for k, v in reply.getheaders()}, reply.read().decode())
        finally:
            connection.close()

    def add_game(self, source: str) -> Response:
        body = json.dumps({"source": source}).encode()
        return self.request("POST", "/api/games", body, {"Content-Type": "application/json"})

    def start_analysis(self, game: str, color: str = "white") -> Response:
        return self.request("POST", f"/api/games/{game}/analysis", json.dumps({"color": color}).encode())

    def analysis(self, game: str) -> Any:
        return self.request("GET", f"/api/games/{game}/analysis").json

    def stop_analysis(self, game: str) -> Response:
        return self.request("DELETE", f"/api/games/{game}/analysis")

    def lines(self, game: str, ply: int) -> Response:
        return self.request("POST", f"/api/games/{game}/analysis/mistakes/{ply}/reveal", b"{}")

    def answer(self, game: str, ply: int, aim: Any = None, **checks: Any) -> Response:
        """무엇을 노렸는지 답해요. `aim`이 없으면 건너뛰어요."""
        body = {"aim": aim, "hurried": False, "slipped": False} | checks
        return self.request("POST", f"/api/games/{game}/analysis/mistakes/{ply}/answer", json.dumps(body).encode())

    def reason(self, game: str, ply: int, reason: Any) -> Response:
        body = json.dumps({"reason": reason}).encode()
        return self.request("POST", f"/api/games/{game}/analysis/mistakes/{ply}/reason", body)

    def analyse(self, source: str, color: str = "white", limit: float = 20) -> Any:
        game = self.add_game(source).json["id"]
        assert self.start_analysis(game, color).status == 202
        return self.finish_analysis(game, limit) | {"id": game}

    def finish_analysis(self, game: str, limit: float = 20) -> Any:
        return self.wait_analysis(game, lambda analysis: analysis["state"] != "running", limit)

    def wait_analysis(self, game: str, ready: Callable[[Any], bool], limit: float = 20) -> Any:
        end = time.monotonic() + limit
        while not ready(analysis := self.analysis(game)):
            assert time.monotonic() < end, "기다리던 분석 상태가 되지 않아요"
            time.sleep(0.02)
        return analysis
