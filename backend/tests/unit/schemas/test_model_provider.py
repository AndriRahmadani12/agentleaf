import pytest
from pydantic import ValidationError

from app.schemas.model_provider import ModelProviderCreate

HOST = "https://r.openai.azure.com"


@pytest.mark.parametrize(
    ("url", "version", "expected"),
    [
        (HOST, None, (f"{HOST}/", None)),
        (f"{HOST}/openai/v1", " ", (f"{HOST}/", None)),
        (
            f"{HOST}/openai/deployments/gpt/chat/completions?api-version=2024-10-21",
            None,
            (f"{HOST}/", "2024-10-21"),
        ),
        (f"{HOST}/openai/deployments/gpt?api-version=2024-10-21", "2025-01-01", (f"{HOST}/", "2025-01-01")),
        ("https://gateway.example/llm/openai", "2024-10-21", ("https://gateway.example/llm", "2024-10-21")),
    ],
)
def test_azure_url_is_reduced_to_the_endpoint(
    url: str, version: str | None, expected: tuple[str, str | None]
) -> None:
    created = ModelProviderCreate.model_validate(
        {"name": "a", "kind": "azure", "base_url": url, "api_version": version}
    )
    assert (str(created.base_url), created.api_version) == expected


def test_azure_needs_a_url() -> None:
    with pytest.raises(ValidationError, match="URL of your resource"):
        ModelProviderCreate.model_validate({"name": "a", "kind": "azure"})
