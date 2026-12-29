import asyncio
from typing import Any

import httpx
import pytest

from app.infrastructures.web_client import PublicTransport

HOSTS = {
    "site.example": ["93.184.215.14"],
    "two.example": ["2606:4700::1111", "93.184.215.14"],
    "inside.example": ["10.0.0.5"],
    "mixed.example": ["93.184.215.14", "127.0.0.1"],
}


@pytest.fixture(autouse=True)
def fake_dns(monkeypatch: pytest.MonkeyPatch) -> None:
    async def getaddrinfo(_: Any, host: str, *__: Any, **___: Any) -> list[Any]:
        if host == "missing.example":
            raise OSError("no such host")
        return [(0, 0, 0, "", (address, 0)) for address in HOSTS.get(host, [host])]

    monkeypatch.setattr(asyncio.BaseEventLoop, "getaddrinfo", getaddrinfo)


class Server:
    def __init__(self) -> None:
        self.seen: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.seen.append(request)
        if request.url.host == "2606:4700::1111":
            raise httpx.ConnectError("no route")
        if request.url.path == "/hop":
            return httpx.Response(302, headers={"Location": "http://169.254.169.254/latest"})
        if request.url.path == "/move":
            return httpx.Response(302, headers={"Location": "/new"})
        return httpx.Response(200, text="hello")

    async def get(self, url: str) -> httpx.Response:
        transport = PublicTransport(httpx.MockTransport(self))
        async with httpx.AsyncClient(transport=transport, follow_redirects=True) as client:
            return await client.get(url)


async def test_connects_to_the_checked_address_under_the_real_name() -> None:
    server = Server()
    response = await server.get("https://site.example/page")
    [sent] = server.seen
    assert (sent.url.host, sent.headers["host"]) == ("93.184.215.14", "site.example")
    assert sent.extensions["sni_hostname"] == "site.example"
    assert str(response.url) == "https://site.example/page"


async def test_relative_redirects_keep_the_name() -> None:
    assert str((await Server().get("https://site.example/move")).url) == "https://site.example/new"


async def test_tries_the_next_address() -> None:
    assert (await Server().get("https://two.example/")).text == "hello"


@pytest.mark.parametrize(
    "host",
    [
        "inside.example",
        "mixed.example",
        "127.0.0.1",
        "169.254.169.254",
        "[::1]",
        "[::ffff:127.0.0.1]",
        "0.0.0.0",
    ],
)
async def test_refuses_private_hosts(host: str) -> None:
    server = Server()
    with pytest.raises(httpx.ConnectError, match="not on the public web"):
        await server.get(f"http://{host}/")
    assert server.seen == []


async def test_refuses_a_redirect_to_a_private_host() -> None:
    server = Server()
    with pytest.raises(httpx.ConnectError, match="not on the public web"):
        await server.get("https://site.example/hop")
    assert len(server.seen) == 1


async def test_unknown_host_is_a_connect_error() -> None:
    with pytest.raises(httpx.ConnectError, match="could not be found"):
        await Server().get("https://missing.example/")
