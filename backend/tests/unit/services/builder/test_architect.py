from typing import Any

import pytest

from app.core.exceptions import ArchitectError
from app.schemas.agent_spec import AgentSpec
from app.services.builder import AgentArchitect, ToolRegistry
from tests.conftest import make_spec


class StructuredStub:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.messages: list[Any] = []

    def with_structured_output(self, schema: type) -> "StructuredStub":
        return self

    async def ainvoke(self, messages: list[Any]) -> Any:
        self.messages = messages
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


async def test_design_drops_tools_outside_catalog(registry: ToolRegistry) -> None:
    llm = StructuredStub(make_spec(tools=["calculator", "laser"]).model_dump())
    spec = await AgentArchitect(llm, registry).design("build me a math agent")  # type: ignore[arg-type]
    assert spec.tools == ["calculator"]
    assert "wikipedia_search" in llm.messages[0].content


async def test_revise_sends_current_spec_and_request(registry: ToolRegistry, spec: AgentSpec) -> None:
    llm = StructuredStub(spec)
    await AgentArchitect(llm, registry).revise(spec, "add a writer")  # type: ignore[arg-type]
    request = llm.messages[1].content
    assert '"fact-finder"' in request and "add a writer" in request


async def test_model_failure_becomes_architect_error(registry: ToolRegistry) -> None:
    llm = StructuredStub(RuntimeError("rate limited"))
    with pytest.raises(ArchitectError, match="rate limited"):
        await AgentArchitect(llm, registry).design("anything")  # type: ignore[arg-type]
