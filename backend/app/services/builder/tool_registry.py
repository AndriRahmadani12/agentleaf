from collections.abc import Iterable

from langchain_core.tools import BaseTool

from app.core.exceptions import AgentSpecInvalidError
from app.schemas.agent_spec import AgentSpec
from app.schemas.run import ToolInfo
from app.services.builder.mcp_tool import McpTool
from app.services.builder.tools import BUILTIN_TOOLS


class ToolRegistry:
    def __init__(self, tools: Iterable[BaseTool] = BUILTIN_TOOLS) -> None:
        self._tools = {t.name: t for t in tools}

    def catalog(self) -> list[ToolInfo]:
        return [
            ToolInfo(
                name=t.name,
                description=t.description,
                server=t.server_name if isinstance(t, McpTool) else None,
            )
            for t in self._tools.values()
        ]

    def resolve(self, names: Iterable[str]) -> list[BaseTool]:
        return [self._tools[name] for name in names]

    def drop_unknown(self, spec: AgentSpec) -> AgentSpec:
        known = self._tools.keys()
        subagents = [
            s.model_copy(update={"tools": [t for t in s.tools if t in known]}) for s in spec.subagents
        ]
        return spec.model_copy(
            update={"tools": [t for t in spec.tools if t in known], "subagents": subagents}
        )

    def validate(self, spec: AgentSpec) -> None:
        unknown = sorted(spec.all_tools() - self._tools.keys())
        if unknown:
            available = ", ".join(sorted(self._tools))
            raise AgentSpecInvalidError(f"Unknown tools: {', '.join(unknown)}. Available tools: {available}.")
