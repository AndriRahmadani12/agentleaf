from functools import lru_cache

from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from app.core.config import get_settings


@lru_cache
def get_chat_model() -> BaseChatModel:
    # the Azure Foundry /openai/v1 endpoint speaks the plain OpenAI protocol, AzureChatOpenAI 404s on it
    settings = get_settings()
    return ChatOpenAI(
        model=settings.azure_openai_api_model,
        api_key=SecretStr(settings.azure_openai_api_key),
        base_url=settings.azure_openai_api_base,
    )
