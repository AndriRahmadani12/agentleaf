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


class DocumentNotFoundError(AppError):
    code = "document_not_found"

    def __init__(self, document_id: UUID) -> None:
        super().__init__(f"No document with ID {document_id}.")
