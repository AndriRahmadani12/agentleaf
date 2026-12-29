from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructures.database import get_session, session_factory
from app.infrastructures.llm import get_chat_model
from app.repositories.agent import AgentRepository
from app.repositories.document import DocumentRepository
from app.services.agent import AgentService
from app.services.builder import AgentArchitect, AgentRuntime, DocumentToolFactory, ToolRegistry
from app.services.builder.tools import BUILTIN_TOOLS
from app.services.document import DocumentService
from app.services.run import RunService

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@lru_cache
def get_registry() -> ToolRegistry:
    return ToolRegistry([*BUILTIN_TOOLS, *DocumentToolFactory(session_factory).build_all()])


def get_architect(registry: Annotated[ToolRegistry, Depends(get_registry)]) -> AgentArchitect:
    return AgentArchitect(get_chat_model(), registry)


@lru_cache
def get_runtime() -> AgentRuntime:
    # one process wide runtime so its in-memory checkpointer keeps conversation threads between runs
    return AgentRuntime(get_chat_model(), get_registry())


RegistryDep = Annotated[ToolRegistry, Depends(get_registry)]


def get_agent_service(
    session: SessionDep,
    architect: Annotated[AgentArchitect, Depends(get_architect)],
    registry: RegistryDep,
) -> AgentService:
    return AgentService(session, AgentRepository(session), architect, registry)


def get_run_service(
    session: SessionDep,
    runtime: Annotated[AgentRuntime, Depends(get_runtime)],
    registry: RegistryDep,
) -> RunService:
    return RunService(AgentRepository(session), runtime, registry)


def get_document_service(session: SessionDep) -> DocumentService:
    return DocumentService(session, DocumentRepository(session))


AgentServiceDep = Annotated[AgentService, Depends(get_agent_service)]
DocumentServiceDep = Annotated[DocumentService, Depends(get_document_service)]
RunServiceDep = Annotated[RunService, Depends(get_run_service)]
