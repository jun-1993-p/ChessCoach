"""기보나 국면을 수마다 국면이 붙은 대국으로 바꿔요. 대국자의 아이디는 읽지 않아요."""

import io
import logging
import re
from dataclasses import dataclass

import chess
import chess.pgn

# chess 패키지는 읽기 오류를 로그에 남길 때 대국자의 아이디도 함께 남겨요. 오류는 직접 알려주니 꺼요.
logging.getLogger("chess.pgn").disabled = True

HEADER = re.compile(r'^\s*\[\s*\w+\s+"(?:\\.|[^"\\])*"\s*\]\s*$', re.MULTILINE)
COMMENT = re.compile(r"\{[^}]*\}|;[^\n]*|^%[^\n]*", re.MULTILINE)
VARIATION = re.compile(r"\([^()]*\)")
RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}
MOVE_NUMBER = re.compile(r"^\d+\.+|^\.+")
SAN = re.compile(r"^(?:[NBRQK]?[a-h]?[1-8]?x?[a-h][1-8](?:=?[NBRQ])?|[O0]-[O0](?:-[O0])?)[+#]?$")


class BadGame(Exception):
    """사용자에게 그대로 보여줄 수 있는 입력 오류예요."""


@dataclass(frozen=True)
class Move:
    san: str
    uci: str
    fen: str
    clock: float | None
    """둔 뒤에 남은 시간(초)이에요."""


@dataclass(frozen=True)
class TimeControl:
    initial: int
    increment: int


@dataclass(frozen=True)
class Game:
    start: str
    moves: list[Move]
    color: str | None
    """입력에서 알아낸 내 색이에요. 모르면 None이에요."""
    time: TimeControl | None


def read_fen(text: str) -> Game:
    try:
        board = chess.Board(text)
    except ValueError:
        raise BadGame("FEN을 읽을 수 없어요. 다시 확인해 주세요.") from None
    if not board.is_valid():
        raise BadGame("이 FEN은 둘 수 있는 국면이 아니에요.")
    return Game(board.fen(), [], "white" if board.turn == chess.WHITE else "black", None)


def read_pgn(text: str) -> Game:
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    sans = _main_line(text)
    game = chess.pgn.read_game(io.StringIO(text))
    headers = game.headers if game else chess.pgn.Headers()
    if re.search(r'^\s*\[\s*Result\s+"\*"\s*\]', text, re.MULTILINE):
        raise BadGame("아직 끝나지 않은 대국은 넣을 수 없어요. 대국이 끝난 뒤에 다시 넣어 주세요.")
    if headers.get("Variant", "Standard").lower() not in ("standard", "from position"):
        raise BadGame("일반 체스 대국만 넣을 수 있어요.")
    try:
        board = chess.Board(headers.get("FEN", chess.STARTING_FEN))
    except ValueError:
        raise BadGame("PGN의 시작 국면(FEN)이 잘못됐어요.") from None
    if not board.is_valid():
        raise BadGame("PGN의 시작 국면(FEN)이 잘못됐어요.")
    if not sans or game is None:
        raise BadGame("PGN에 수가 없어요.")

    start = board.fen()
    moves = []
    nodes = list(game.mainline())
    for index, written in enumerate(sans):
        try:
            move = board.parse_san(written)
        except ValueError:
            side = "백" if board.turn == chess.WHITE else "흑"
            raise BadGame(f"{board.fullmove_number}수째 {side}의 '{written}'은(는) 둘 수 없는 수예요.") from None
        san = board.san(move)
        board.push(move)
        clock = nodes[index].clock() if index < len(nodes) else None
        moves.append(Move(san, move.uci(), board.fen(), clock))
    return Game(start, moves, None, _time_control(headers.get("TimeControl", "")))


def _time_control(text: str) -> TimeControl | None:
    match = re.fullmatch(r"(\d+)(?:\+(\d+))?", text)
    return TimeControl(int(match[1]), int(match[2] or 0)) if match else None


def _main_line(text: str) -> list[str]:
    """본 수순의 수만 골라요.

    chess 패키지는 읽지 못한 글자를 말없이 건너뛰어요. 그러면 대국이 잘려도 알 수 없어서 직접 확인해요.
    """
    rest = COMMENT.sub(" ", HEADER.sub(" ", text))
    while (shorter := VARIATION.sub(" ", rest)) != rest:
        rest = shorter
    sans: list[str] = []
    ended = False
    for word in rest.split():
        word = MOVE_NUMBER.sub("", word) if word not in RESULTS else word
        word = word.rstrip("!?")
        if not word or word.startswith("$"):
            continue
        if ended:
            raise BadGame("대국이 두 개 이상 있어요. 하나만 넣어 주세요.")
        if word in RESULTS:
            ended = True
        elif SAN.match(word):
            sans.append(word)
        else:
            raise BadGame(f"'{word[:30]}'를 수로 읽을 수 없어요. PGN을 다시 확인해 주세요.")
    return sans
