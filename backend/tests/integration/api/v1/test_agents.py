import json
from typing import Any
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.document import DocumentRepository
from app.services.document import DocumentService

BASE = "/api/v1/agents"


async def create(client: AsyncClient) -> dict[str, Any]:
    response = await client.post(BASE, json={"prompt": "a research agent"})
    assert response.status_code == 201
    return response.json()["data"]


async def test_create_list_get(client: AsyncClient) -> None:
    agent = await create(client)
    listed = (await client.get(BASE)).json()["data"]
    fetched = (await client.get(f"{BASE}/{agent['id']}")).json()["data"]
    assert [a["id"] for a in listed] == [agent["id"]]
    assert (listed[0]["subagent_count"], listed[0]["tool_count"]) == (1, 2)
    assert listed[0]["tool_names"] == ["current_time", "wikipedia_search"]
    assert fetched["spec"]["name"] == "Researcher"


async def test_update_spec_and_layout(client: AsyncClient) -> None:
    agent = await create(client)
    spec = agent["spec"] | {"name": "Edited"}
    response = await client.put(
        f"{BASE}/{agent['id']}", json={"spec": spec, "layout": {"main": {"x": 5, "y": 6}}}
    )
    data = response.json()["data"]
    assert (data["name"], data["layout"]["main"]) == ("Edited", {"x": 5.0, "y": 6.0})


async def test_invalid_spec_returns_readable_message(client: AsyncClient) -> None:
    agent = await create(client)
    spec = agent["spec"] | {"tools": ["warp"]}
    response = await client.put(f"{BASE}/{agent['id']}", json={"spec": spec})
    assert response.status_code == 422
    assert response.json()["error"]["message"].startswith("Unknown tools: warp.")


async def test_validation_error_names_the_field(client: AsyncClient) -> None:
    agent = await create(client)
    spec = agent["spec"]
    spec["subagents"][0]["instructions"] = " "
    response = await client.put(f"{BASE}/{agent['id']}", json={"spec": spec})
    message = response.json()["error"]["message"]
    assert response.status_code == 422
    assert message.startswith("subagent 1 instructions: Write at least a sentence")


async def test_too_long_name_is_rejected(client: AsyncClient) -> None:
    agent = await create(client)
    response = await client.put(f"{BASE}/{agent['id']}", json={"spec": agent["spec"] | {"name": "a" * 121}})
    assert response.status_code == 422
    assert response.json()["error"]["message"] == "name: This name is too long, keep it to 120 characters."


async def test_revise(client: AsyncClient) -> None:
    agent = await create(client)
    response = await client.post(f"{BASE}/{agent['id']}/revisions", json={"prompt": "rename"})
    assert response.json()["data"]["name"] == "Revised"


async def test_run_streams_sse_events(client: AsyncClient) -> None:
    agent = await create(client)
    response = await client.post(f"{BASE}/{agent['id']}/runs", json={"message": "hello"})
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [json.loads(line.removeprefix("data: ")) for line in response.text.splitlines() if line]
    assert [e["type"] for e in events] == ["answer", "done"]


async def test_delete_then_missing(client: AsyncClient) -> None:
    agent = await create(client)
    assert (await client.delete(f"{BASE}/{agent['id']}")).status_code == 204
    response = await client.get(f"{BASE}/{agent['id']}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "agent_not_found"


async def test_unknown_agent_run_is_404(client: AsyncClient) -> None:
    response = await client.post(f"{BASE}/{uuid4()}/runs", json={"message": "hi"})
    assert response.status_code == 404


async def test_documents_list_read_and_download(client: AsyncClient, session: AsyncSession) -> None:
    agent = await create(client)
    service = DocumentService(session, DocumentRepository(session))
    doc = await service.save(UUID(agent["id"]), "t1", "Market brief: Acme", "# Acme", "writer")

    listed = (await client.get(f"{BASE}/{agent['id']}/documents")).json()["data"]
    read = (await client.get(f"/api/v1/documents/{doc.id}")).json()["data"]
    download = await client.get(f"/api/v1/documents/{doc.id}/download")

    assert [d["title"] for d in listed] == ["Market brief: Acme"]
    assert (read["content"], read["author"]) == ("# Acme", "writer")
    assert download.text == "# Acme"
    assert 'filename="market-brief-acme.md"' in download.headers["content-disposition"]


async def test_missing_document_is_404(client: AsyncClient) -> None:
    response = await client.get(f"/api/v1/documents/{uuid4()}")
    assert (response.status_code, response.json()["error"]["code"]) == (404, "document_not_found")
