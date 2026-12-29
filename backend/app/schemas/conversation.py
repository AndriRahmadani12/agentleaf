from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.run import RunEvent


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID
    title: str
    updated_at: datetime


class ConversationTurnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message: str
    events: list[RunEvent]
    created_at: datetime


class ConversationRead(ConversationSummary):
    turns: list[ConversationTurnRead]
