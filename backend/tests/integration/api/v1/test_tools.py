from httpx import AsyncClient


async def test_tools_catalog(client: AsyncClient) -> None:
    response = await client.get("/api/v1/tools")
    names = [t["name"] for t in response.json()["data"]]
    assert "calculator" in names


async def test_health(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/health")).json() == {"status": "ok"}
