from typing import Any

import pytest

from app.core.exceptions import ArchitectError
from app.schemas.agent_spec import AgentSpec
from app.services.builder import AgentArchitect, ToolRegistry
from tests.conftest import make_spec, models_with


class StructuredStub:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.messages: list[Any] = []

    def with_structured_output(self, schema: type, **_: Any) -> "StructuredStub":
        return self

    async def ainvoke(self, messages: list[Any]) -> Any:
        self.messages = messages
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


async def test_design_drops_tools_outside_catalog(registry: ToolRegistry) -> None:
    llm = StructuredStub(make_spec(tools=["calculator", "laser"]).model_dump())
    spec = await AgentArchitect(models_with(llm), registry).design("build me a math agent")
    assert spec.tools == ["calculator"]
    assert "wikipedia_search" in llm.messages[0].content


async def test_revise_sends_current_spec_and_request(registry: ToolRegistry, spec: AgentSpec) -> None:
    llm = StructuredStub(spec)
    await AgentArchitect(models_with(llm), registry).revise(spec, "add a writer")
    request = llm.messages[1].content
    assert '"fact-finder"' in request and "add a writer" in request


async def test_model_failure_becomes_architect_error(registry: ToolRegistry) -> None:
    llm = StructuredStub(RuntimeError("rate limited"))
    with pytest.raises(ArchitectError, match="rate limited"):
        await AgentArchitect(models_with(llm), registry).design("anything")


async def test_revise_keeps_the_models_the_user_picked(registry: ToolRegistry, spec: AgentSpec) -> None:
    llm = StructuredStub(spec.model_dump())
    picked = spec.model_copy(update={"model": "a/big"})
    picked.subagents[0].model = "a/small"
    revised = await AgentArchitect(models_with(llm), registry).revise(picked, "rename it")
    assert (revised.model, revised.subagents[0].model) == ("a/big", "a/small")
    assert "a/big" not in llm.messages[1].content


def test_models_are_not_in_the_schema_the_architect_fills() -> None:
    schema = AgentSpec.model_json_schema()
    assert "model" not in schema["properties"]
    assert "model" not in schema["$defs"]["SubAgentSpec"]["properties"]
