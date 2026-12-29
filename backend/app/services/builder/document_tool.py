from typing import Any
from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.enums import DocumentKind
from app.repositories.document import DocumentRepository
from app.schemas.document import Sheet, SpreadsheetContent
from app.services.document import DocumentService

DOCUMENT_TOOL = "write_document"
SPREADSHEET_TOOL = "write_spreadsheet"
DOCUMENT_TOOLS = frozenset({DOCUMENT_TOOL, SPREADSHEET_TOOL})

DESCRIPTION = (
    "Save a finished document for the user to read and download, written in Markdown. "
    "Use it for reports, briefs, plans, articles and any other deliverable. "
    "Saving again with the same title replaces that document. "
    "Keep scratch notes in write_file instead."
)

SPREADSHEET_DESCRIPTION = (
    "Save a finished Excel workbook (.xlsx) for the user to read and download. "
    "Use it for tables, lists, budgets, comparisons and any other data the user will sort, filter or calculate with. "
    "Saving again with the same title replaces that workbook."
)


class WriteDocumentInput(BaseModel):
    title: str = Field(description="Short title the user will see, e.g. Market brief: Acme Corp.")
    content: str = Field(description="The full document in Markdown, with headings, lists and sources.")


class WriteSpreadsheetInput(SpreadsheetContent):
    title: str = Field(description="Short title the user will see, e.g. Competitor prices.")


class DocumentToolFactory:
    """Builds the tools that save documents; each call opens its own session because tools run outside any request."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    def build_all(self) -> list[BaseTool]:
        return [self.build(), self.build_spreadsheet()]

    def build_spreadsheet(self) -> BaseTool:
        return StructuredTool.from_function(
            coroutine=self._write_spreadsheet,
            name=SPREADSHEET_TOOL,
            description=SPREADSHEET_DESCRIPTION,
            args_schema=WriteSpreadsheetInput,
            response_format="content_and_artifact",
        )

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
        return await self._save(title, content, DocumentKind.MARKDOWN, config)

    async def _write_spreadsheet(
        self, title: str, sheets: list[Sheet], config: RunnableConfig
    ) -> tuple[str, dict[str, Any] | None]:
        content = SpreadsheetContent(sheets=sheets).model_dump_json()
        return await self._save(title, content, DocumentKind.SPREADSHEET, config)

    async def _save(
        self, title: str, content: str, kind: DocumentKind, config: RunnableConfig
    ) -> tuple[str, dict[str, Any] | None]:
        configurable = config.get("configurable", {})
        agent_id, thread_id = configurable.get("agent_id"), configurable.get("thread_id")
        if not agent_id or not thread_id:
            return "error: documents can only be saved while the agent runs in the builder", None
        author = config.get("metadata", {}).get("lc_agent_name")
        async with self._session_factory() as session:
            service = DocumentService(session, DocumentRepository(session))
            document = await service.save(UUID(str(agent_id)), str(thread_id), title, content, author, kind)
        return f'Saved "{document.title}". The user can open and download it.', {
            "id": str(document.id),
            "title": document.title,
        }
