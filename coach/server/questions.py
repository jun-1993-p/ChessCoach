"""자세히 볼 실수에서 묻는 질문과 사용자의 답이에요."""

from dataclasses import dataclass
from typing import Any

import chess

MAX_AIMS = 3
MAX_TEXT = 500
"""직접 쓴 답의 최대 글자 수예요. web/app.js의 값과 같아요."""
REASONS = {"unseen", "rejected", "threat", "unexplained"}
"""떠올리지 못했어요, 안 된다고 판단했어요, 상대의 위협을 못 봤어요, 이유를 몰랐어요."""
VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100}


class BadAnswer(Exception):
    """받을 수 없는 답이에요."""


@dataclass(frozen=True)
class Answer:
    aim: dict[str, str] | None
    """노린 의도예요. 건너뛰었으면 None이에요."""
    hurried: bool
    """시간이 부족했어요."""
    slipped: bool
    """잘못 눌렀어요."""
    reason: str | None = None
    """왜 놓쳤는지예요. 최선의 수를 본 뒤에 답해요."""


def read_answer(value: dict[str, Any], aims: list[dict[str, str]]) -> Answer:
    """`aims`는 이 수에서 물어본 후보예요. 후보에 없는 노린 의도는 받지 않아요."""
    aim, hurried, slipped = (value.get(name) for name in ("aim", "hurried", "slipped"))
    if not isinstance(hurried, bool) or not isinstance(slipped, bool):
        raise BadAnswer("요청에 답이 없어요.")
    if aim is not None and aim not in [*aims, {"kind": "not_found"}, {"kind": "forgotten"}]:
        aim = _read_written(aim)
    return Answer(aim, hurried, slipped)


def read_reason(value: dict[str, Any]) -> str:
    reason = value.get("reason")
    if not isinstance(reason, str) or reason not in REASONS:
        raise BadAnswer("요청에 답이 없어요.")
    return reason


def _read_written(aim: Any) -> dict[str, str]:
    """직접 쓴 답이에요. 글은 고치지 않고 그대로 둬요."""
    text = aim.get("text") if isinstance(aim, dict) and aim.get("kind") == "written" else None
    if not isinstance(text, str) or not text.strip():
        raise BadAnswer("요청에 답이 없어요.")
    if len(text) > MAX_TEXT:
        raise BadAnswer(f"답이 너무 길어요. {MAX_TEXT}자까지 쓸 수 있어요.")
    try:
        text.encode()
    except UnicodeEncodeError:  # 이모지가 반으로 잘리면 저장하거나 보낼 수 없는 글자가 돼요.
        raise BadAnswer("답에 읽을 수 없는 글자가 있어요.") from None
    return {"kind": "written", "text": text}


def possible_aims(board: chess.Board, move: chess.Move) -> list[dict[str, str]]:
    """`move`로 노렸을 만한 의도(노린 의도의 후보)를 그럴듯한 순서로 3개까지 골라요. 실제로 성립하는지는 확인하지 않아요.

    점수의 100은 급한 정도예요. 공격받거나 바로 잡을 수 있는 기물이 기물의 값(1~9)보다 먼저예요.
    `kind`는 `mate`(메이트 위협), `capture`(잡기), `attack`(노림), `defend`(막기)예요.
    `target`은 두기 전의 국면에서 타깃 기물이 있던 칸이에요.
    """
    me = board.turn
    after = board.copy(stack=False)
    after.push(move)
    moved = _moved(board, move)
    aims: list[tuple[int, str, chess.Square]] = []  # 급한 정도, 종류, 타깃이에요.
    enemy_king = board.king(not me)
    if enemy_king is not None and _threatens_mate(after) and not _can_mate(board):
        aims.append((300, "mate", enemy_king))
    captured = _captured(board, move)
    if captured is not None:
        aims.append((200, "capture", captured))
    for square, piece in board.piece_map().items():
        if square == captured:
            continue
        now = moved.get(square, square)
        value = VALUES[piece.piece_type]
        helped = {moved.get(helper, helper) for helper in board.attackers(me, square)}
        new = set(after.attackers(me, now)) - helped
        if piece.color != me:
            if new:
                # 지켜지지 않았거나 공격하는 기물보다 비싼 기물이 더 그럴듯한 타깃이에요.
                loose = not after.attackers(not me, now) or value > min(VALUES[after.piece_type_at(each) or chess.KING] for each in new)
                aims.append((value + 100 * loose, "attack", square))
            continue
        threats = board.attackers(not me, square)
        left = after.attackers(not me, now)
        guarded = bool(new) and piece.piece_type != chess.KING
        if threats and (guarded or not left or (square not in moved and len(left) < len(threats))):
            aims.append((value + 100, "defend", square))
        elif guarded and square not in moved:
            # 공격받지 않는 기물을 지키는 것은 노림보다 덜 그럴듯해요.
            aims.append((value - 100, "defend", square))
    aims.sort(key=lambda aim: -aim[0])
    return [{"kind": kind, "target": chess.square_name(square)} for _, kind, square in aims[:MAX_AIMS]]


def _moved(board: chess.Board, move: chess.Move) -> dict[chess.Square, chess.Square]:
    """이 수로 옮긴 내 기물의 칸이 어디로 바뀌는지예요. 캐슬링은 룩도 옮겨요."""
    moved = {move.from_square: move.to_square}
    if board.is_castling(move):
        rank = chess.square_rank(move.from_square)
        kingside = board.is_kingside_castling(move)
        moved[chess.square(7 if kingside else 0, rank)] = chess.square(5 if kingside else 3, rank)
    return moved


def _captured(board: chess.Board, move: chess.Move) -> chess.Square | None:
    if not board.is_capture(move):
        return None
    if board.is_en_passant(move):
        return chess.square(chess.square_file(move.to_square), chess.square_rank(move.from_square))
    return move.to_square


def _threatens_mate(after: chess.Board) -> bool:
    """상대가 쉬면 바로 메이트할 수 있는지예요. 체크인 국면에서는 쉴 수 없어요."""
    if after.is_check():
        return False
    after = after.copy(stack=False)
    after.push(chess.Move.null())
    return _can_mate(after)


def _can_mate(board: chess.Board) -> bool:
    return any(board.gives_check(move) and _mates(board, move) for move in board.legal_moves)


def _mates(board: chess.Board, move: chess.Move) -> bool:
    board.push(move)
    try:
        return board.is_checkmate()
    finally:
        board.pop()
