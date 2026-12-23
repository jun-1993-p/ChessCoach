"""정해진 답을 하는 UCI 엔진 대역이에요. 국면마다 할 답이 적힌 JSON 파일을 인자로 받아요."""

import json
import os
import sys
import time
from pathlib import Path

import chess

answers: dict[str, list[str]] = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
moves: list[str] = []
board = chess.Board()
for line in sys.stdin:
    words = line.split()
    match words[0]:
        case "uci":
            print("id name Fake Engine\nuciok", flush=True)
        case "isready":
            print("readyok", flush=True)
        case "position":
            split = words.index("moves") if "moves" in words else len(words)
            moves = words[split + 1 :]
            board = chess.Board() if words[1] == "startpos" else chess.Board(" ".join(words[2:split]))
            for move in moves:
                board.push_uci(move)
        case "go":
            allowed = words[words.index("searchmoves") + 1 :] if "searchmoves" in words else []
            left_out = [move.uci() for move in board.legal_moves if allowed and move.uci() not in allowed]
            first = allowed[0] if allowed else next(iter(board.legal_moves)).uci()
            infos = answers.get(" ".join([*moves, *(f"-{move}" for move in left_out)]), [f"score cp {answers['*'][0]} pv {first}"])
            if infos == ["crash"]:
                os._exit(1)
            if infos == ["hang"]:
                time.sleep(60)
            for info in infos:
                print(f"info depth 1 {info}")
            print(f"bestmove {infos[-1].split(' pv ')[1].split()[0]}", flush=True)
        case "quit":
            break
