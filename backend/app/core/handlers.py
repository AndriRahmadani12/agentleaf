from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AgentNotFoundError,
    AgentSpecInvalidError,
    AppError,
    ArchitectError,
    ConversationNotFoundError,
    DocumentNotFoundError,
    McpConnectionError,
    McpServerNameTakenError,
    McpServerNotFoundError,
    ModelConnectionError,
    ModelNotConfiguredError,
    ModelNotFoundError,
    ModelProviderNameTakenError,
    ModelProviderNotFoundError,
)

STATUS_BY_ERROR: dict[type[AppError], int] = {
    AgentNotFoundError: status.HTTP_404_NOT_FOUND,
    ConversationNotFoundError: status.HTTP_404_NOT_FOUND,
    DocumentNotFoundError: status.HTTP_404_NOT_FOUND,
    McpServerNotFoundError: status.HTTP_404_NOT_FOUND,
    McpServerNameTakenError: status.HTTP_409_CONFLICT,
    ModelProviderNotFoundError: status.HTTP_404_NOT_FOUND,
    ModelNotFoundError: status.HTTP_404_NOT_FOUND,
    ModelProviderNameTakenError: status.HTTP_409_CONFLICT,
    ModelNotConfiguredError: status.HTTP_409_CONFLICT,
    AgentSpecInvalidError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    ArchitectError: status.HTTP_502_BAD_GATEWAY,
    McpConnectionError: status.HTTP_502_BAD_GATEWAY,
    ModelConnectionError: status.HTTP_502_BAD_GATEWAY,
}

PYDANTIC_PREFIX = "Value error, "


def error_body(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


async def app_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    code = STATUS_BY_ERROR.get(type(exc), status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=code, content=error_body(exc.code, exc.message))


def field_label(loc: tuple[int | str, ...]) -> str:
    """("body", "spec", "subagents", 1, "name") reads as "subagent 2 name"."""
    parts = [part for part in loc if part not in ("body", "spec")]
    words: list[str] = []
    for previous, part in zip([None, *parts], parts):
        if isinstance(part, int):
            words[-1] = f"{str(previous).removesuffix('s')} {part + 1}"
        else:
            words.append(str(part))
    return " ".join(words)


async def validation_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    messages = []
    for error in exc.errors():
        field = field_label(tuple(error["loc"]))
        text = str(error["msg"]).removeprefix(PYDANTIC_PREFIX)
        messages.append(f"{field}: {text}" if field else text)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=error_body("invalid_request", " ".join(messages)),
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
