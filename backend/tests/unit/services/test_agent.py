from uuid import uuid4

import pytest

from app.core.exceptions import AgentNotFoundError, AgentSpecInvalidError
from app.schemas.agent import AgentCreate, AgentRevise, AgentUpdate, NodePosition
from app.services.agent import AgentService
from tests.conftest import FakeArchitect, make_spec


async def test_create_designs_and_stores_the_spec(
    agent_service: AgentService, architect: FakeArchitect
) -> None:
    agent = await agent_service.create(AgentCreate(prompt="a research agent"))
    assert architect.requests == ["a research agent"]
    assert agent.name == "Researcher"
    assert agent.spec["subagents"][0]["name"] == "fact-finder"
    assert agent.layout == {}


async def test_update_applies_spec_and_layout(agent_service: AgentService) -> None:
    agent = await agent_service.create(AgentCreate(prompt="any agent"))
    payload = AgentUpdate(spec=make_spec(name="Renamed"), layout={"main": NodePosition(x=1, y=2)})
    updated = await agent_service.update(agent.id, payload)
    assert updated.name == "Renamed"
    assert updated.layout == {"main": {"x": 1, "y": 2}}


async def test_update_rejects_unknown_tools(agent_service: AgentService) -> None:
    agent = await agent_service.create(AgentCreate(prompt="any agent"))
    with pytest.raises(AgentSpecInvalidError):
        await agent_service.update(agent.id, AgentUpdate(spec=make_spec(tools=["warp"])))


async def test_revise_replaces_spec_with_architect_result(agent_service: AgentService) -> None:
    agent = await agent_service.create(AgentCreate(prompt="any agent"))
    revised = await agent_service.revise(agent.id, AgentRevise(prompt="rename it"))
    assert revised.name == "Revised"


async def test_list_and_delete(agent_service: AgentService) -> None:
    agent = await agent_service.create(AgentCreate(prompt="any agent"))
    assert [a.id for a in await agent_service.list()] == [agent.id]
    await agent_service.delete(agent.id)
    assert await agent_service.list() == []


async def test_get_missing_agent_raises(agent_service: AgentService) -> None:
    with pytest.raises(AgentNotFoundError):
        await agent_service.get(uuid4())
