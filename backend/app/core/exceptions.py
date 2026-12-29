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


class ModelProviderNotFoundError(AppError):
    code = "model_provider_not_found"

    def __init__(self, provider_id: UUID) -> None:
        super().__init__(f"No model provider with ID {provider_id}.")


class ModelProviderNameTakenError(AppError):
    code = "model_provider_name_taken"

    def __init__(self, name: str) -> None:
        super().__init__(f"There is already a provider called {name}. Pick another name.")


class ModelNotFoundError(AppError):
    code = "model_not_found"

    def __init__(self, ref: str) -> None:
        super().__init__(f"{ref} is not connected. Add it on the Models page first.")


class ModelConnectionError(AppError):
    code = "model_connection_failed"

    def __init__(self, reason: str) -> None:
        super().__init__(f"This did not work: {reason}.")


class ModelNotConfiguredError(AppError):
    code = "model_not_configured"

    def __init__(self) -> None:
        super().__init__(
            "There is no model to work with yet. Connect one on the Models page and make it the default."
        )


class ConversationNotFoundError(AppError):
    code = "conversation_not_found"

    def __init__(self, conversation_id: UUID) -> None:
        super().__init__(f"No conversation with ID {conversation_id}.")


class DocumentNotFoundError(AppError):
    code = "document_not_found"

    def __init__(self, document_id: UUID) -> None:
        super().__init__(f"No document with ID {document_id}.")
