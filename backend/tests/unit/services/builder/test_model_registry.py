import pytest
from langchain_core.language_models import FakeListChatModel

from app.core.exceptions import AgentSpecInvalidError, ModelNotConfiguredError
from app.models import ModelProvider
from app.services.builder import ModelRegistry
from tests.conftest import FakeModelGateway, make_spec


def registry(default: str | None = None, env: FakeListChatModel | None = None) -> ModelRegistry:
    provider = ModelProvider(
        name="router",
        kind="openai",
        base_url="https://r.example",
        api_key="k",
        models=["org/small", "big"],
        default_model=default,
    )
    return ModelRegistry([provider], FakeModelGateway(), env)  # type: ignore[arg-type]


def test_ref_picks_the_provider_and_keeps_slashes_in_the_model() -> None:
    answer = registry().resolve("router/org/small").invoke("hi")
    assert answer.content == "openai https://r.example k org/small"


def test_default_model_wins_over_the_env_model() -> None:
    env = FakeListChatModel(responses=["env"])
    assert registry(env=env).resolve(None) is env
    assert registry(default="big", env=env).resolve(None).invoke("hi").content.endswith("big")


def test_no_model_at_all_is_explained() -> None:
    with pytest.raises(ModelNotConfiguredError, match="Models page"):
        registry().resolve(None)


def test_validate_names_models_that_are_gone() -> None:
    sub = {"name": "a", "description": "d", "instructions": "i", "tools": [], "model": "old/x"}
    with pytest.raises(AgentSpecInvalidError, match="not connected: old/x"):
        registry().validate(make_spec(model="router/big", subagents=[sub]))
