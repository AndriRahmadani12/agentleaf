from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import ConversationServiceDep
from app.schemas.common import ResponseEnvelope
from app.schemas.conversation import ConversationRead, ConversationSummary, ConversationTurnRead

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID, service: ConversationServiceDep
) -> ResponseEnvelope[ConversationRead]:
    summary = ConversationSummary.model_validate(await service.get(conversation_id))
    turns = [ConversationTurnRead.model_validate(t) for t in await service.turns(conversation_id)]
    return ResponseEnvelope(data=ConversationRead(**summary.model_dump(), turns=turns))


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: UUID, service: ConversationServiceDep) -> None:
    await service.delete(conversation_id)
