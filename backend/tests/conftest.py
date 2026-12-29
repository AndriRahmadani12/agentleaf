from collections.abc import AsyncGenerator, AsyncIterator, Sequence
from typing import Any
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from langchain_core.language_models import BaseChatModel, FakeListChatModel
from langchain_core.messages import BaseMessage
from mcp.types import Tool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api.deps import get_architect, get_mcp_client, get_model_gateway, get_runtime
from app.core.exceptions import McpConnectionError, ModelConnectionError
from app.infrastructures.database import get_session
from app.infrastructures.llm import ProviderConnection, get_env_model
from app.main import create_app
from app.models import Base
from app.repositories.agent import AgentRepository
from app.schemas.agent_spec import AgentSpec
from app.schemas.run import RunEvent
from app.services.agent import AgentService
from app.services.builder import ModelRegistry, ToolRegistry


def make_spec(**overrides: Any) -> AgentSpec:
    data: dict[str, Any] = {
        "name": "Researcher",
        "description": "Finds facts.",
        "instructions": "Research the question and answer with sources.",
        "tools": ["current_time"],
        "subagents": [
            {
                "name": "fact-finder",
                "description": "Delegate fact lookups here.",
                "instructions": "Search and report facts.",
                "tools": ["wikipedia_search"],
            }
        ],
        "planning": True,
    }
    return AgentSpec.model_validate(data | overrides)


class FakeArchitect:
    def __init__(self) -> None:
        self.requests: list[str] = []

    async def design(self, prompt: str) -> AgentSpec:
        self.requests.append(prompt)
        return make_spec()

    async def revise(self, spec: AgentSpec, request: str) -> AgentSpec:
        self.requests.append(request)
        return spec.model_copy(update={"name": "Revised"})


class FakeMcpClient:
    def __init__(self) -> None:
        self.tools = ["search-docs"]
        self.down = False
        self.calls: list[tuple[Any, ...]] = []

    async def list_tools(self, url: str, token: str | None) -> list[Tool]:
        self.calls.append((url, token))
        if self.down:
            raise McpConnectionError("connection refused")
        schema = {"type": "object", "properties": {"config": {"type": "string"}}}
        return [Tool(name=name, description=f"Runs {name}", input_schema=schema) for name in self.tools]

    async def call_tool(self, url: str, token: str | None, name: str, arguments: dict[str, Any]) -> str:
        if self.down:
            raise McpConnectionError("connection refused")
        self.calls.append((url, token, name, arguments))
        return "found it"


class FakeModelGateway:
    """Builds a model that answers with the arguments it was built from."""

    def __init__(self) -> None:
        self.offered = ["big", "org/small"]
        self.failure: str | None = None

    def build(self, provider: ProviderConnection, model: str) -> BaseChatModel:
        return FakeListChatModel(
            responses=[f"{provider.kind} {provider.base_url} {provider.api_key} {model}"]
        )

    async def list_models(self, provider: ProviderConnection) -> list[str]:
        if self.failure:
            raise ModelConnectionError(self.failure)
        return self.offered

    async def check(self, llm: BaseChatModel) -> None:
        if self.failure:
            raise ModelConnectionError(self.failure)


def models_with(llm: Any) -> ModelRegistry:
    """A registry whose only model is `llm`, used as the default."""
    return ModelRegistry([], FakeModelGateway(), llm)  # type: ignore[arg-type]


class FakeRuntime:
    history: list[str] = []

    async def stream(
        self,
        spec: AgentSpec,
        message: str,
        thread_id: str | None = None,
        agent_id: UUID | None = None,
        history: Sequence[BaseMessage] = (),
    ) -> AsyncGenerator[RunEvent, None]:
        self.history = [m.text for m in history]
        yield RunEvent(type="answer", content=f"{spec.name}: {message}")
        yield RunEvent(type="done")


@pytest.fixture
def spec() -> AgentSpec:
    return make_spec()


@pytest.fixture
def registry() -> ToolRegistry:
    return ToolRegistry()


@pytest.fixture
def architect() -> FakeArchitect:
    return FakeArchitect()


@pytest.fixture
def model_gateway() -> FakeModelGateway:
    return FakeModelGateway()


@pytest.fixture
def mcp_client() -> FakeMcpClient:
    return FakeMcpClient()


@pytest.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def session(session_factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    async with session_factory() as db_session:
        yield db_session


@pytest.fixture
def agent_service(session: AsyncSession, architect: FakeArchitect, registry: ToolRegistry) -> AgentService:
    models = models_with(FakeListChatModel(responses=["ok"]))
    return AgentService(session, AgentRepository(session), architect, registry, models)  # type: ignore[arg-type]


@pytest.fixture
async def client(
    session: AsyncSession,
    architect: FakeArchitect,
    mcp_client: FakeMcpClient,
    model_gateway: FakeModelGateway,
) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_architect] = lambda: architect
    app.dependency_overrides[get_mcp_client] = lambda: mcp_client
    app.dependency_overrides[get_env_model] = lambda: FakeListChatModel(responses=["ok"])
    app.dependency_overrides[get_model_gateway] = lambda: model_gateway
    app.dependency_overrides[get_runtime] = FakeRuntime
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        yield http
