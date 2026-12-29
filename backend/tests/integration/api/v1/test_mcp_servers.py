from uuid import uuid4

from httpx import AsyncClient

from tests.conftest import FakeMcpClient

BASE = "/api/v1/mcp-servers"
PAYLOAD = {"name": "My Docs", "url": "https://mcp.example/mcp", "token": "secret"}


async def tool_names(client: AsyncClient) -> list[str]:
    return [t["name"] for t in (await client.get("/api/v1/tools")).json()["data"]]


async def test_added_server_puts_its_tools_in_the_catalog(
    client: AsyncClient, mcp_client: FakeMcpClient
) -> None:
    response = await client.post(BASE, json=PAYLOAD)
    server = response.json()["data"]
    assert (response.status_code, server["name"], server["has_token"]) == (201, "my-docs", True)
    assert "secret" not in response.text and "token" not in server
    assert mcp_client.calls == [("https://mcp.example/mcp", "secret")]
    assert "my-docs__search-docs" in await tool_names(client)


async def test_agent_can_use_an_mcp_tool_until_the_server_is_removed(client: AsyncClient) -> None:
    server = (await client.post(BASE, json=PAYLOAD)).json()["data"]
    agent = (await client.post("/api/v1/agents", json={"prompt": "find facts"})).json()["data"]
    url, spec = f"/api/v1/agents/{agent['id']}", agent["spec"] | {"tools": ["my-docs__search-docs"]}
    assert (await client.put(url, json={"spec": spec})).status_code == 200
    assert (await client.delete(f"{BASE}/{server['id']}")).status_code == 204
    response = await client.post(f"{url}/runs", json={"message": "hi"})
    assert response.status_code == 422 and "my-docs__search-docs" in response.json()["error"]["message"]


async def test_refresh_picks_up_new_tools(client: AsyncClient, mcp_client: FakeMcpClient) -> None:
    server = (await client.post(BASE, json=PAYLOAD)).json()["data"]
    mcp_client.tools = ["search-docs", "read-doc"]
    await client.post(f"{BASE}/{server['id']}/refresh")
    [listed] = (await client.get(BASE)).json()["data"]
    assert [t["name"] for t in listed["tools"]] == ["search-docs", "read-doc"]


async def test_unreachable_server_is_not_saved(client: AsyncClient, mcp_client: FakeMcpClient) -> None:
    mcp_client.down = True
    response = await client.post(BASE, json=PAYLOAD)
    assert response.status_code == 502 and "connection refused" in response.json()["error"]["message"]
    assert (await client.get(BASE)).json()["data"] == []


async def test_duplicate_name_and_bad_input_are_explained(client: AsyncClient) -> None:
    await client.post(BASE, json=PAYLOAD)
    assert (await client.post(BASE, json=PAYLOAD)).status_code == 409
    assert (await client.post(BASE, json=PAYLOAD | {"name": "!!"})).status_code == 422
    assert (await client.post(BASE, json=PAYLOAD | {"name": "x", "url": "file:///etc"})).status_code == 422
    assert (await client.post(f"{BASE}/{uuid4()}/refresh")).status_code == 404
