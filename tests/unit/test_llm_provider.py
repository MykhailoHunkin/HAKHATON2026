import pytest
import respx
from httpx import Response

from app.llm.base import LLMError, LLMMessage
from app.llm.openai_compatible import OpenAICompatibleProvider

pytestmark = pytest.mark.unit

BASE = "https://llm.test/v1"


def provider(**kwargs) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(base_url=BASE, api_key="k", model="m", **kwargs)


@respx.mock
def test_chat_returns_content_and_usage() -> None:
    route = respx.post(f"{BASE}/chat/completions").mock(
        return_value=Response(
            200,
            json={
                "model": "m-1",
                "choices": [{"message": {"content": "Как ты думаешь?"}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 7},
            },
        )
    )
    result = provider().chat([LLMMessage("user", "привет")])

    assert result.content == "Как ты думаешь?"
    assert result.tokens_in == 11
    assert result.tokens_out == 7
    request = route.calls[0].request
    assert request.headers["Authorization"] == "Bearer k"
    assert b'"model":"m"' in request.content.replace(b", ", b",").replace(b'": "', b'":"')


@respx.mock
def test_http_error_becomes_llm_error() -> None:
    respx.post(f"{BASE}/chat/completions").mock(return_value=Response(500, text="boom"))
    with pytest.raises(LLMError, match="500"):
        provider().chat([LLMMessage("user", "x")])


@respx.mock
def test_malformed_payload_becomes_llm_error() -> None:
    respx.post(f"{BASE}/chat/completions").mock(
        return_value=Response(200, json={"unexpected": True})
    )
    with pytest.raises(LLMError, match="Unexpected"):
        provider().chat([LLMMessage("user", "x")])


@respx.mock
def test_missing_api_key_sends_no_auth_header() -> None:
    route = respx.post(f"{BASE}/chat/completions").mock(
        return_value=Response(200, json={"choices": [{"message": {"content": "ok"}}]})
    )
    OpenAICompatibleProvider(base_url=BASE, api_key="").chat([LLMMessage("user", "x")])
    assert "Authorization" not in route.calls[0].request.headers


@respx.mock
def test_list_models() -> None:
    respx.get(f"{BASE}/models").mock(
        return_value=Response(200, json={"data": [{"id": "model-a"}, {"id": "model-b"}]})
    )
    assert provider().list_models() == ["model-a", "model-b"]


@respx.mock
def test_reasoning_budget_exhaustion_is_reported() -> None:
    """Reasoning models spend the whole budget thinking and return empty content."""
    respx.post(f"{BASE}/chat/completions").mock(
        return_value=Response(
            200,
            json={
                "model": "m",
                "choices": [{"message": {"content": ""}, "finish_reason": "length"}],
                "usage": {
                    "prompt_tokens": 44,
                    "completion_tokens": 900,
                    "completion_tokens_details": {"reasoning_tokens": 900},
                },
            },
        )
    )
    with pytest.raises(LLMError, match="empty content") as exc:
        provider().chat([LLMMessage("user", "x")], max_tokens=900)

    assert "reasoning_tokens=900" in str(exc.value)
    assert "LLM_MAX_TOKENS" in str(exc.value)


@respx.mock
def test_empty_content_without_reasoning_is_reported() -> None:
    respx.post(f"{BASE}/chat/completions").mock(
        return_value=Response(
            200,
            json={
                "model": "m",
                "choices": [{"message": {"content": ""}, "finish_reason": "stop"}],
            },
        )
    )
    with pytest.raises(LLMError, match=r"without text|без текста"):
        provider().chat([LLMMessage("user", "x")])


@respx.mock
def test_reasoning_tokens_are_exposed_on_success() -> None:
    respx.post(f"{BASE}/chat/completions").mock(
        return_value=Response(
            200,
            json={
                "model": "m",
                "choices": [{"message": {"content": "ответ"}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 200,
                    "completion_tokens_details": {"reasoning_tokens": 150},
                },
            },
        )
    )
    result = provider().chat([LLMMessage("user", "x")])

    assert result.reasoning_tokens == 150
    assert result.finish_reason == "stop"
