from uuid import UUID, uuid4

import pytest
from langchain_core.language_models import FakeListChatModel
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AgentNotFoundError, AgentSpecInvalidError, ConversationNotFoundError
from app.models import Agent
from app.repositories.agent import AgentRepository
from app.repositories.conversation import ConversationRepository
from app.schemas.run import RunCreate
from app.services.builder import ToolRegistry
from app.services.conversation import ConversationService
from app.services.run import RunService
from tests.conftest import FakeRuntime, make_spec, models_with


@pytest.fixture
def runtime() -> FakeRuntime:
    return FakeRuntime()


@pytest.fixture
def conversations(session: AsyncSession) -> ConversationService:
    return ConversationService(session, ConversationRepository(session), InMemorySaver())


@pytest.fixture
def run_service(
    session: AsyncSession,
    registry: ToolRegistry,
    runtime: FakeRuntime,
    conversations: ConversationService,
) -> RunService:
    models = models_with(FakeListChatModel(responses=["ok"]))
    return RunService(AgentRepository(session), runtime, registry, models, conversations)  # type: ignore[arg-type]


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


async def ask(run_service: RunService, agent: Agent, message: str, thread_id: UUID) -> None:
    [e async for e in await run_service.start(agent.id, RunCreate(message=message, thread_id=thread_id))]


async def test_a_conversation_is_saved_and_continued(
    run_service: RunService,
    runtime: FakeRuntime,
    conversations: ConversationService,
    session: AsyncSession,
) -> None:
    agent, thread_id = await store(session, make_spec().model_dump()), uuid4()
    await ask(run_service, agent, "first\n question", thread_id)
    assert runtime.history == []
    await ask(run_service, agent, "second", thread_id)
    assert runtime.history == ["first\n question", "Researcher: first\n question"]

    [conversation] = await conversations.list_for_agent(agent.id)
    assert (conversation.id, conversation.title) == (thread_id, "first question")
    turns = await conversations.turns(thread_id)
    assert [t.message for t in turns] == ["first\n question", "second"]
    assert [e["type"] for e in turns[1].events] == ["answer", "done"]


async def test_a_stopped_run_keeps_what_happened(
    run_service: RunService, conversations: ConversationService, session: AsyncSession
) -> None:
    agent, thread_id = await store(session, make_spec().model_dump()), uuid4()
    events = await run_service.start(agent.id, RunCreate(message="hi", thread_id=thread_id))
    await anext(events)
    await events.aclose()
    [turn] = await conversations.turns(thread_id)
    assert [e["type"] for e in turn.events] == ["answer"]


async def test_another_agents_conversation_is_off_limits(
    run_service: RunService, session: AsyncSession
) -> None:
    owner, other = [await store(session, make_spec().model_dump()) for _ in range(2)]
    thread_id = uuid4()
    await ask(run_service, owner, "hi", thread_id)
    with pytest.raises(ConversationNotFoundError):
        await ask(run_service, other, "hi", thread_id)


async def test_a_rejected_run_leaves_no_conversation(
    run_service: RunService, conversations: ConversationService, session: AsyncSession
) -> None:
    agent = await store(session, make_spec(tools=["ghost"]).model_dump())
    with pytest.raises(AgentSpecInvalidError):
        await run_service.start(agent.id, RunCreate(message="hi"))
    assert not await conversations.list_for_agent(agent.id)
