"""링크, PGN, FEN 가운데 무엇이 들어와도 같은 모양의 대국으로 바꿔요."""

import re
from dataclasses import replace

from server.games import BadGame, Game, read_fen, read_pgn
from server.lichess import fetch_pgn, is_link, parse_link

FEN = re.compile(r"^[pnbrqkPNBRQK1-9]+(?:/[pnbrqkPNBRQK1-9]+){7}(?:\s+\S+){0,5}$")


def open_game(source: str, lichess: str) -> Game:
    text = source.strip().removeprefix("\ufeff")
    if not text:
        raise BadGame("lichess 대국 링크, PGN, FEN 가운데 하나를 넣어 주세요.")
    if is_link(text):
        game_id, color = parse_link(text)
        return replace(read_pgn(fetch_pgn(lichess, game_id)), color=color)
    if FEN.match(text):
        return read_fen(text)
    return read_pgn(text)
