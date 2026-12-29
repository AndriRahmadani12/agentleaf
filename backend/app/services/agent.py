from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AgentNotFoundError
from app.models.agent import Agent
from app.repositories.agent import AgentRepository
from app.schemas.agent import AgentCreate, AgentRevise, AgentUpdate
from app.schemas.agent_spec import AgentSpec
from app.services.builder import AgentArchitect, ModelRegistry, ToolRegistry


class AgentService:
    def __init__(
        self,
        session: AsyncSession,
        repository: AgentRepository,
        architect: AgentArchitect,
        registry: ToolRegistry,
        models: ModelRegistry,
    ) -> None:
        self._session = session
        self._repository = repository
        self._architect = architect
        self._registry = registry
        self._models = models

    async def list(self) -> Sequence[Agent]:
        return await self._repository.list_recent()

    async def get(self, agent_id: UUID) -> Agent:
        agent = await self._repository.get(agent_id)
        if agent is None:
            raise AgentNotFoundError(agent_id)
        return agent

    async def create(self, payload: AgentCreate) -> Agent:
        spec = await self._architect.design(payload.prompt)
        agent = Agent(prompt=payload.prompt, layout={}, **self._spec_fields(spec))
        await self._repository.add(agent)
        return await self._commit(agent)

    async def update(self, agent_id: UUID, payload: AgentUpdate) -> Agent:
        agent = await self.get(agent_id)
        if payload.spec is not None:
            self._registry.validate(payload.spec)
            self._models.validate(payload.spec)
            self._apply_spec(agent, payload.spec)
        if payload.layout is not None:
            agent.layout = {key: pos.model_dump() for key, pos in payload.layout.items()}
        return await self._commit(agent)

    async def revise(self, agent_id: UUID, payload: AgentRevise) -> Agent:
        agent = await self.get(agent_id)
        spec = await self._architect.revise(AgentSpec.model_validate(agent.spec), payload.prompt)
        self._apply_spec(agent, spec)
        return await self._commit(agent)

    async def delete(self, agent_id: UUID) -> None:
        await self._repository.delete(await self.get(agent_id))
        await self._session.commit()

    def _apply_spec(self, agent: Agent, spec: AgentSpec) -> None:
        for field, value in self._spec_fields(spec).items():
            setattr(agent, field, value)

    @staticmethod
    def _spec_fields(spec: AgentSpec) -> dict[str, object]:
        return {"name": spec.name, "description": spec.description, "spec": spec.model_dump()}

    async def _commit(self, agent: Agent) -> Agent:
        await self._session.commit()
        await self._session.refresh(agent)
        return agent
