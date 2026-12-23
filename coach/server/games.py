"""붙여 넣은 기보를 수마다 국면이 붙은 대국으로 바꿔요."""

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


@dataclass(frozen=True)
class Game:
    start: str
    moves: list[Move]


def read_pgn(text: str) -> Game:
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    if not text.strip():
        raise BadGame("PGN이 비어 있어요. 대국의 PGN을 붙여 넣어 주세요.")
    sans = _main_line(text)
    headers = chess.pgn.read_headers(io.StringIO(text)) or chess.pgn.Headers()
    if headers.get("Variant", "Standard").lower() not in ("standard", "from position"):
        raise BadGame("일반 체스 대국만 넣을 수 있어요.")
    try:
        board = chess.Board(headers.get("FEN", chess.STARTING_FEN))
    except ValueError:
        raise BadGame("PGN의 시작 국면(FEN)이 잘못됐어요.") from None
    if not board.is_valid():
        raise BadGame("PGN의 시작 국면(FEN)이 잘못됐어요.")
    if not sans:
        raise BadGame("PGN에 수가 없어요.")

    start = board.fen()
    moves = []
    for written in sans:
        try:
            move = board.parse_san(written)
        except ValueError:
            side = "백" if board.turn == chess.WHITE else "흑"
            raise BadGame(f"{board.fullmove_number}수째 {side}의 '{written}'은(는) 둘 수 없는 수예요.") from None
        san = board.san(move)
        board.push(move)
        moves.append(Move(san, move.uci(), board.fen()))
    return Game(start, moves)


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
