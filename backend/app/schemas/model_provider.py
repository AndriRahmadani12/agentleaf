from datetime import datetime
from typing import Self
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, field_validator, model_validator

from app.core.enums import ProviderKind
from app.schemas.common import short_slug


class ModelProviderCreate(BaseModel):
    name: str
    kind: ProviderKind = ProviderKind.OPENAI
    base_url: HttpUrl | None = None
    api_key: SecretStr | None = None
    api_version: str | None = Field(default=None, max_length=40)

    @field_validator("name")
    @classmethod
    def slugify(cls, value: str) -> str:
        return short_slug(value)

    @model_validator(mode="after")
    def read_azure_url(self) -> Self:
        """Azure shows URLs with the deployment and version in them, only the part before /openai is the endpoint."""
        self.api_version = (self.api_version or "").strip() or None
        if self.kind != ProviderKind.AZURE:
            self.api_version = None
            return self
        if self.base_url is None:
            raise ValueError("Azure OpenAI needs the URL of your resource.")
        url = urlsplit(str(self.base_url))
        self.api_version = self.api_version or parse_qs(url.query).get("api-version", [None])[0]
        path = f"{url.path}/".partition("/openai/")[0].rstrip("/")
        self.base_url = HttpUrl(f"{url.scheme}://{url.netloc}{path}")
        return self


class ModelProviderRead(BaseModel):
    """The API key itself is never returned."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    kind: ProviderKind
    base_url: str | None
    api_version: str | None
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
