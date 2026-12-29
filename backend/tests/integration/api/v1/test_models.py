from typing import Any

from httpx import AsyncClient

from tests.conftest import FakeModelGateway

BASE = "/api/v1/model-providers"
PAYLOAD = {"name": "Open Router", "base_url": "https://r.example/v1", "api_key": "sk-secret"}


async def connect(client: AsyncClient, *models: str) -> dict[str, Any]:
    provider = (await client.post(BASE, json=PAYLOAD)).json()["data"]
    for model in models:
        await client.post(f"{BASE}/{provider['id']}/models", json={"model": model})
    return provider


async def catalog(client: AsyncClient) -> dict[str, Any]:
    return (await client.get("/api/v1/models")).json()["data"]


async def test_connected_provider_never_returns_its_key(client: AsyncClient) -> None:
    response = await client.post(BASE, json=PAYLOAD)
    data = response.json()["data"]
    assert (response.status_code, data["name"], data["has_key"], data["models"]) == (
        201,
        "open-router",
        True,
        [],
    )
    assert "sk-secret" not in response.text + (await client.get(BASE)).text
    offered = await client.get(f"{BASE}/{data['id']}/offered-models")
    assert offered.json()["data"] == ["big", "org/small"]


async def test_model_can_be_added_made_default_and_removed(client: AsyncClient) -> None:
    provider = await connect(client, "org/small")
    ref = "open-router/org/small"
    assert (await catalog(client))["models"] == [
        {"ref": ref, "provider": "open-router", "model": "org/small"}
    ]
    assert (await client.put("/api/v1/models/default", json={"ref": ref})).status_code == 204
    assert (await catalog(client))["default_ref"] == ref
    await client.delete(f"{BASE}/{provider['id']}/models/org/small")
    after = await catalog(client)
    assert (after["models"], after["default_ref"]) == ([], None)


async def test_failing_provider_or_model_is_not_saved(
    client: AsyncClient, model_gateway: FakeModelGateway
) -> None:
    provider = await connect(client)
    model_gateway.failure = "no tool support"
    response = await client.post(f"{BASE}/{provider['id']}/models", json={"model": "big"})
    assert response.status_code == 502 and "no tool support" in response.json()["error"]["message"]
    assert (await client.post(BASE, json=PAYLOAD | {"name": "other"})).status_code == 502
    [only] = (await client.get(BASE)).json()["data"]
    assert only["models"] == []


async def test_agent_keeps_its_model_and_cannot_use_a_missing_one(client: AsyncClient) -> None:
    provider = await connect(client, "big")
    agent = (await client.post("/api/v1/agents", json={"prompt": "find facts"})).json()["data"]
    url = f"/api/v1/agents/{agent['id']}"
    missing = await client.put(url, json={"spec": agent["spec"] | {"model": "nope/x"}})
    saved = await client.put(url, json={"spec": agent["spec"] | {"model": "open-router/big"}})
    assert missing.status_code == 422 and "nope/x" in missing.json()["error"]["message"]
    assert saved.json()["data"]["spec"]["model"] == "open-router/big"
    await client.delete(f"{BASE}/{provider['id']}")
    assert (await client.post(f"{url}/runs", json={"message": "hi"})).status_code == 422


async def test_azure_provider_keeps_its_api_version(client: AsyncClient) -> None:
    payload = {
        "name": "azure",
        "kind": "azure",
        "base_url": "https://r.openai.azure.com/openai/v1",
        "api_key": "k",
    }
    data = (await client.post(BASE, json=payload | {"api_version": "2024-10-21"})).json()["data"]
    assert (data["base_url"], data["api_version"]) == ("https://r.openai.azure.com", "2024-10-21")


async def test_unknown_default_and_duplicate_name_are_refused(client: AsyncClient) -> None:
    await connect(client)
    assert (await client.put("/api/v1/models/default", json={"ref": "a/b"})).status_code == 404
    assert (await client.post(BASE, json=PAYLOAD)).status_code == 409
