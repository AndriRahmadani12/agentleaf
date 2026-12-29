from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import DocumentKind
from app.core.exceptions import DocumentNotFoundError
from app.models.document import Document
from app.repositories.document import DocumentRepository

MAX_TITLE_CHARS = 200


class DocumentService:
    def __init__(self, session: AsyncSession, repository: DocumentRepository) -> None:
        self._session = session
        self._repository = repository

    async def save(
        self,
        agent_id: UUID,
        thread_id: str,
        title: str,
        content: str,
        author: str | None,
        kind: DocumentKind = DocumentKind.MARKDOWN,
    ) -> Document:
        """Writing the same title and kind again in the same conversation replaces that document."""
        title = title.strip()[:MAX_TITLE_CHARS] or "Untitled"
        document = await self._repository.find(agent_id, thread_id, title, kind)
        if document is None:
            document = Document(
                agent_id=agent_id, thread_id=thread_id, title=title, kind=kind, content=content
            )
            await self._repository.add(document)
        document.content = content
        document.author = author
        await self._session.commit()
        await self._session.refresh(document)
        return document

    async def get(self, document_id: UUID) -> Document:
        document = await self._repository.get(document_id)
        if document is None:
            raise DocumentNotFoundError(document_id)
        return document

    async def list_for_agent(self, agent_id: UUID) -> Sequence[Document]:
        return await self._repository.list_for_agent(agent_id)
