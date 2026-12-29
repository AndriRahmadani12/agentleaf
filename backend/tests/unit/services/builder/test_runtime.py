from collections.abc import Iterator
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from pydantic import Field

from app.services.builder import AgentRuntime, ToolRegistry
from app.services.builder.tools import BUILTIN_TOOLS
from tests.conftest import make_spec, models_with


class ScriptedChatModel(GenericFakeChatModel):
    seen_tools: list[list[str]] = Field(default_factory=list)

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedChatModel":
        self.seen_tools.append([getattr(t, "name", None) or t.get("name", "") for t in tools])
        return self


@tool("write_document")
def fake_write_document(title: str, content: str) -> str:
    """Stand in for the real document tool, which needs a database."""
    return "saved"


def script(*messages: AIMessage) -> Iterator[AIMessage]:
    return iter(messages)


def calc_subagent() -> dict[str, Any]:
    return {
        "name": "math",
        "description": "does arithmetic",
        "instructions": "use calculator",
        "tools": ["calculator"],
    }


async def test_stream_maps_a_full_delegation_run(registry: ToolRegistry) -> None:
    llm = ScriptedChatModel(
        messages=script(
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "task", "args": {"subagent_type": "math", "description": "2+3"}, "id": "c1"}
                ],
            ),
            AIMessage(
                content="", tool_calls=[{"name": "calculator", "args": {"expression": "2+3"}, "id": "c2"}]
            ),
            AIMessage(content="5"),
            AIMessage(content="The answer is 5"),
        )
    )
    spec = make_spec(tools=[], subagents=[calc_subagent()], planning=False)
    events = [e async for e in AgentRuntime(models_with(llm), registry).stream(spec, "what is 2+3?")]

    kinds = [(e.type, e.agent or e.subagent, e.tool) for e in events]
    assert kinds == [
        ("delegate", "math", None),
        ("tool_call", "math", "calculator"),
        ("tool_result", "math", "calculator"),
        ("report", "math", None),
        ("answer", None, None),
        ("done", None, None),
    ]
    assert events[2].content == "5"


async def test_stream_reports_model_failure_then_done(registry: ToolRegistry) -> None:
    llm = ScriptedChatModel(messages=script())
    events = [
        e async for e in AgentRuntime(models_with(llm), registry).stream(make_spec(planning=False), "hi")
    ]
    assert [e.type for e in events] == ["error", "done"]


def test_build_adds_planning_tool_only_when_enabled(registry: ToolRegistry) -> None:
    runtime = AgentRuntime(models_with(ScriptedChatModel(messages=script())), registry)
    with_plan = runtime.build(make_spec(planning=True)).get_graph().nodes
    without_plan = runtime.build(make_spec(planning=False)).get_graph().nodes
    assert any("TodoList" in name for name in with_plan)
    assert not any("TodoList" in name for name in without_plan)


def test_main_prompt_names_the_subagent_that_saves_documents() -> None:
    writer = {"name": "writer", "description": "d", "instructions": "i", "tools": ["write_document"]}
    prompt = AgentRuntime._main_prompt(make_spec(subagents=[writer]))
    assert "The writer subagent saves documents" in prompt
    assert "never save it again with write_file" in prompt


def test_main_prompt_when_main_agent_saves_documents() -> None:
    prompt = AgentRuntime._main_prompt(make_spec(tools=["write_document"]))
    assert "You can save documents yourself" in prompt


def test_main_prompt_without_document_writers_only_has_scratch_note() -> None:
    prompt = AgentRuntime._main_prompt(make_spec())
    assert "private scratch space" in prompt and "Documents tab" not in prompt


async def main_agent_tools(spec_tools: list[str], writer_tools: list[str]) -> list[str]:
    registry = ToolRegistry([*BUILTIN_TOOLS, fake_write_document])
    llm = ScriptedChatModel(messages=script(AIMessage(content="ok")))
    writer = {"name": "writer", "description": "d", "instructions": "i", "tools": writer_tools}
    spec = make_spec(tools=spec_tools, subagents=[writer], planning=False)
    [e async for e in AgentRuntime(models_with(llm), registry).stream(spec, "hi")]
    # the scripted main agent answers at once and never delegates, so the last bound tool list is its own
    return llm.seen_tools[-1]


async def test_main_agent_loses_scratch_writes_when_a_subagent_saves_documents() -> None:
    tools = await main_agent_tools([], ["write_document"])
    assert "write_file" not in tools and "edit_file" not in tools
    assert {"read_file", "task"} <= set(tools)


async def test_main_agent_keeps_scratch_writes_otherwise() -> None:
    assert "write_file" in await main_agent_tools([], ["calculator"])
    assert "write_file" in await main_agent_tools(["write_document"], ["write_document"])
