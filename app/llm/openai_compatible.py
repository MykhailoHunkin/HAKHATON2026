import json

import httpx

from app.llm.base import LLMError, LLMMessage, LLMProvider, LLMResponse


class OpenAICompatibleProvider(LLMProvider):
    """Works with any server exposing POST {base_url}/chat/completions.

    That covers the hackathon gateway, OpenAI, OpenRouter, LM Studio and Ollama.
    """

    name = "openai-compatible"

    def __init__(
        self,
        base_url: str,
        api_key: str = "",
        model: str = "default",
        timeout: float = 60.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def chat(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: str | None = None,
    ) -> LLMResponse:
        payload: dict = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if response_format == "json":
            payload["response_format"] = {"type": "json_object"}

        try:
            with httpx.Client(timeout=self.timeout, transport=self._transport) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
        except httpx.HTTPError as exc:  # network-level failure
            raise LLMError(f"LLM request failed: {exc}") from exc

        if response.status_code >= 400:
            raise LLMError(f"LLM returned {response.status_code}: {response.text[:400]}")

        try:
            data = response.json()
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (ValueError, KeyError, IndexError) as exc:
            raise LLMError(f"Unexpected LLM payload: {response.text[:400]}") from exc

        usage = data.get("usage") or {}
        return LLMResponse(
            content=content or "",
            model=data.get("model", self.model),
            tokens_in=int(usage.get("prompt_tokens") or 0),
            tokens_out=int(usage.get("completion_tokens") or 0),
            raw=data,
        )

    def list_models(self) -> list[str]:
        with httpx.Client(timeout=self.timeout, transport=self._transport) as client:
            response = client.get(f"{self.base_url}/models", headers=self._headers())
        response.raise_for_status()
        data = response.json()
        return [item.get("id", "") for item in data.get("data", [])]


class ScriptedProvider(LLMProvider):
    """Replays queued answers. Used by the mock provider and by tests."""

    name = "scripted"

    def __init__(self, answers: list[str]) -> None:
        self.answers = list(answers)
        self.calls: list[list[LLMMessage]] = []

    def chat(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: str | None = None,
    ) -> LLMResponse:
        self.calls.append(list(messages))
        if not self.answers:
            raise LLMError("ScriptedProvider has no answers left")
        content = self.answers.pop(0)
        return LLMResponse(content=content, model="scripted", tokens_in=0, tokens_out=0)


class EchoTutorProvider(LLMProvider):
    """Offline stand-in: always answers with a Socratic question, never a solution."""

    name = "mock"

    def chat(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: str | None = None,
    ) -> LLMResponse:
        last = next(
            (m.content for m in reversed(messages) if m.role == "user"), "твой вопрос"
        )
        preview = json.dumps(last[:60], ensure_ascii=False)
        content = (
            "Давай разберёмся по шагам. "
            f"Ты написал: {preview}. "
            "Какой первый шаг ты уже попробовал и что получилось?"
        )
        return LLMResponse(content=content, model="mock", tokens_in=0, tokens_out=0)
