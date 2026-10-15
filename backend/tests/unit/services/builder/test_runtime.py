from collections.abc import Iterator
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.services.builder import AgentRuntime, ToolRegistry
from tests.conftest import make_spec


class ScriptedChatModel(GenericFakeChatModel):
    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedChatModel":
        return self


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
    events = [e async for e in AgentRuntime(llm, registry).stream(spec, "what is 2+3?")]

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
    events = [e async for e in AgentRuntime(llm, registry).stream(make_spec(planning=False), "hi")]
    assert [e.type for e in events] == ["error", "done"]


def test_build_adds_planning_tool_only_when_enabled(registry: ToolRegistry) -> None:
    runtime = AgentRuntime(ScriptedChatModel(messages=script()), registry)
    with_plan = runtime.build(make_spec(planning=True)).get_graph().nodes
    without_plan = runtime.build(make_spec(planning=False)).get_graph().nodes
    assert any("TodoList" in name for name in with_plan)
    assert not any("TodoList" in name for name in without_plan)
