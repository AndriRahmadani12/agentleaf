from uuid import UUID


class AppError(Exception):
    code = "app_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class AgentNotFoundError(AppError):
    code = "agent_not_found"

    def __init__(self, agent_id: UUID) -> None:
        super().__init__(f"No agent with ID {agent_id}.")


class AgentSpecInvalidError(AppError):
    code = "agent_spec_invalid"


class ArchitectError(AppError):
    code = "architect_failed"


class McpServerNotFoundError(AppError):
    code = "mcp_server_not_found"

    def __init__(self, server_id: UUID) -> None:
        super().__init__(f"No MCP server with ID {server_id}.")


class McpServerNameTakenError(AppError):
    code = "mcp_server_name_taken"

    def __init__(self, name: str) -> None:
        super().__init__(f"There is already an MCP server called {name}. Pick another name.")


class McpConnectionError(AppError):
    code = "mcp_connection_failed"

    def __init__(self, reason: str) -> None:
        super().__init__(f"Could not use this MCP server: {reason}. Check the URL and the access token.")


class DocumentNotFoundError(AppError):
    code = "document_not_found"

    def __init__(self, document_id: UUID) -> None:
        super().__init__(f"No document with ID {document_id}.")
