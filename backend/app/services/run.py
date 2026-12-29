from collections.abc import AsyncIterator
from uuid import UUID

from app.core.exceptions import AgentNotFoundError
from app.repositories.agent import AgentRepository
from app.schemas.agent_spec import AgentSpec
from app.schemas.run import RunCreate, RunEvent
from app.services.builder import AgentRuntime, ModelRegistry, ToolRegistry


class RunService:
    def __init__(
        self,
        repository: AgentRepository,
        runtime: AgentRuntime,
        registry: ToolRegistry,
        models: ModelRegistry,
    ) -> None:
        self._repository = repository
        self._runtime = runtime
        self._registry = registry
        self._models = models

    async def start(self, agent_id: UUID, payload: RunCreate) -> AsyncIterator[RunEvent]:
        """Loads and validates eagerly so errors surface as HTTP errors, then returns the lazy event stream."""
        agent = await self._repository.get(agent_id)
        if agent is None:
            raise AgentNotFoundError(agent_id)
        spec = AgentSpec.model_validate(agent.spec)
        self._registry.validate(spec)
        self._models.validate(spec)
        self._models.resolve(spec.model)
        return self._runtime.stream(spec, payload.message, payload.thread_id, agent_id)
