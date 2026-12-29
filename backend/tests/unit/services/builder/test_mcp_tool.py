from typing import Any

import pytest

from app.models import McpServer
from app.services.builder import McpTool, ToolRegistry
from tests.conftest import FakeMcpClient


@pytest.fixture
def mcp_tool(mcp_client: FakeMcpClient) -> McpTool:
    schema: dict[str, Any] = {"type": "object", "properties": {"config": {"type": "string"}}}
    definition = {"name": "docs.search", "description": "Search docs", "input_schema": schema}
    server = McpServer(name="docs", url="https://mcp.example/mcp", token="secret", tools=[definition])
    [tool] = McpTool.from_server(server, mcp_client)  # type: ignore[arg-type]
    return tool


async def test_call_uses_the_remote_name_and_every_argument(
    mcp_tool: McpTool, mcp_client: FakeMcpClient
) -> None:
    assert await mcp_tool.ainvoke({"config": "x"}) == "found it"
    assert mcp_client.calls == [("https://mcp.example/mcp", "secret", "docs.search", {"config": "x"})]


async def test_unreachable_server_becomes_an_error_text(mcp_tool: McpTool, mcp_client: FakeMcpClient) -> None:
    mcp_client.down = True
    assert (await mcp_tool.ainvoke({})).startswith("error:")


def test_names_are_safe_for_the_model(mcp_tool: McpTool) -> None:
    assert mcp_tool.name == "docs__docs_search"
    assert len(McpTool.qualified_name("docs", "x" * 100)) == 64


def test_catalog_names_the_server(mcp_tool: McpTool) -> None:
    [info] = ToolRegistry([mcp_tool]).catalog()
    assert (info.name, info.server) == ("docs__docs_search", "docs")
