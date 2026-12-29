from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, update

from app.models.conversation import Conversation, ConversationTurn
from app.repositories.base import AsyncRepository


class ConversationRepository(AsyncRepository[Conversation]):
    model = Conversation

    async def list_for_agent(self, agent_id: UUID) -> Sequence[Conversation]:
        query = (
            select(Conversation)
            .where(Conversation.agent_id == agent_id)
            .order_by(Conversation.updated_at.desc())
        )
        return (await self.session.scalars(query)).all()

    async def turns(self, conversation_id: UUID) -> Sequence[ConversationTurn]:
        query = (
            select(ConversationTurn)
            .where(ConversationTurn.conversation_id == conversation_id)
            .order_by(ConversationTurn.created_at)
        )
        return (await self.session.scalars(query)).all()

    async def add_turn(self, conversation: Conversation, message: str) -> ConversationTurn:
        turn = ConversationTurn(conversation_id=conversation.id, message=message, events=[])
        conversation.updated_at = datetime.now(UTC)
        self.session.add(turn)
        await self.session.flush()
        return turn

    async def finish_turn(self, turn_id: UUID, answer: str | None, events: list[dict[str, Any]]) -> None:
        """Does nothing when the conversation was deleted while the agent worked."""
        await self.session.execute(
            update(ConversationTurn)
            .where(ConversationTurn.id == turn_id)
            .values(answer=answer, events=events)
        )
