from uuid import uuid4

from httpx import AsyncClient

AGENTS = "/api/v1/agents"
CONVERSATIONS = "/api/v1/conversations"


async def test_run_then_read_and_delete_the_conversation(client: AsyncClient) -> None:
    agent = (await client.post(AGENTS, json={"prompt": "research things for me"})).json()["data"]
    thread_id = str(uuid4())
    await client.post(f"{AGENTS}/{agent['id']}/runs", json={"message": "hello", "thread_id": thread_id})

    [listed] = (await client.get(f"{AGENTS}/{agent['id']}/conversations")).json()["data"]
    assert (listed["id"], listed["title"]) == (thread_id, "hello")
    read = (await client.get(f"{CONVERSATIONS}/{thread_id}")).json()["data"]
    assert [e["type"] for e in read["turns"][0]["events"]] == ["answer", "done"]

    assert (await client.delete(f"{CONVERSATIONS}/{thread_id}")).status_code == 204
    assert (await client.get(f"{CONVERSATIONS}/{thread_id}")).status_code == 404


async def test_conversations_of_a_missing_agent(client: AsyncClient) -> None:
    assert (await client.get(f"{AGENTS}/{uuid4()}/conversations")).status_code == 404
