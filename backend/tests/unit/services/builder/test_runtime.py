from collections.abc import Iterator
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool
from pydantic import Field

from app.schemas.run import RunEvent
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


def calls(*expressions: str) -> list[AIMessage]:
    return [
        AIMessage("", tool_calls=[{"name": "calculator", "args": {"expression": e}, "id": f"{e}-{i}"}])
        for i, e in enumerate(expressions)
    ]


def delegate(subagent: str) -> AIMessage:
    args = {"subagent_type": subagent, "description": "2+3"}
    return AIMessage("", tool_calls=[{"name": "task", "args": args, "id": "c1"}])


async def run(registry: ToolRegistry, *messages: AIMessage, **spec: Any) -> list[RunEvent]:
    runtime = AgentRuntime(models_with(ScriptedChatModel(messages=script(*messages))), registry)
    made = make_spec(**({"tools": ["calculator"], "subagents": [], "planning": False} | spec))
    return [e async for e in runtime.stream(made, "hi")]


@pytest.mark.parametrize("subagent", ["math", "general-purpose"])
async def test_a_looping_subagent_is_stopped_and_the_run_goes_on(
    registry: ToolRegistry, subagent: str
) -> None:
    script = [delegate(subagent), *calls("1", "1", "1"), AIMessage("moving on")]
    events = await run(registry, *script, subagents=[calc_subagent()])
    [stopped] = [e for e in events if e.type == "stopped"]
    assert (stopped.agent, stopped.tool) == (subagent, "calculator")
    assert [e.content for e in events if e.type == "tool_result"] == ["1", "1", "Not run."]
    assert [e.type for e in events[-3:]] == ["report", "answer", "done"]
    assert events[-3].content == stopped.content


async def test_a_looping_main_agent_ends_the_run(registry: ToolRegistry) -> None:
    events = await run(registry, *calls("1", "2", "1", "2", "1"), AIMessage("never said"))
    assert [e.type for e in events[-2:]] == ["stopped", "done"]


async def test_different_inputs_are_not_a_loop(registry: ToolRegistry) -> None:
    events = await run(registry, *calls("1", "2", "3", "1"), AIMessage("fine"))
    assert "stopped" not in {e.type for e in events}


async def test_a_new_question_starts_the_count_again(registry: ToolRegistry) -> None:
    messages = script(*calls("1", "1"), AIMessage("one"), *calls("1", "1"), AIMessage("two"))
    runtime = AgentRuntime(models_with(ScriptedChatModel(messages=messages)), registry)
    spec = make_spec(tools=["calculator"], subagents=[], planning=False)
    for answer in ("one", "two"):
        events = [e async for e in runtime.stream(spec, "hi", thread_id="same")]
        assert [e.content for e in events if e.type == "answer"] == [answer]


async def test_history_fills_in_only_for_a_forgotten_thread(registry: ToolRegistry) -> None:
    llm = ScriptedChatModel(messages=script(AIMessage("one"), AIMessage("two")))
    runtime = AgentRuntime(models_with(llm), registry)
    spec = make_spec(subagents=[], planning=False)
    history = [HumanMessage("old question"), AIMessage("old answer")]
    for _ in range(2):
        [e async for e in runtime.stream(spec, "hi", thread_id="t", history=history)]
    state = await runtime.build(spec).aget_state({"configurable": {"thread_id": "t"}})
    assert [m.text for m in state.values["messages"]] == [
        "old question",
        "old answer",
        "hi",
        "one",
        "hi",
        "two",
    ]
