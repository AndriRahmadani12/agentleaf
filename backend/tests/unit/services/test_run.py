from uuid import uuid4

import pytest
from langchain_core.language_models import FakeListChatModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AgentNotFoundError, AgentSpecInvalidError
from app.models import Agent
from app.repositories.agent import AgentRepository
from app.schemas.run import RunCreate
from app.services.builder import ToolRegistry
from app.services.run import RunService
from tests.conftest import FakeRuntime, make_spec, models_with


@pytest.fixture
def run_service(session: AsyncSession, registry: ToolRegistry) -> RunService:
    models = models_with(FakeListChatModel(responses=["ok"]))
    return RunService(AgentRepository(session), FakeRuntime(), registry, models)  # type: ignore[arg-type]


async def store(session: AsyncSession, spec: dict) -> Agent:
    agent = Agent(name="a", description="", prompt="p", spec=spec, layout={})
    session.add(agent)
    await session.commit()
    return agent


async def test_start_streams_runtime_events(run_service: RunService, session: AsyncSession) -> None:
    agent = await store(session, make_spec().model_dump())
    events = [e async for e in await run_service.start(agent.id, RunCreate(message="hi"))]
    assert [e.type for e in events] == ["answer", "done"]
    assert events[0].content == "Researcher: hi"


async def test_start_rejects_missing_agent(run_service: RunService) -> None:
    with pytest.raises(AgentNotFoundError):
        await run_service.start(uuid4(), RunCreate(message="hi"))


async def test_start_validates_before_streaming(run_service: RunService, session: AsyncSession) -> None:
    agent = await store(session, make_spec(tools=["ghost"]).model_dump())
    with pytest.raises(AgentSpecInvalidError):
        await run_service.start(agent.id, RunCreate(message="hi"))
