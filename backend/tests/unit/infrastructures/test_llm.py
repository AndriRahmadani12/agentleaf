from typing import Any

import httpx
import pytest
from langchain_openai import AzureChatOpenAI, ChatOpenAI

from app.core.exceptions import ModelConnectionError
from app.infrastructures import llm
from app.infrastructures.llm import ModelGateway
from app.models import ModelProvider


def provider(
    kind: str = "openai", url: str | None = None, key: str | None = "secret", version: str | None = None
) -> ModelProvider:
    return ModelProvider(name="p", kind=kind, base_url=url, api_key=key, api_version=version)


def answer_with(monkeypatch: pytest.MonkeyPatch, status: int, payload: Any) -> list[httpx.Request]:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=payload)

    real = httpx.AsyncClient
    monkeypatch.setattr(llm.httpx, "AsyncClient", lambda **_: real(transport=httpx.MockTransport(handle)))
    return seen


@pytest.mark.parametrize(
    ("kind", "payload", "header"),
    [
        ("openai", {"data": [{"id": "b"}, {"id": "a"}]}, "authorization"),
        ("openai", [{"id": "a"}, {"id": "b"}], "authorization"),
        ("anthropic", {"data": [{"id": "a"}, {"id": "b"}]}, "x-api-key"),
        ("google", {"models": [{"name": "models/a"}, {"name": "models/b"}]}, "x-goog-api-key"),
    ],
)
async def test_lists_models_of_every_kind(
    monkeypatch: pytest.MonkeyPatch, kind: str, payload: Any, header: str
) -> None:
    seen = answer_with(monkeypatch, 200, payload)
    assert await ModelGateway().list_models(provider(kind)) == ["a", "b"]
    assert "secret" in seen[0].headers[header] and "secret" not in str(seen[0].url)


@pytest.mark.parametrize(
    ("status", "payload"), [(401, {}), (400, {"error": {"message": "API key not valid."}})]
)
async def test_refused_key_is_explained(monkeypatch: pytest.MonkeyPatch, status: int, payload: Any) -> None:
    answer_with(monkeypatch, status, payload)
    with pytest.raises(ModelConnectionError, match="refused the API key"):
        await ModelGateway().list_models(provider())


async def test_provider_without_a_listing_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    answer_with(monkeypatch, 404, {})
    assert await ModelGateway().list_models(provider(url="https://x.example", key=None)) == []


def test_error_reason_reads_the_provider_message() -> None:
    error = RuntimeError("Error code: 404 - {...}")
    error.body = {"error": {"message": "The model does not exist."}}  # type: ignore[attr-defined]
    assert ModelGateway._error_reason(error) == "The model does not exist"
    assert ModelGateway._error_reason(RuntimeError("boom")) == "boom"


@pytest.mark.parametrize("kind", ["openai", "anthropic", "google"])
def test_builds_a_client_for_every_kind(kind: str) -> None:
    assert ModelGateway().build(provider(kind), "some-model")._llm_type


AZURE = "https://r.openai.azure.com"


def test_azure_version_picks_the_client() -> None:
    versioned = ModelGateway().build(provider("azure", AZURE, version="2024-10-21"), "my-gpt")
    current = ModelGateway().build(provider("azure", AZURE), "my-gpt")
    assert isinstance(versioned, AzureChatOpenAI) and versioned.openai_api_version == "2024-10-21"
    assert versioned.deployment_name == "my-gpt"
    assert isinstance(current, ChatOpenAI) and current.openai_api_base == f"{AZURE}/openai/v1"


async def test_azure_lists_deployments_and_sends_the_version(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = answer_with(monkeypatch, 200, {"data": [{"id": "my-gpt"}]})
    assert await ModelGateway().list_models(provider("azure", AZURE, version="2024-10-21")) == ["my-gpt"]
    assert [str(r.url) for r in seen] == [
        f"{AZURE}/openai/models?api-version=2024-10-21",
        f"{AZURE}/openai/deployments?api-version=2022-12-01",
    ]
    assert seen[0].headers["api-key"] == "secret"


async def test_unknown_azure_version_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    answer_with(monkeypatch, 404, {})
    with pytest.raises(ModelConnectionError, match="no API version 1999-01-01"):
        await ModelGateway().list_models(provider("azure", AZURE, version="1999-01-01"))
