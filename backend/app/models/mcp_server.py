from typing import Any

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, JSONType, TimestampMixin


class McpServer(IdMixin, TimestampMixin, Base):
    __tablename__ = "mcp_servers"

    name: Mapped[str] = mapped_column(String(24), unique=True)
    url: Mapped[str] = mapped_column(Text)
    token: Mapped[str | None] = mapped_column(Text)
    # tool definitions as last reported by the server, so building an agent needs no network call
    tools: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, default=list)

    @property
    def has_token(self) -> bool:
        return bool(self.token)
