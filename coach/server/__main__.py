"""`uv run python -m server`로 코치를 켜요."""

import argparse
import sys
import webbrowser

from server.app import HOST, create_server
from server.engine import STOCKFISH, Engine


def main() -> None:
    parser = argparse.ArgumentParser(prog="server", description="체스 코치를 켜요.")
    parser.add_argument("--port", type=int, default=8765, help="쓸 포트 번호예요(기본 8765)")
    parser.add_argument("--no-browser", action="store_true", help="브라우저를 열지 않아요")
    parser.add_argument("--engine", default=str(STOCKFISH), help="쓸 UCI 엔진의 경로예요")
    options = parser.parse_args()
    try:
        server = create_server(options.port, engine=Engine([options.engine]))
    except OSError:
        sys.exit(f"{options.port}번 포트를 쓸 수 없어요. 이미 켜져 있는지 확인하거나 --port로 다른 번호를 골라 주세요.")
    address = f"http://{HOST}:{server.server_address[1]}/"
    print(f"체스 코치를 켰어요: {address}\n끄려면 Ctrl+C를 눌러 주세요.", flush=True)
    if not options.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
