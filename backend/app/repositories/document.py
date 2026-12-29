from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select

from app.models.document import Document
from app.repositories.base import AsyncRepository


class DocumentRepository(AsyncRepository[Document]):
    model = Document

    async def find(self, agent_id: UUID, thread_id: str, title: str, kind: str) -> Document | None:
        query = select(Document).where(
            Document.agent_id == agent_id,
            Document.thread_id == thread_id,
            Document.title == title,
            Document.kind == kind,
        )
        return await self.session.scalar(query)

    async def list_for_agent(self, agent_id: UUID) -> Sequence[Document]:
        query = select(Document).where(Document.agent_id == agent_id).order_by(Document.updated_at.desc())
        return (await self.session.scalars(query)).all()
