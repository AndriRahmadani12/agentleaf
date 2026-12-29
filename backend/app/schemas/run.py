from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

RunEventType = Literal[
    "plan",
    "delegate",
    "tool_call",
    "tool_result",
    "document",
    "report",
    "message",
    "answer",
    "usage",
    "stopped",
    "error",
    "done",
]


class RunCreate(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    thread_id: str | None = Field(default=None, max_length=64)


class TodoItem(BaseModel):
    content: str
    status: str


class DocumentRef(BaseModel):
    id: str
    title: str


class TokenUsage(BaseModel):
    input: int
    output: int


class RunEvent(BaseModel):
    """`agent` is the subagent name, or None for the main agent."""

    type: RunEventType
    agent: str | None = None
    tool: str | None = None
    subagent: str | None = None
    content: str = ""
    args: dict[str, Any] | None = None
    todos: list[TodoItem] | None = None
    document: DocumentRef | None = None
    usage: TokenUsage | None = None
    at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def to_sse(self) -> str:
        return f"data: {self.model_dump_json(exclude_none=True)}\n\n"


class ToolInfo(BaseModel):
    """`server` is the MCP server the tool comes from, or None for a built in tool."""

    name: str
    description: str
    server: str | None = None
