from app.core.config import Settings, get_settings
from app.llm.base import LLMError, LLMMessage, LLMProvider, LLMResponse
from app.llm.openai_compatible import (
    EchoTutorProvider,
    OpenAICompatibleProvider,
    ScriptedProvider,
)

__all__ = [
    "EchoTutorProvider",
    "LLMError",
    "LLMMessage",
    "LLMProvider",
    "LLMResponse",
    "OpenAICompatibleProvider",
    "ScriptedProvider",
    "get_provider",
]


def get_provider(settings: Settings | None = None) -> LLMProvider:
    settings = settings or get_settings()
    kind = settings.llm_provider.lower()
    if kind == "mock":
        return EchoTutorProvider()
    if kind == "openai-compatible":
        return OpenAICompatibleProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout,
        )
    raise LLMError(f"Unknown LLM_PROVIDER={settings.llm_provider!r}")
