import asyncio
from functools import lru_cache
from typing import Any, Protocol
from urllib.parse import quote

import httpx
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.enums import ProviderKind
from app.core.exceptions import ModelConnectionError

OPENAI_URL = "https://api.openai.com/v1"
ANTHROPIC_URL = "https://api.anthropic.com"
GOOGLE_URL = "https://generativelanguage.googleapis.com/v1beta"
LIST_TIMEOUT = 20.0
CHECK_TIMEOUT = 90.0


@lru_cache
def get_env_model() -> BaseChatModel | None:
    """The model from backend/.env, None when it is not filled in."""
    # the Azure Foundry /openai/v1 endpoint speaks the plain OpenAI protocol, AzureChatOpenAI 404s on it
    settings = get_settings()
    if not settings.azure_openai_api_key:
        return None
    return ChatOpenAI(
        model=settings.azure_openai_api_model,
        api_key=SecretStr(settings.azure_openai_api_key),
        base_url=settings.azure_openai_api_base,
    )


@tool
def ping(text: str) -> str:
    """Echo the text back."""
    return text


class ProviderConnection(Protocol):
    @property
    def kind(self) -> str: ...
    @property
    def base_url(self) -> str | None: ...
    @property
    def api_key(self) -> str | None: ...
    @property
    def api_version(self) -> str | None: ...


class ModelGateway:
    """Talks to model providers. Anything without a protocol of its own goes over the OpenAI one."""

    def build(self, provider: ProviderConnection, model: str) -> BaseChatModel:
        # local servers such as Ollama need no key, but the clients refuse to start without one
        key = SecretStr(provider.api_key or "none")
        match provider.kind:
            case ProviderKind.ANTHROPIC:
                url = provider.base_url or ANTHROPIC_URL
                return ChatAnthropic(model_name=model, api_key=key, base_url=url, timeout=None, stop=None)
            case ProviderKind.GOOGLE:
                return ChatGoogleGenerativeAI(model=model, api_key=key)
            case ProviderKind.AZURE if provider.api_version:
                return AzureChatOpenAI(
                    azure_deployment=model,
                    api_key=key,
                    azure_endpoint=provider.base_url,
                    api_version=provider.api_version,
                )
            case ProviderKind.AZURE:
                return ChatOpenAI(model=model, api_key=key, base_url=f"{provider.base_url}/openai/v1")
            case _:
                return ChatOpenAI(model=model, api_key=key, base_url=provider.base_url or OPENAI_URL)

    async def list_models(self, provider: ProviderConnection) -> list[str]:
        """Model IDs the provider offers, empty when it has no listing."""
        if provider.kind == ProviderKind.AZURE:
            return await self._azure_deployments(provider)
        url, headers = self._listing_request(provider)
        return await self._fetch_ids(url, headers) or []

    async def _azure_deployments(self, provider: ProviderConnection) -> list[str]:
        """Azure's model list is its whole catalog, so it only proves the connection. Agents need deployments."""
        headers = {"api-key": provider.api_key or ""}
        root, version = f"{provider.base_url}/openai", provider.api_version
        listing = f"{root}/models?api-version={quote(version)}" if version else f"{root}/v1/models"
        if await self._fetch_ids(listing, headers) is None:
            raise ModelConnectionError(
                f"Azure knows no API version {version} at this URL"
                if version
                else "there is no Azure OpenAI at this URL"
            )
        try:
            # the last version that lists deployments with an API key, whichever version runs them
            return await self._fetch_ids(f"{root}/deployments?api-version=2022-12-01", headers) or []
        except ModelConnectionError:
            return []

    async def _fetch_ids(self, url: str, headers: dict[str, str]) -> list[str] | None:
        """None when there is nothing at the URL."""
        try:
            async with httpx.AsyncClient(timeout=LIST_TIMEOUT) as client:
                response = await client.get(url, headers=headers)
                if response.status_code == httpx.codes.NOT_FOUND:
                    return None
                response.raise_for_status()
                return sorted(self._model_ids(response.json()))
        except httpx.HTTPStatusError as exc:
            raise ModelConnectionError(self._status_reason(exc.response)) from exc
        except (httpx.HTTPError, httpx.InvalidURL) as exc:
            raise ModelConnectionError(f"{url} did not answer ({exc or type(exc).__name__})") from exc
        except ValueError as exc:
            raise ModelConnectionError(f"{url} did not answer with a list of models") from exc

    async def check(self, llm: BaseChatModel) -> None:
        """Agents cannot work without tool calls, so the trial call carries a tool."""
        try:
            async with asyncio.timeout(CHECK_TIMEOUT):
                await llm.bind_tools([ping]).ainvoke("Reply with the word ok.")
        except TimeoutError as exc:
            raise ModelConnectionError("the model took too long to answer") from exc
        except Exception as exc:
            raise ModelConnectionError(self._error_reason(exc)) from exc

    @staticmethod
    def _listing_request(provider: ProviderConnection) -> tuple[str, dict[str, str]]:
        key = provider.api_key or ""
        if provider.kind == ProviderKind.ANTHROPIC:
            headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
            return f"{provider.base_url or ANTHROPIC_URL}/v1/models?limit=1000", headers
        if provider.kind == ProviderKind.GOOGLE:
            return f"{GOOGLE_URL}/models?pageSize=1000", {"x-goog-api-key": key}
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        return f"{provider.base_url or OPENAI_URL}/models", headers

    @staticmethod
    def _model_ids(payload: Any) -> set[str]:
        """Most send {"data": [{"id"}]}, Google {"models": [{"name"}]}, a few a bare list."""
        if isinstance(payload, dict):
            payload = payload.get("data") or payload.get("models") or []
        if not isinstance(payload, list):
            raise ValueError("unexpected listing")
        ids = (item.get("id") or item.get("name") for item in payload if isinstance(item, dict))
        return {str(model_id).removeprefix("models/") for model_id in ids if model_id}

    @staticmethod
    def _status_reason(response: httpx.Response) -> str:
        if response.status_code in (httpx.codes.UNAUTHORIZED, httpx.codes.FORBIDDEN):
            return "the provider refused the API key"
        if response.status_code == httpx.codes.BAD_REQUEST and "API key" in response.text:
            return "the provider refused the API key"  # google sends 400 instead of 401
        return f"the provider answered with status {response.status_code}"

    @staticmethod
    def _error_reason(exc: Exception) -> str:
        body = getattr(exc, "body", None)
        error = body.get("error", body) if isinstance(body, dict) else None
        message = error.get("message") if isinstance(error, dict) else error
        return str(message or exc or type(exc).__name__).rstrip(".")
