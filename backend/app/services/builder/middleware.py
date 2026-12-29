from collections.abc import Awaitable, Callable, Iterable
from typing import Any

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse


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
