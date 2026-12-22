"""ChessCoachUci의 탐색 설정을 바꿔 가며 NPS를 재요.

설정마다 엔진을 새로 띄우고, 첫 탐색(TensorFlow 준비)은 버린 뒤 세 국면의 NPS를 평균해요.
고른 수는 Stockfish의 perft로 합법인지 확인해요.
"""
import argparse
import pathlib
import subprocess
import threading

ENGINE = "ChessCoachUci"
STOCKFISH = "stockfish_13_linux_x64_bmi2"
WARMUP = "startpos"
POSITIONS = (
    "fen r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
    "fen 3rkb1r/p2nqppp/5n2/1B2p1B1/4P3/1Q6/PPP2PPP/2KR3R w k - 3 13",
    "fen 8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
)


def legal_moves(position):
    commands = f"position {position}\ngo perft 1\nquit\n"
    output = subprocess.run([STOCKFISH], input=commands, capture_output=True, text=True,
                            check=True, timeout=60).stdout
    return {line.split(":")[0] for line in output.splitlines() if line.endswith(": 1")}


class Engine:
    def __init__(self, log):
        self.process = subprocess.Popen([ENGINE], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=log, text=True, bufsize=1)
        self.lines = []

    def send(self, command):
        self.process.stdin.write(command + "\n")

    def wait_for(self, prefix, seconds=600):
        # 응답이 없으면 엔진을 끝내서 읽기가 풀리게 해요.
        timer = threading.Timer(seconds, self.process.kill)
        timer.start()
        try:
            for line in self.process.stdout:
                self.lines.append(line.rstrip("\n"))
                if line.startswith(prefix):
                    return line.split()
        finally:
            timer.cancel()
        raise RuntimeError(f"engine stopped while waiting for {prefix!r}: {self.process.wait()}")

    def search(self, position, movetime):
        start = len(self.lines)
        self.send(f"position {position}")
        self.send(f"go movetime {movetime}")
        move = self.wait_for("bestmove")[1]
        info = [line.split() for line in self.lines[start:] if " nps " in line]
        return move, int(info[-1][info[-1].index("nps") + 1])


def gpu_memory():
    return subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"],
                          capture_output=True, text=True, check=True).stdout.strip()


def measure(threads, parallelism, cache, movetime, log):
    engine = Engine(log)
    try:
        engine.send("uci")
        engine.wait_for("uciok")
        engine.send(f"setoption name search_threads value {threads}")
        engine.send(f"setoption name search_parallelism value {parallelism}")
        engine.send(f"setoption name Hash value {cache}")
        engine.send("isready")
        engine.wait_for("readyok")
        engine.search(WARMUP, movetime)
        speeds = []
        for position in POSITIONS:
            move, nps = engine.search(position, movetime)
            if move not in legal_moves(position):
                raise RuntimeError(f"illegal move {move} in {position}")
            speeds.append(nps)
        memory = gpu_memory()
        engine.send("quit")
        engine.process.wait(timeout=120)
        return speeds, memory
    finally:
        engine.process.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settings", nargs="+", help="threads:parallelism:hash_mib")
    parser.add_argument("--movetime", type=int, default=10000)
    parser.add_argument("--output", default="results/speed.txt")
    arguments = parser.parse_args()

    output = pathlib.Path(arguments.output)
    output.parent.mkdir(exist_ok=True)
    with output.open("a") as report, output.with_suffix(".log").open("a") as log:
        for setting in arguments.settings:
            threads, parallelism, cache = (int(value) for value in setting.split(":"))
            try:
                speeds, memory = measure(threads, parallelism, cache, arguments.movetime, log)
                result = f"nps mean {sum(speeds) // len(speeds)} {speeds}, GPU memory {memory}"
            except Exception as error:
                result = f"FAILED: {error}"
            line = (f"search_threads={threads} search_parallelism={parallelism} Hash={cache} "
                    f"movetime={arguments.movetime}: {result}")
            print(line)
            report.write(line + "\n")
            report.flush()
            log.flush()


if __name__ == "__main__":
    main()
