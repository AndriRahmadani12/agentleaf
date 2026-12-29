from collections.abc import Sequence
from uuid import UUID, uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConversationNotFoundError
from app.models.conversation import Conversation, ConversationTurn
from app.repositories.conversation import ConversationRepository
from app.schemas.run import RunEvent

MAX_TITLE_CHARS = 200


class ConversationService:
    def __init__(
        self, session: AsyncSession, repository: ConversationRepository, checkpointer: BaseCheckpointSaver
    ) -> None:
        self._session = session
        self._repository = repository
        self._checkpointer = checkpointer

    async def list_for_agent(self, agent_id: UUID) -> Sequence[Conversation]:
        return await self._repository.list_for_agent(agent_id)

    async def get(self, conversation_id: UUID) -> Conversation:
        conversation = await self._repository.get(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        return conversation

    async def turns(self, conversation_id: UUID) -> Sequence[ConversationTurn]:
        return await self._repository.turns(conversation_id)

    async def delete(self, conversation_id: UUID) -> None:
        await self._repository.delete(await self.get(conversation_id))
        await self._session.commit()
        await self._checkpointer.adelete_thread(str(conversation_id))

    async def start_turn(
        self, agent_id: UUID, conversation_id: UUID | None, message: str
    ) -> ConversationTurn:
        """Opens the conversation on its first question, with that question as the title."""
        conversation = await self._repository.get(conversation_id) if conversation_id else None
        if conversation is None:
            title = " ".join(message.split())[:MAX_TITLE_CHARS]
            conversation = await self._repository.add(
                Conversation(id=conversation_id or uuid4(), agent_id=agent_id, title=title)
            )
        elif conversation.agent_id != agent_id:
            raise ConversationNotFoundError(conversation.id)
        turn = await self._repository.add_turn(conversation, message)
        await self._session.commit()
        return turn

    async def finish_turn(self, turn_id: UUID, events: list[RunEvent]) -> None:
        answer = next((e.content.replace("\x00", "") for e in reversed(events) if e.type == "answer"), None)
        saved = [e.model_dump(mode="json", exclude_none=True) for e in events]
        await self._repository.finish_turn(turn_id, answer, saved)
        await self._session.commit()
