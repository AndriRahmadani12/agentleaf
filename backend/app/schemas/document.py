from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import DocumentKind

type CellValue = str | bool | int | float | None


class Sheet(BaseModel):
    name: str = Field(description="Short sheet name, e.g. Revenue.")
    columns: list[str] = Field(description="Header of each column.")
    rows: list[list[CellValue]] = Field(
        description="One list per row, in column order. Give numbers as numbers and results, not formulas."
    )


class SpreadsheetContent(BaseModel):
    """What `content` holds, as JSON, when a document is a spreadsheet."""

    sheets: list[Sheet] = Field(min_length=1, description="The sheets of the workbook, in order.")


class DocumentSummary(BaseModel):
    """`author` is the subagent name, or None when the main agent wrote it."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID
    thread_id: str
    title: str
    kind: DocumentKind
    author: str | None
    updated_at: datetime


class DocumentRead(DocumentSummary):
    content: str
    created_at: datetime
