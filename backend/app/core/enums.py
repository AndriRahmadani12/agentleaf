from enum import StrEnum


class DocumentKind(StrEnum):
    MARKDOWN = "markdown"
    SPREADSHEET = "spreadsheet"


class ProviderKind(StrEnum):
    """The protocol a model provider speaks. Most speak OpenAI's."""

    OPENAI = "openai"
    AZURE = "azure"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
