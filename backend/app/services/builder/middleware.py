from collections.abc import Awaitable, Callable, Iterable
from typing import Any

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse, hook_config
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolCall, ToolMessage

MAX_SAME_CALLS = 3
STOPPED_TOOL_KEY = "stopped_tool"


class HideToolsMiddleware(AgentMiddleware):
    """Keeps tools out of what the model sees. deepagents always installs its file tools, so hiding is the only way to withhold them."""

    def __init__(self, names: Iterable[str]) -> None:
        super().__init__()
        self._names = frozenset(names)

    def _visible(self, request: ModelRequest) -> ModelRequest:
        return request.override(tools=[t for t in request.tools if self._name(t) not in self._names])

    @staticmethod
    def _name(tool: Any) -> str:
        return tool.get("name", "") if isinstance(tool, dict) else getattr(tool, "name", "")

    def wrap_model_call(
        self, request: ModelRequest, handler: Callable[[ModelRequest], ModelResponse]
    ) -> ModelResponse:
        return handler(self._visible(request))

    async def awrap_model_call(
        self, request: ModelRequest, handler: Callable[[ModelRequest], Awaitable[ModelResponse]]
    ) -> ModelResponse:
        return await handler(self._visible(request))


class LoopGuardMiddleware(AgentMiddleware):
    """Ends an agent that keeps calling one of `tools` with the same input. A subagent ends alone and reports why."""

    def __init__(self, tools: Iterable[str]) -> None:
        super().__init__()
        self._tools = frozenset(tools)

    @hook_config(can_jump_to=["end"])
    def after_model(self, state: Any, runtime: Any) -> dict[str, Any] | None:
        turns = self._turns(state["messages"])
        looping = (
            next((call for call in turns[-1].tool_calls if self._loops(call, turns)), None) if turns else None
        )
        if looping is None:
            return None
        reason = f"Stopped before finishing: {looping['name']} kept being called with the same input."
        # providers reject a history with unanswered tool calls
        unanswered = [
            ToolMessage("Not run.", name=call["name"], tool_call_id=call["id"])
            for call in turns[-1].tool_calls
        ]
        stop = AIMessage(reason, response_metadata={STOPPED_TOOL_KEY: looping["name"]})
        return {"jump_to": "end", "messages": [*unanswered, stop]}

    @staticmethod
    def _turns(messages: list[AnyMessage]) -> list[AIMessage]:
        """What the model said since the last question."""
        asked = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
        return [m for m in messages[asked + 1 :] if isinstance(m, AIMessage)]

    def _loops(self, call: ToolCall, turns: list[AIMessage]) -> bool:
        def repeats(turn: AIMessage) -> bool:
            return any((c["name"], c["args"]) == (call["name"], call["args"]) for c in turn.tool_calls)

        return call["name"] in self._tools and sum(map(repeats, turns)) >= MAX_SAME_CALLS
