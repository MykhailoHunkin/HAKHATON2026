from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env.local", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "local"
    database_url: str = "sqlite+pysqlite:///./ai_tutor_local.sqlite3"
    auto_create_tables: bool = True
    session_secret: str = "local-development-secret-change-me"
    # Один явный переключатель вместо привязки безопасности к APP_ENV:
    # тесты выключают его через AUTH_ENABLED=false, стенд всегда держит включённым.
    auth_enabled: bool = True
    # Пустое значение = самостоятельная регистрация учителей закрыта.
    teacher_invite_code: str = ""
    # Пароль демо-аккаунтов из scripts/seed.py и tukey_demo; только для локального стенда.
    demo_password: str = "tukey-demo"

    llm_provider: str = "mock"
    llm_base_url: str = "https://api.telit-hackathon2026.com/v1"
    llm_api_key: str = ""
    llm_model: str = "default"
    llm_timeout: float = 60.0
    llm_temperature: float = 0.3
    # Reasoning-модели (deepseek, glm) тратят бюджет на размышление до первого
    # символа ответа, поэтому бюджет надо держать с запасом: при 1200 модель
    # сжигала весь лимит на reasoning и отдавала пустой content. 4000 хватает и
    # на размышление, и на подробный разбор алгоритма.
    llm_max_tokens: int = 4000
    llm_profile_max_tokens: int = 3000

    hint_budget: int = 3
    chat_history_limit: int = 20
    profile_min_messages: int = 6
    guard_threshold: float = 0.5

    pyodide_url: str = ""

    @property
    def llm_is_mock(self) -> bool:
        return self.llm_provider.lower() == "mock"

    @property
    def llm_ready(self) -> bool:
        """True when a real provider has everything it needs to answer."""
        if self.llm_is_mock:
            return False
        return bool(self.llm_api_key.strip())

    @property
    def insecure_session_secret(self) -> bool:
        """True when the default secret is used outside a local stand."""
        return self.session_secret == "local-development-secret-change-me" and self.app_env not in (
            "local",
            "test",
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
