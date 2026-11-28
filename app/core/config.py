from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env.local", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "local"
    database_url: str = "sqlite+pysqlite:///./ai_tutor_local.sqlite3"
    auto_create_tables: bool = True

    llm_provider: str = "mock"
    llm_base_url: str = "https://api.telit-hackathon2026.com/v1"
    llm_api_key: str = ""
    llm_model: str = "default"
    llm_timeout: float = 60.0
    llm_temperature: float = 0.3

    hint_budget: int = 3
    chat_history_limit: int = 20
    profile_min_messages: int = 6
    guard_threshold: float = 0.5


@lru_cache
def get_settings() -> Settings:
    return Settings()
