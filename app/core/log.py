"""Logging setup and startup diagnostics for the LLM configuration."""

import logging

from app.core.config import Settings

LOGGER_NAME = "ai_tutor"


def configure_logging(settings: Settings) -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
        )
        logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if settings.app_env == "local" else logging.INFO)
    return logger


def get_logger(suffix: str = "") -> logging.Logger:
    return logging.getLogger(f"{LOGGER_NAME}.{suffix}" if suffix else LOGGER_NAME)


def warn_if_llm_misconfigured(settings: Settings) -> list[str]:
    """Loudly explain why the tutor would answer with a refusal instead of a model answer."""
    logger = get_logger("startup")
    problems: list[str] = []

    if settings.llm_is_mock:
        logger.info("LLM_PROVIDER=mock — офлайн-заглушка, сеть не используется.")
        return problems

    if not settings.llm_api_key.strip():
        problems.append(
            "LLM_API_KEY пуст, но LLM_PROVIDER="
            f"{settings.llm_provider}. Каждый ответ ассистента будет вежливым отказом "
            "(в журнале сообщения появится llm_error). Впиши ключ в .env.local."
        )
    if not settings.llm_base_url.strip().startswith("http"):
        problems.append(
            f"LLM_BASE_URL={settings.llm_base_url!r} не похож на URL — ожидается http(s)://…/v1"
        )
    if not settings.llm_model.strip():
        problems.append("LLM_MODEL пуст — шлюз не поймёт, какую модель вызывать.")

    for problem in problems:
        logger.warning(problem)
    return problems
