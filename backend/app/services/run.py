from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from uuid import UUID

from anyio import CancelScope
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from app.core.exceptions import AgentNotFoundError
from app.models.conversation import ConversationTurn
from app.repositories.agent import AgentRepository
from app.schemas.agent_spec import AgentSpec
from app.schemas.run import RunCreate, RunEvent
from app.services.builder import AgentRuntime, ModelRegistry, ToolRegistry
from app.services.conversation import ConversationService


class RunService:
    def __init__(
        self,
        repository: AgentRepository,
        runtime: AgentRuntime,
        registry: ToolRegistry,
        models: ModelRegistry,
        conversations: ConversationService,
    ) -> None:
        self._repository = repository
        self._runtime = runtime
        self._registry = registry
        self._models = models
        self._conversations = conversations

    async def start(self, agent_id: UUID, payload: RunCreate) -> AsyncGenerator[RunEvent, None]:
        """Loads and validates eagerly so errors surface as HTTP errors, then returns the lazy event stream."""
        agent = await self._repository.get(agent_id)
        if agent is None:
            raise AgentNotFoundError(agent_id)
        spec = AgentSpec.model_validate(agent.spec)
        self._registry.validate(spec)
        self._models.validate(spec)
        self._models.resolve(spec.model)
        turn = await self._conversations.start_turn(agent_id, payload.thread_id, payload.message)
        earlier = [t for t in await self._conversations.turns(turn.conversation_id) if t.id != turn.id]
        events = self._runtime.stream(
            spec, payload.message, str(turn.conversation_id), agent_id, self._as_messages(earlier)
        )
        return self._record(turn.id, events)

    @staticmethod
    def _as_messages(turns: Sequence[ConversationTurn]) -> list[BaseMessage]:
        messages: list[BaseMessage] = []
        for turn in turns:
            messages.append(HumanMessage(turn.message))
            if turn.answer:
                messages.append(AIMessage(turn.answer))
        return messages

    async def _record(
        self, turn_id: UUID, events: AsyncGenerator[RunEvent, None]
    ) -> AsyncGenerator[RunEvent, None]:
        seen: list[RunEvent] = []
        try:
            async with aclosing(events):
                async for event in events:
                    seen.append(event)
                    yield event
        finally:
            # the stop button cancels this request, what happened so far is still saved
            with CancelScope(shield=True):
                await self._conversations.finish_turn(turn_id, seen)
