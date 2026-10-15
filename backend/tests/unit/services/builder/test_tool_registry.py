import pytest

from app.core.exceptions import AgentSpecInvalidError
from app.schemas.agent_spec import AgentSpec
from app.services.builder import ToolRegistry
from tests.conftest import make_spec


def test_catalog_lists_builtin_tools(registry: ToolRegistry) -> None:
    names = {t.name for t in registry.catalog()}
    assert {"calculator", "current_time", "fetch_url", "wikipedia_search"} <= names


def test_validate_accepts_known_tools(registry: ToolRegistry, spec: AgentSpec) -> None:
    registry.validate(spec)


def test_validate_names_unknown_tools(registry: ToolRegistry) -> None:
    with pytest.raises(AgentSpecInvalidError, match="Unknown tools: teleport"):
        registry.validate(make_spec(tools=["teleport"]))


def test_drop_unknown_keeps_only_catalog_tools(registry: ToolRegistry) -> None:
    sub = {"name": "a", "description": "d", "instructions": "i", "tools": ["calculator", "nope"]}
    cleaned = registry.drop_unknown(make_spec(tools=["ghost", "current_time"], subagents=[sub]))
    assert cleaned.tools == ["current_time"]
    assert cleaned.subagents[0].tools == ["calculator"]


def test_resolve_returns_tool_objects(registry: ToolRegistry) -> None:
    assert [t.name for t in registry.resolve(["calculator"])] == ["calculator"]
