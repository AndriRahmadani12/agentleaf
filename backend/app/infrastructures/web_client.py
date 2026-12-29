import asyncio
import socket
from ipaddress import ip_address

import httpx

TIMEOUT = 20.0


class PublicTransport(httpx.AsyncBaseTransport):
    """Refuses hosts outside the public internet. Redirects pass through here too, so each hop is checked."""

    def __init__(self, inner: httpx.AsyncBaseTransport | None = None) -> None:
        # connections are pooled by address, reusing one could reach another site on the same server
        self._inner = inner or httpx.AsyncHTTPTransport(limits=httpx.Limits(max_keepalive_connections=0))

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        host = request.url.raw_host.decode("ascii")
        addresses = await self._resolve(host, request)
        if not all(self._is_public(address) for address in addresses):
            raise httpx.ConnectError(
                f"{host} is not on the public web, only public pages can be read", request=request
            )
        for address in addresses[:-1]:
            try:
                return await self._send(request, host, address)
            except (httpx.ConnectError, httpx.ConnectTimeout):
                continue
        return await self._send(request, host, addresses[-1])

    async def aclose(self) -> None:
        await self._inner.aclose()

    async def _send(self, request: httpx.Request, host: str, address: str) -> httpx.Response:
        # connects to the address that was checked, a second DNS lookup could answer differently
        pinned = httpx.Request(
            request.method,
            request.url.copy_with(host=address),
            headers=request.headers,
            stream=request.stream,
            extensions=request.extensions | {"sni_hostname": host},
        )
        return await self._inner.handle_async_request(pinned)

    @staticmethod
    async def _resolve(host: str, request: httpx.Request) -> list[str]:
        try:
            found = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
        except (OSError, UnicodeError) as exc:
            raise httpx.ConnectError(f"{host} could not be found", request=request) from exc
        return list(dict.fromkeys(str(info[4][0]) for info in found))

    @staticmethod
    def _is_public(address: str) -> bool:
        ip = ip_address(address)
        return ip.is_global and not ip.is_multicast


def public_client() -> httpx.AsyncClient:
    """For addresses an agent picks, which a web page it read may have planted."""
    return httpx.AsyncClient(transport=PublicTransport(), timeout=TIMEOUT, follow_redirects=True)
