from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, JSONType, TimestampMixin


class ModelProvider(IdMixin, TimestampMixin, Base):
    __tablename__ = "model_providers"

    name: Mapped[str] = mapped_column(String(24), unique=True)
    kind: Mapped[str] = mapped_column(String(20))
    base_url: Mapped[str | None] = mapped_column(Text)
    api_key: Mapped[str | None] = mapped_column(Text)
    models: Mapped[list[str]] = mapped_column(JSONType, default=list)
    # set on at most one provider, the model used when an agent does not pick one
    default_model: Mapped[str | None] = mapped_column(Text)

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)
