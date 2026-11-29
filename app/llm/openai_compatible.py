import json

import httpx

from app.llm.base import LLMError, LLMMessage, LLMProvider, LLMResponse

_ERROR_HINTS = {
    401: "The API key was rejected. Check LLM_API_KEY in .env.local.",
    403: (
        "Access denied. Check LLM_API_KEY (an empty key also returns 403), "
        "LLM_MODEL, and the key's permissions for this gateway."
    ),
    404: "Endpoint not found. Check LLM_BASE_URL - it must end with /v1.",
    422: "The gateway rejected the request. Usually a wrong model name in LLM_MODEL.",
    429: "Gateway rate limit hit. Wait a moment and retry.",
}


def _describe(status: int, body: str, model: str) -> str:
    hint = _ERROR_HINTS.get(status, "")
    raw = body.strip()
    if raw.startswith("<"):
        # WAF/CDN pages say nothing useful, but "Cloudflare" tells you who blocked you.
        vendor = "Cloudflare" if "cloudflare" in raw.lower() else "proxy/WAF"
        hint = (
            f"The gateway returned an HTML page instead of JSON - that is a {vendor} block, "
            "not an API refusal. Check the network, VPN and the IP the request comes from."
        )
        raw = f"<html, {len(body)} bytes>"
    if not hint and status >= 500:
        hint = "The gateway broke on its own side. Retry later."
    if status == 404 and model:
        hint = f"{hint} Model {model!r} may also have been not found."
    detail = raw or "<empty response>"
    return f"LLM returned {status} [model={model}]: {detail[:400]}" + (f" - {hint}" if hint else "")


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
            raise LLMError(_describe(response.status_code, response.text, self.model))

        try:
            data = response.json()
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (ValueError, KeyError, IndexError) as exc:
            raise LLMError(f"Unexpected LLM payload: {response.text[:400]}") from exc

        usage = data.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}
        reasoning_tokens = int(details.get("reasoning_tokens") or 0)
        finish_reason = choice.get("finish_reason") or ""
        content = content or ""

        # Reasoning models spend the whole budget thinking and return empty content.
        # Silently accepting that makes every caller fall back with no explanation.
        if not content.strip():
            if reasoning_tokens or finish_reason == "length":
                raise LLMError(
                    f"LLM returned empty content [model={self.model}, "
                    f"finish_reason={finish_reason or '?'}, "
                    f"reasoning_tokens={reasoning_tokens}]. "
                    "The model spent the whole max_tokens budget thinking - raise it "
                    "(LLM_MAX_TOKENS) or pick a model without reasoning."
                )
            raise LLMError(
                f"LLM returned empty content [model={self.model}, "
                f"finish_reason={finish_reason or '?'}]. The gateway answered 200 but without text."
            )

        return LLMResponse(
            content=content,
            model=data.get("model", self.model),
            tokens_in=int(usage.get("prompt_tokens") or 0),
            tokens_out=int(usage.get("completion_tokens") or 0),
            finish_reason=finish_reason,
            reasoning_tokens=reasoning_tokens,
            raw=data,
        )

    def list_models(self) -> list[str]:
        with httpx.Client(timeout=self.timeout, transport=self._transport) as client:
            response = client.get(f"{self.base_url}/models", headers=self._headers())
        if response.status_code >= 400:
            raise LLMError(_describe(response.status_code, response.text, self.model))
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
    """Offline stand-in for the mock provider: a short Socratic nudge, never a solution."""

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
            (m.content for m in reversed(messages) if m.role == "user"), "your question"
        )
        preview = json.dumps(last[:60])
        content = (
            "Let's work through it step by step. "
            f"You wrote: {preview}. "
            "What is the first step you already tried, and what did you get?"
        )
        return LLMResponse(content=content, model="mock", tokens_in=0, tokens_out=0)
