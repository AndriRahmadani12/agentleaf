import re
from typing import Any

from langchain_core.tools import BaseTool

from app.core.exceptions import McpConnectionError
from app.infrastructures.mcp_client import McpClient
from app.models.mcp_server import McpServer
from app.schemas.mcp_server import McpToolDefinition

NAME_SEPARATOR = "__"
# OpenAI rejects tool names with other characters or beyond this length
UNSAFE_NAME = re.compile(r"[^A-Za-z0-9_-]")
MAX_TOOL_NAME_CHARS = 64


class McpTool(BaseTool):
    """Subclasses BaseTool because StructuredTool swallows arguments called `config`, which MCP tools may use."""

    client: Any
    server_name: str
    url: str
    token: str | None
    remote_name: str

    @classmethod
    def from_server(cls, server: McpServer, client: McpClient) -> list["McpTool"]:
        definitions = [McpToolDefinition.model_validate(tool) for tool in server.tools]
        return [
            cls(
                name=cls.qualified_name(server.name, definition.name),
                description=definition.description or definition.name,
                args_schema=definition.input_schema,
                client=client,
                server_name=server.name,
                url=server.url,
                token=server.token,
                remote_name=definition.name,
            )
            for definition in definitions
        ]

    @staticmethod
    def qualified_name(server: str, tool: str) -> str:
        return UNSAFE_NAME.sub("_", f"{server}{NAME_SEPARATOR}{tool}")[:MAX_TOOL_NAME_CHARS]

    def _run(self, **_: Any) -> str:
        raise NotImplementedError("MCP tools are async only")

    async def _arun(self, **arguments: Any) -> str:
        try:
            return await self.client.call_tool(self.url, self.token, self.remote_name, arguments)
        except McpConnectionError as exc:
            return f"error: {exc.message}"
