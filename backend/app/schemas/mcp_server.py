import re
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, HttpUrl, SecretStr, field_validator

NON_SLUG = re.compile(r"[^a-z0-9]+")
MAX_NAME_CHARS = 24


class McpServerCreate(BaseModel):
    name: str
    url: HttpUrl
    token: SecretStr | None = None

    @field_validator("name")
    @classmethod
    def slugify(cls, value: str) -> str:
        slug = NON_SLUG.sub("-", value.lower()).strip("-")
        if not slug:
            raise ValueError("Give the server a name made of letters or digits.")
        if len(slug) > MAX_NAME_CHARS:
            raise ValueError(f"This name is too long, keep it to {MAX_NAME_CHARS} characters.")
        return slug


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
