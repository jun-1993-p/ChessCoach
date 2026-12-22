"""ChessCoach와 강도를 제한한 Stockfish 13의 대국을 cutechess-cli로 한 판씩 진행해요.

기보는 results/<이름>.pgn, cutechess 출력은 results/<이름>.log, 요약은 results/<이름>-summary.txt에 남아요.
"""
import argparse
import collections
import pathlib
import re
import subprocess
import sys
import time

STOCKFISH = "/usr/local/bin/stockfish_13_linux_x64_bmi2"
TIME_CONTROL = "60+0.6"
# 저장소의 scripts/cute.sh와 같은 값이에요.
TIME_MARGIN_MS = 5000


def summarize(pgn):
    """기보에서 ChessCoach 기준의 승무패와 종료 사유를 세요."""
    score = collections.Counter()
    terminations = collections.Counter()
    moves = set()
    games = 0
    for game in re.split(r"(?m)^(?=\[Event )", pgn):
        tags = dict(re.findall(r'(?m)^\[(\w+) "(.*)"\]', game))
        if tags.get("Result") not in ("1-0", "0-1", "1/2-1/2"):
            continue
        games += 1
        if tags["Result"] == "1/2-1/2":
            score["draws"] += 1
        else:
            winner = tags["White"] if tags["Result"] == "1-0" else tags["Black"]
            score["wins" if winner == "ChessCoach" else "losses"] += 1
        terminations[tags.get("Termination", "normal")] += 1
        # 주석을 뺀 수순이 같으면 같은 대국이에요.
        moves.add(" ".join(re.sub(r"\{[^}]*\}", " ", game.split("\n\n", 1)[-1]).split()))
    return games, score, terminations, len(moves)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="결과 파일 이름")
    parser.add_argument("--games", type=int, required=True)
    parser.add_argument("--elo", type=int, default=2850, help="Stockfish UCI_Elo (1350~2850)")
    parser.add_argument("--threads", type=int, default=1, help="Stockfish 스레드 수")
    parser.add_argument("--hash", type=int, default=256, help="Stockfish 해시 크기(MiB)")
    arguments = parser.parse_args()

    results = pathlib.Path("results")
    results.mkdir(exist_ok=True)
    pgn = results / f"{arguments.name}.pgn"
    if pgn.exists():
        sys.exit(f"{pgn} already exists; choose another name")

    opponent = f"Stockfish_13_{arguments.elo}"
    command = [
        "cutechess-cli",
        "-engine", "name=ChessCoach", "cmd=ChessCoachUci",
        "-engine", f"name={opponent}", f"cmd={STOCKFISH}",
        f"option.Threads={arguments.threads}", f"option.Hash={arguments.hash}",
        "option.UCI_LimitStrength=true", f"option.UCI_Elo={arguments.elo}",
        "-each", "proto=uci", f"tc={TIME_CONTROL}", f"timemargin={TIME_MARGIN_MS}",
        "-games", str(arguments.games),
        "-concurrency", "1",
        "-pgnout", str(pgn),
        "-recover",
    ]
    start = time.time()
    with (results / f"{arguments.name}.log").open("w") as log:
        print("command:", " ".join(command), file=log, flush=True)
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, bufsize=1)
        for line in process.stdout:
            log.write(line)
            log.flush()
            print(line, end="")
        process.wait()
    elapsed = time.time() - start

    games, score, terminations, distinct = summarize(pgn.read_text() if pgn.exists() else "")
    output = (results / f"{arguments.name}.log").read_text()
    summary = "\n".join([
        "command: " + " ".join(command),
        f"cutechess exit code: {process.returncode}",
        f"games: {games} of {arguments.games} (distinct move sequences: {distinct})",
        f"ChessCoach wins/draws/losses: {score['wins']}/{score['draws']}/{score['losses']}",
        f"terminations: {dict(terminations)}",
        f"time losses: {len(re.findall('loses on time', output))}",
        f"disconnects or stalls: {len(re.findall('disconnects|connection stalls', output))}",
        f"illegal moves: {len(re.findall('illegal move', output))}",
        f"elapsed seconds: {elapsed:.0f} (per game: {elapsed / max(games, 1):.0f})",
    ]) + "\n"
    (results / f"{arguments.name}-summary.txt").write_text(summary)
    print(summary)
    return 0 if process.returncode == 0 and games == arguments.games else 1


if __name__ == "__main__":
    sys.exit(main())
