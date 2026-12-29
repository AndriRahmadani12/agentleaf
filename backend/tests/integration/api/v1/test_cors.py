import pytest
from httpx import AsyncClient

ALLOW = "access-control-allow-origin"


@pytest.mark.parametrize("origin", ["http://localhost:3753", "http://127.0.0.1:3000", "http://localhost"])
async def test_local_origins_on_any_port_are_allowed(client: AsyncClient, origin: str) -> None:
    response = await client.options(
        "/api/v1/agents", headers={"Origin": origin, "Access-Control-Request-Method": "POST"}
    )
    assert response.headers.get(ALLOW) == origin


@pytest.mark.parametrize("origin", ["http://evil.example", "http://localhost.evil.example:3000"])
async def test_other_origins_are_refused(client: AsyncClient, origin: str) -> None:
    response = await client.get("/api/v1/health", headers={"Origin": origin})
    assert ALLOW not in response.headers
