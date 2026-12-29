from typing import Any
from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.repositories.document import DocumentRepository
from app.services.document import DocumentService

DOCUMENT_TOOL = "write_document"

DESCRIPTION = (
    "Save a finished document for the user to read and download, written in Markdown. "
    "Use it for reports, briefs, plans, articles and any other deliverable. "
    "Saving again with the same title replaces that document. "
    "Keep scratch notes in write_file instead."
)


class WriteDocumentInput(BaseModel):
    title: str = Field(description="Short title the user will see, e.g. Market brief: Acme Corp.")
    content: str = Field(description="The full document in Markdown, with headings, lists and sources.")


class DocumentToolFactory:
    """Builds the write_document tool; each call opens its own session because tools run outside any request."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    def build(self) -> BaseTool:
        return StructuredTool.from_function(
            coroutine=self._write,
            name=DOCUMENT_TOOL,
            description=DESCRIPTION,
            args_schema=WriteDocumentInput,
            response_format="content_and_artifact",
        )

    async def _write(
        self, title: str, content: str, config: RunnableConfig
    ) -> tuple[str, dict[str, Any] | None]:
        configurable = config.get("configurable", {})
        agent_id, thread_id = configurable.get("agent_id"), configurable.get("thread_id")
        if not agent_id or not thread_id:
            return "error: documents can only be saved while the agent runs in the builder", None
        author = config.get("metadata", {}).get("lc_agent_name")
        async with self._session_factory() as session:
            service = DocumentService(session, DocumentRepository(session))
            document = await service.save(UUID(str(agent_id)), str(thread_id), title, content, author)
        message = f'Saved "{document.title}" ({len(content)} characters). The user can open and download it.'
        return message, {"id": str(document.id), "title": document.title}
