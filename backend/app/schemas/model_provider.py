from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, field_validator

from app.core.enums import ProviderKind
from app.schemas.common import short_slug


class ModelProviderCreate(BaseModel):
    name: str
    kind: ProviderKind = ProviderKind.OPENAI
    base_url: HttpUrl | None = None
    api_key: SecretStr | None = None

    @field_validator("name")
    @classmethod
    def slugify(cls, value: str) -> str:
        return short_slug(value)


class ModelProviderRead(BaseModel):
    """The API key itself is never returned."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    kind: ProviderKind
    base_url: str | None
    has_key: bool
    models: list[str]
    updated_at: datetime


class ModelAdd(BaseModel):
    model: str = Field(min_length=1, max_length=200)


class ModelInfo(BaseModel):
    """`ref` is what an agent spec stores: the provider name, a slash, then the model ID."""

    ref: str
    provider: str
    model: str


class ModelCatalog(BaseModel):
    """`default_ref` is None while the default comes from backend/.env, whose model is `env_model`."""

    default_ref: str | None
    env_model: str | None
    models: list[ModelInfo]


class DefaultModelUpdate(BaseModel):
    ref: str | None
