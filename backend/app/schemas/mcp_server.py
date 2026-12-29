from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, HttpUrl, SecretStr, field_validator

from app.schemas.common import short_slug


class McpServerCreate(BaseModel):
    name: str
    url: HttpUrl
    token: SecretStr | None = None

    @field_validator("name")
    @classmethod
    def slugify(cls, value: str) -> str:
        return short_slug(value)


class McpToolDefinition(BaseModel):
    name: str
    description: str = ""
    input_schema: dict[str, Any]


class McpToolRead(BaseModel):
    name: str
    description: str


class McpServerRead(BaseModel):
    """The access token itself is never returned."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    url: str
    has_token: bool
    tools: list[McpToolRead]
    updated_at: datetime
