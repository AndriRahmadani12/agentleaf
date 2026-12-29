from typing import Any

import httpx
import pytest

from app.core.exceptions import ModelConnectionError
from app.infrastructures import llm
from app.infrastructures.llm import ModelGateway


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
    assert await ModelGateway().list_models(kind, None, "secret") == ["a", "b"]
    assert "secret" in seen[0].headers[header] and "secret" not in str(seen[0].url)


@pytest.mark.parametrize(
    ("status", "payload"), [(401, {}), (400, {"error": {"message": "API key not valid."}})]
)
async def test_refused_key_is_explained(monkeypatch: pytest.MonkeyPatch, status: int, payload: Any) -> None:
    answer_with(monkeypatch, status, payload)
    with pytest.raises(ModelConnectionError, match="refused the API key"):
        await ModelGateway().list_models("openai", None, "bad")


async def test_provider_without_a_listing_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    answer_with(monkeypatch, 404, {})
    assert await ModelGateway().list_models("openai", "https://x.example", None) == []


def test_error_reason_reads_the_provider_message() -> None:
    error = RuntimeError("Error code: 404 - {...}")
    error.body = {"error": {"message": "The model does not exist."}}  # type: ignore[attr-defined]
    assert ModelGateway._error_reason(error) == "The model does not exist"
    assert ModelGateway._error_reason(RuntimeError("boom")) == "boom"


@pytest.mark.parametrize("kind", ["openai", "anthropic", "google"])
def test_builds_a_client_for_every_kind(kind: str) -> None:
    assert ModelGateway().build(kind, None, "key", "some-model")._llm_type
