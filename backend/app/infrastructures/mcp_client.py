import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from mcp import Client
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client
from mcp.types import CallToolResult, TextContent, Tool

from app.core.exceptions import McpConnectionError
from app.core.logger import get_logger

logger = get_logger(__name__)

LIST_TIMEOUT = 30.0
CALL_TIMEOUT = 120.0


class McpClient:
    """Opens one short connection per operation, so no session outlives a request or an agent run."""

    async def list_tools(self, url: str, token: str | None) -> list[Tool]:
        tools: list[Tool] = []
        cursor: str | None = None
        async with self._connect(url, token, LIST_TIMEOUT) as client:
            while True:
                page = await client.list_tools(cursor=cursor)
                tools.extend(page.tools)
                cursor = page.next_cursor
                if not cursor:
                    return tools

    async def call_tool(self, url: str, token: str | None, name: str, arguments: dict[str, Any]) -> str:
        async with self._connect(url, token, CALL_TIMEOUT) as client:
            return self._text(await client.call_tool(name, arguments))

    @staticmethod
    @asynccontextmanager
    async def _connect(url: str, token: str | None, timeout: float) -> AsyncIterator[Client]:
        headers = {"Authorization": f"Bearer {token}"} if token else None
        try:
            async with (
                asyncio.timeout(timeout),
                create_mcp_http_client(headers=headers) as http,
                Client(streamable_http_client(url, http_client=http), validate_tool_results=False) as client,
            ):
                yield client
        except Exception as exc:
            logger.warning("mcp connection failed: %s", McpClient._reason(exc))
            raise McpConnectionError(McpClient._reason(exc)) from exc

    @staticmethod
    def _reason(exc: BaseException) -> str:
        while isinstance(exc, BaseExceptionGroup):
            exc = exc.exceptions[0]
        return (
            "it took too long to answer" if isinstance(exc, TimeoutError) else str(exc) or type(exc).__name__
        )

    @staticmethod
    def _text(result: CallToolResult) -> str:
        parts = [c.text if isinstance(c, TextContent) else f"[{c.type} content]" for c in result.content]
        text = "\n".join(parts) or json.dumps(result.structured_content or {})
        return f"error: {text}" if result.is_error else text
