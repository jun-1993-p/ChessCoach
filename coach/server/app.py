"""코치 서버예요. 화면과는 HTTP로만 이야기해요."""

import json
import re
import secrets
import sys
import threading
from collections.abc import Callable
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import chess

from server.analysis import Analysis, NotYet
from server.engine import Engine
from server.games import BadGame, Game
from server.lichess import LichessUnavailable
from server.questions import Answer, BadAnswer, read_reason
from server.sources import open_game

HOST = "127.0.0.1"
MAX_BODY = 1_000_000
COLORS = {"white": chess.WHITE, "black": chess.BLACK}
WEB = Path(__file__).parents[1] / "web"
# 화면 파일은 여기 적은 것만 줘요. 주소로 다른 파일을 읽을 수 없어요.
PAGES = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


class BadRequest(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


class Games:
    """코치를 켠 동안 넣은 대국과 분석이에요."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        self._games: dict[str, Game] = {}
        self._analyses: dict[str, Analysis] = {}
        self._answers: dict[str, dict[int, Answer]] = {}
        self._starting = threading.Lock()

    def __contains__(self, key: str) -> bool:
        return key in self._games

    def add(self, game: Game) -> str:
        key = secrets.token_urlsafe(9)
        self._games[key] = game
        return key

    def analysis(self, key: str) -> Analysis | None:
        return self._analyses.get(key)

    def analyse(self, key: str, color: chess.Color) -> Analysis:
        """한 번에 하나만 분석해요. 다른 대국을 분석하고 있었으면 멈춰요."""
        with self._starting:
            self.stop()
            self._analyses[key] = analysis = Analysis(self._games[key], color, self._engine, self._answers.setdefault(key, {}))
            return analysis

    def stop(self) -> None:
        for analysis in list(self._analyses.values()):
            analysis.stop()


class Server(ThreadingHTTPServer):
    lichess: str
    games: Games
    daemon_threads = True
    # Windows에서는 이 값이 켜져 있으면 이미 쓰는 포트를 다른 서버가 또 열 수 있어요.
    allow_reuse_address = sys.platform != "win32"

    def server_close(self) -> None:
        super().server_close()
        self.games.stop()


class Handler(BaseHTTPRequestHandler):
    server: Server
    timeout = 10

    def do_GET(self) -> None:
        if not self._is_from_this_pc():
            return
        page = PAGES.get(self.path)
        if page is None:
            self._answer()
            return
        name, kind = page
        self._send(200, f"{kind}; charset=utf-8", (WEB / name).read_bytes())

    def do_POST(self) -> None:
        if self._is_from_this_pc():
            self._answer()

    def do_DELETE(self) -> None:
        if self._is_from_this_pc():
            self._answer()

    def _add_game(self) -> tuple[int, Any]:
        source = self._read_json().get("source")
        if not isinstance(source, str):
            raise BadRequest(400, "요청에 대국이 없어요.")
        game = open_game(source, self.server.lichess)
        return 200, {"id": self.server.games.add(game)} | asdict(game)

    def _start_analysis(self, key: str) -> tuple[int, Any]:
        color = self._read_json().get("color")
        if not isinstance(color, str) or color not in COLORS:
            raise BadRequest(400, "요청에 내 색이 없어요.")
        if key not in self.server.games:
            raise BadRequest(404, "없는 대국이에요. 대국을 다시 넣어 주세요.")
        return 202, self.server.games.analyse(key, COLORS[color]).view()

    def _read_analysis(self, key: str) -> tuple[int, Any]:
        return 200, self._analysis(key).view()

    def _stop_analysis(self, key: str) -> tuple[int, Any]:
        analysis = self._analysis(key)
        analysis.stop()
        return 200, analysis.view()

    def _reveal_lines(self, key: str, ply: str) -> tuple[int, Any]:
        """최선의 수는 화면이 따로 요청할 때만 보내요. 분석 결과에는 넣지 않아요."""
        lines = self._analysis(key).lines(int(ply))
        if lines is None:
            raise BadRequest(404, "실수로 표시된 수가 아니에요.")
        return 200, {name: [asdict(move) for move in line] for name, line in lines.items()}

    def _answer_question(self, key: str, ply: str) -> tuple[int, Any]:
        """최선의 수를 보기 전의 질문에 답하거나 건너뛰어요. 최선의 수도 함께 보내요."""
        answer = _answer_or_404(self._analysis(key).answer(int(ply), self._read_json()))
        status, lines = self._reveal_lines(key, ply)
        return status, answer | lines

    def _explain_miss(self, key: str, ply: str) -> tuple[int, Any]:
        """왜 놓쳤는지 남겨요. 최선의 수를 본 뒤에만 받아요."""
        return 200, _answer_or_404(self._analysis(key).explain_miss(int(ply), read_reason(self._read_json())))

    def _analysis(self, key: str) -> Analysis:
        analysis = self.server.games.analysis(key)
        if analysis is None:
            raise BadRequest(404, "분석한 적이 없는 대국이에요. 대국을 다시 넣어 주세요.")
        return analysis

    def _route(self) -> tuple[Callable[..., tuple[int, Any]], tuple[str, ...]]:
        for method, pattern, action in ROUTES:
            if method == self.command and (match := re.fullmatch(pattern, self.path)):
                return action, match.groups()
        raise BadRequest(404, "없는 주소예요.")

    def _answer(self) -> None:
        try:
            action, values = self._route()
            self._send_json(*action(self, *values))
        except (BadGame, BadAnswer) as error:
            self._send_json(400, {"error": str(error)})
        except NotYet as error:
            self._send_json(409, {"error": str(error)})
        except LichessUnavailable as error:
            self._send_json(502, {"error": str(error)})
        except BadRequest as error:
            self._send_json(error.status, {"error": str(error)})

    def _is_from_this_pc(self) -> bool:
        """다른 웹사이트가 내 브라우저를 거쳐 보낸 요청을 막아요."""
        port = self.server.server_address[1]
        hosts = {f"{HOST}:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") in hosts and (origin is None or origin.removeprefix("http://") in hosts):
            return True
        self._send_json(403, {"error": "이 PC에서 연 코치 화면에서만 쓸 수 있어요."})
        return False

    def _read_json(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise BadRequest(400, "요청을 읽을 수 없어요.") from None
        if length > MAX_BODY:
            raise BadRequest(413, "PGN이 너무 커요. 대국 하나만 넣어 주세요.")
        try:
            value = json.loads(self.rfile.read(max(length, 0)))
        except ValueError:
            raise BadRequest(400, "요청을 읽을 수 없어요.") from None
        if not isinstance(value, dict):
            raise BadRequest(400, "요청을 읽을 수 없어요.")
        return value

    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        # 화면이 진행 상황을 1초에 몇 번씩 읽어서, 그 기록은 남기지 않아요.
        if not (self.command == "GET" and self.path.endswith("/analysis")):
            super().log_request(code, size)

    def _send_json(self, status: int, value: Any) -> None:
        self._send(status, "application/json; charset=utf-8", json.dumps(value, ensure_ascii=False).encode())

    def _send(self, status: int, kind: str, data: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)


def _answer_or_404(answer: Answer | None) -> dict[str, Any]:
    if answer is None:
        raise BadRequest(404, "자세히 볼 실수가 아니에요.")
    return {"answer": asdict(answer)}


ANALYSIS = r"/api/games/([\w-]+)/analysis"
ROUTES: list[tuple[str, str, Callable[..., tuple[int, Any]]]] = [
    ("POST", r"/api/games", Handler._add_game),
    ("POST", ANALYSIS, Handler._start_analysis),
    ("GET", ANALYSIS, Handler._read_analysis),
    ("DELETE", ANALYSIS, Handler._stop_analysis),
    ("POST", ANALYSIS + r"/mistakes/([0-9]{1,4})/reveal", Handler._reveal_lines),
    ("POST", ANALYSIS + r"/mistakes/([0-9]{1,4})/answer", Handler._answer_question),
    ("POST", ANALYSIS + r"/mistakes/([0-9]{1,4})/reason", Handler._explain_miss),
]


def create_server(port: int, lichess: str = "https://lichess.org", engine: Engine = Engine()) -> Server:
    server = Server((HOST, port), Handler)
    server.lichess = lichess
    server.games = Games(engine)
    return server
