"""lichess 링크로 대국 하나의 PGN을 받아요. 로그인은 필요 없어요."""

import re
import urllib.error
import urllib.request

from server.games import BadGame

URL = re.compile(r"^(?:https?://)?(?P<host>[\w.-]+\.[a-z]{2,})(?P<path>/[^\s?#]*)?(?:[?#]\S*)?$", re.IGNORECASE)
# 대국 번호는 8글자예요. 내 대국의 주소에는 나만 아는 4글자가 더 붙을 수 있어서 번호만 골라 써요.
GAME_PATH = re.compile(r"^/(?P<id>[A-Za-z0-9]{8})(?:[A-Za-z0-9]{4})?(?:/(?P<color>white|black))?/?$")
MAX_PGN = 1_000_000


class LichessUnavailable(Exception):
    """lichess에서 받지 못했어요. 사용자에게 그대로 보여줄 수 있어요."""


def is_link(text: str) -> bool:
    return URL.match(text) is not None


def parse_link(text: str) -> tuple[str, str | None]:
    """링크에서 대국 번호와, 있으면 어느 쪽에서 본 대국인지 읽어요."""
    url = URL.match(text)
    if url is None or url["host"].lower() not in ("lichess.org", "www.lichess.org"):
        raise BadGame("lichess 대국 링크만 받을 수 있어요. 다른 곳의 대국은 PGN을 붙여 넣어 주세요.")
    game = GAME_PATH.match(url["path"] or "")
    if game is None:
        raise BadGame("lichess 대국 링크가 아니에요. 대국 화면의 주소를 넣어 주세요.")
    return game["id"], game["color"]


def fetch_pgn(base: str, game_id: str) -> str:
    request = urllib.request.Request(
        f"{base}/game/export/{game_id}?clocks=true&evals=false&opening=false&literate=false",
        headers={"Accept": "application/x-chess-pgn", "User-Agent": "chess-coach"},
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as reply:
            data: bytes = reply.read(MAX_PGN)
            return data.decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        error.close()
        if error.code == 404:
            raise BadGame("lichess에서 대국을 찾을 수 없어요. 링크를 확인하거나 PGN을 붙여 넣어 주세요.") from None
        if error.code == 429:
            raise LichessUnavailable("lichess가 요청을 잠시 막았어요. 1분 뒤에 다시 하거나 PGN을 붙여 넣어 주세요.") from None
        raise LichessUnavailable("lichess에서 대국을 받지 못했어요. 잠시 뒤에 다시 하거나 PGN을 붙여 넣어 주세요.") from None
    except OSError:
        raise LichessUnavailable("lichess에 연결할 수 없어요. 인터넷을 확인하거나 PGN을 붙여 넣어 주세요.") from None
