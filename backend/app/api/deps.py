from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructures.database import get_session, session_factory
from app.infrastructures.llm import ModelGateway, get_env_model
from app.infrastructures.mcp_client import McpClient
from app.repositories.agent import AgentRepository
from app.repositories.conversation import ConversationRepository
from app.repositories.document import DocumentRepository
from app.repositories.mcp_server import McpServerRepository
from app.repositories.model_provider import ModelProviderRepository
from app.services.agent import AgentService
from app.services.builder import (
    AgentArchitect,
    AgentRuntime,
    DocumentToolFactory,
    McpTool,
    ModelRegistry,
    ToolRegistry,
)
from app.services.builder.tools import BUILTIN_TOOLS
from app.services.conversation import ConversationService
from app.services.document import DocumentService
from app.services.mcp_server import McpServerService
from app.services.model_provider import ModelProviderService
from app.services.run import RunService

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_mcp_client() -> McpClient:
    return McpClient()


McpClientDep = Annotated[McpClient, Depends(get_mcp_client)]


def get_mcp_server_service(session: SessionDep, client: McpClientDep) -> McpServerService:
    return McpServerService(session, McpServerRepository(session), client)


McpServerServiceDep = Annotated[McpServerService, Depends(get_mcp_server_service)]


async def get_registry(servers: McpServerServiceDep, client: McpClientDep) -> ToolRegistry:
    mcp_tools: list[BaseTool] = [t for s in await servers.list() for t in McpTool.from_server(s, client)]
    return ToolRegistry([*BUILTIN_TOOLS, *DocumentToolFactory(session_factory).build_all(), *mcp_tools])


RegistryDep = Annotated[ToolRegistry, Depends(get_registry)]


def get_model_gateway() -> ModelGateway:
    return ModelGateway()


ModelGatewayDep = Annotated[ModelGateway, Depends(get_model_gateway)]


def get_model_provider_service(session: SessionDep, gateway: ModelGatewayDep) -> ModelProviderService:
    return ModelProviderService(session, ModelProviderRepository(session), gateway)


ModelProviderServiceDep = Annotated[ModelProviderService, Depends(get_model_provider_service)]


EnvModelDep = Annotated[BaseChatModel | None, Depends(get_env_model)]


async def get_model_registry(
    providers: ModelProviderServiceDep, gateway: ModelGatewayDep, env_model: EnvModelDep
) -> ModelRegistry:
    return ModelRegistry(await providers.list(), gateway, env_model)


ModelRegistryDep = Annotated[ModelRegistry, Depends(get_model_registry)]


def get_architect(models: ModelRegistryDep, registry: RegistryDep) -> AgentArchitect:
    return AgentArchitect(models, registry)


@lru_cache
def get_checkpointer() -> InMemorySaver:
    # process wide, it keeps conversation threads between runs
    return InMemorySaver()


def get_runtime(models: ModelRegistryDep, registry: RegistryDep) -> AgentRuntime:
    return AgentRuntime(models, registry, get_checkpointer())


def get_agent_service(
    session: SessionDep,
    architect: Annotated[AgentArchitect, Depends(get_architect)],
    registry: RegistryDep,
    models: ModelRegistryDep,
) -> AgentService:
    return AgentService(session, AgentRepository(session), architect, registry, models)


def get_conversation_service(session: SessionDep) -> ConversationService:
    return ConversationService(session, ConversationRepository(session), get_checkpointer())


ConversationServiceDep = Annotated[ConversationService, Depends(get_conversation_service)]


def get_run_service(
    session: SessionDep,
    runtime: Annotated[AgentRuntime, Depends(get_runtime)],
    registry: RegistryDep,
    models: ModelRegistryDep,
    conversations: ConversationServiceDep,
) -> RunService:
    return RunService(AgentRepository(session), runtime, registry, models, conversations)


def get_document_service(session: SessionDep) -> DocumentService:
    return DocumentService(session, DocumentRepository(session))


AgentServiceDep = Annotated[AgentService, Depends(get_agent_service)]
DocumentServiceDep = Annotated[DocumentService, Depends(get_document_service)]
RunServiceDep = Annotated[RunService, Depends(get_run_service)]
