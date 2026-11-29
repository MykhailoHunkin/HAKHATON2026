import pytest
import respx
from httpx import Response

from app.core.config import Settings
from app.llm.base import LLMError, LLMMessage
from app.llm.openai_compatible import OpenAICompatibleProvider

pytestmark = pytest.mark.unit

BASE = "https://llm.test/v1"


def provider(**kwargs) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(base_url=BASE, api_key="k", model="m", **kwargs)


def make_settings(**overrides) -> Settings:
    base = {
        "app_env": "test",
        "database_url": "sqlite+pysqlite:///:memory:",
        "llm_provider": "openai-compatible",
        "llm_api_key": "secret",
        "llm_model": "m",
    }
    base.update(overrides)
    return Settings(**base)


@respx.mock
def test_forbidden_error_names_the_likely_cause() -> None:
    respx.post(f"{BASE}/chat/completions").mock(return_value=Response(403, text=""))
    with pytest.raises(LLMError) as exc:
        provider().chat([LLMMessage("user", "x")])

    message = str(exc.value)
    assert "403" in message
    assert "model=m" in message
    assert "LLM_API_KEY" in message
    assert "<empty response>" in message


@respx.mock
def test_unauthorized_error_names_the_api_key() -> None:
    respx.post(f"{BASE}/chat/completions").mock(return_value=Response(401, text="nope"))
    with pytest.raises(LLMError, match="LLM_API_KEY"):
        provider().chat([LLMMessage("user", "x")])


@respx.mock
def test_list_models_403_becomes_llm_error() -> None:
    respx.get(f"{BASE}/models").mock(return_value=Response(403, text=""))
    with pytest.raises(LLMError, match="403"):
        provider().list_models()


@respx.mock
def test_profile_request_asks_for_json_format() -> None:
    route = respx.post(f"{BASE}/chat/completions").mock(
        return_value=Response(200, json={"choices": [{"message": {"content": "{}"}}]})
    )
    provider().chat([LLMMessage("user", "x")], response_format="json")
    assert b'"response_format"' in route.calls[0].request.content


@respx.mock
def test_html_error_page_is_summarised_not_dumped() -> None:
    html = "<!DOCTYPE html><html><head><title>Attention Required! | Cloudflare</title></head>"
    respx.post(f"{BASE}/chat/completions").mock(return_value=Response(403, text=html))
    with pytest.raises(LLMError) as exc:
        provider().chat([LLMMessage("user", "x")])

    message = str(exc.value)
    assert "Cloudflare" in message
    assert "<html" in message
    assert "<!DOCTYPE" not in message


def test_llm_ready_requires_key_for_real_provider() -> None:
    assert make_settings().llm_ready is True
    assert make_settings(llm_api_key="").llm_ready is False
    assert make_settings(llm_api_key="   ").llm_ready is False
    assert make_settings(llm_provider="mock").llm_ready is False
