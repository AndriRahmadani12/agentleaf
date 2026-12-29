from typing import Any

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, JSONType, TimestampMixin


class Agent(IdMixin, TimestampMixin, Base):
    __tablename__ = "agents"

    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    prompt: Mapped[str] = mapped_column(Text)
    spec: Mapped[dict[str, Any]] = mapped_column(JSONType)
    layout: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)

    @property
    def subagent_count(self) -> int:
        return len(self.spec.get("subagents", []))

    @property
    def tool_names(self) -> list[str]:
        tools = set(self.spec.get("tools", []))
        for sub in self.spec.get("subagents", []):
            tools.update(sub.get("tools", []))
        return sorted(tools)

    @property
    def tool_count(self) -> int:
        return len(self.tool_names)
