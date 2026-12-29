from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentSummary(BaseModel):
    """`author` is the subagent name, or None when the main agent wrote it."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID
    thread_id: str
    title: str
    author: str | None
    updated_at: datetime


class DocumentRead(DocumentSummary):
    content: str
    created_at: datetime
