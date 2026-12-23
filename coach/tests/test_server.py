import json
import socket

import pytest

from tests.client import Client


def test_화면을_열_수_있어요(coach: Client) -> None:
    page = coach.request("GET", "/")

    assert page.status == 200
    assert page.headers["content-type"] == "text/html; charset=utf-8"
    assert "체스 코치" in page.text


@pytest.mark.parametrize("path", ["/app.js", "/style.css"])
def test_화면에_필요한_파일을_줘요(coach: Client, path: str) -> None:
    assert coach.request("GET", path).status == 200


@pytest.mark.parametrize("path", ["/../pyproject.toml", "/%2e%2e/pyproject.toml", "/none"])
def test_화면_밖의_파일은_주지_않아요(coach: Client, path: str) -> None:
    assert coach.request("GET", path).status == 404


def test_다른_pc의_주소로는_접속할_수_없어요(coach: Client) -> None:
    others = {str(info[4][0]) for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)} - {"127.0.0.1"}
    if not others:
        pytest.skip("이 PC에 다른 네트워크 주소가 없어요")
    for address in others:
        with pytest.raises(OSError):
            socket.create_connection((address, coach.port), timeout=1)


@pytest.mark.parametrize("headers", [{"Host": "evil.example"}, {"Origin": "https://evil.example"}])
def test_다른_웹사이트가_보낸_요청은_거절해요(coach: Client, headers: dict[str, str]) -> None:
    body = json.dumps({"source": "1. e4"}).encode()

    assert coach.request("POST", "/api/games", body, headers).status == 403


@pytest.mark.parametrize("body", [b"", b"{", b"[]", b'{"source": 1}', b"\xff"])
def test_모양이_잘못된_요청은_400이에요(coach: Client, body: bytes) -> None:
    assert coach.request("POST", "/api/games", body).status == 400


def test_너무_큰_요청은_받지_않아요(coach: Client) -> None:
    assert coach.request("POST", "/api/games", headers={"Content-Length": "99999999"}).status == 413


def test_없는_주소는_404예요(coach: Client) -> None:
    assert coach.request("POST", "/api/none", b"{}").status == 404
