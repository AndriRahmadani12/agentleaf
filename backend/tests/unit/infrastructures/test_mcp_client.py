from mcp.types import CallToolResult, ImageContent, TextContent

from app.infrastructures.mcp_client import McpClient


def test_text_joins_parts_and_names_other_content() -> None:
    image = ImageContent(type="image", data="aGk=", mime_type="image/png")
    result = CallToolResult(content=[TextContent(type="text", text="hi"), image])
    assert McpClient._text(result) == "hi\n[image content]"


def test_text_marks_tool_errors() -> None:
    result = CallToolResult(content=[TextContent(type="text", text="bad id")], is_error=True)
    assert McpClient._text(result) == "error: bad id"


def test_reason_digs_out_the_cause() -> None:
    nested = ExceptionGroup("outer", [ExceptionGroup("inner", [ConnectionError("refused")])])
    assert McpClient._reason(nested) == "refused"
    assert McpClient._reason(TimeoutError()) == "it took too long to answer"
