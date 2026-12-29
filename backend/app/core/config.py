from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "deepagents_builder"
    postgres_user: str = "postgres"
    postgres_password: str = ""

    azure_openai_api_key: str = ""
    azure_openai_api_base: str = ""
    azure_openai_api_model: str = "gpt-5-chat"

    cors_origins: list[str] = []
    # any port on this machine, so changing FE_PORT in run.sh or opening 127.0.0.1 keeps working
    cors_origin_regex: str = r"https?://(localhost|127\.0\.0\.1)(:\d+)?"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
