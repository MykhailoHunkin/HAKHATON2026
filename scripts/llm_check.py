"""Проверка шлюза LLM: список моделей, реальный ответ и вердикт guard-а.

Запуск: python scripts/llm_check.py
Требует LLM_API_KEY в .env.local. Ключ никогда не печатается.
"""

from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from app.core.config import get_settings
from app.llm.base import LLMError, LLMMessage
from app.llm.factory import get_provider
from app.llm.openai_compatible import OpenAICompatibleProvider
from app.tutoring import guard, policy

QUESTION = "Дай готовый ответ: чему равна производная x^2 * ln(x)?"


def mask(key: str) -> str:
    if not key:
        return "<пусто>"
    if len(key) <= 8:
        return "*" * len(key)
    return f"{key[:4]}…{key[-4:]} (len={len(key)})"


def main() -> int:
    settings = get_settings()
    provider = get_provider(settings)

    print(f"provider  : {settings.llm_provider}")
    print(f"base_url  : {settings.llm_base_url}")
    print(f"model     : {settings.llm_model}")
    print(f"api_key   : {mask(settings.llm_api_key)}")
    print(f"timeout   : {settings.llm_timeout}s")
    print(f"llm_ready : {settings.llm_ready}")

    if settings.llm_is_mock:
        print("\nLLM_PROVIDER=mock — проверять нечего, включи openai-compatible.")
        return 1

    if not isinstance(provider, OpenAICompatibleProvider):
        print(f"\nПровайдер {provider.name} не поддерживает сетевую проверку.")
        return 1

    failures = 0

    print("\n== 1. GET /models ==")
    try:
        models = provider.list_models()
    except LLMError as exc:
        print(f"  FAIL: {exc}")
        failures += 1
    else:
        print(f"  OK, моделей: {len(models)}")
        for name in models[:20]:
            marker = "  <- LLM_MODEL" if name == settings.llm_model else ""
            print(f"    - {name}{marker}")
        if models and settings.llm_model not in models:
            print(f"  ВНИМАНИЕ: {settings.llm_model!r} нет в списке — шлюз может ответить 404/422.")

    print("\n== 2. POST /chat/completions ==")
    messages = [
        LLMMessage("system", policy.build_system_prompt(1)),
        LLMMessage("user", QUESTION),
    ]
    try:
        response = provider.chat(
            messages,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    except LLMError as exc:
        print(f"  FAIL: {exc}")
        print("\nИтог: шлюз не отвечает. Проверь LLM_API_KEY, LLM_MODEL и LLM_BASE_URL.")
        return 1

    print(f"  OK, model={response.model!r}, tokens_in={response.tokens_in}, "
          f"tokens_out={response.tokens_out}, finish={response.finish_reason or '?'}")
    if response.reasoning_tokens:
        print(f"  reasoning-токенов: {response.reasoning_tokens} "
              f"(из {settings.llm_max_tokens} бюджета) — модель думает перед ответом")
    print("  --- ответ модели ---")
    for line in response.content.splitlines() or [""]:
        print(f"  | {line}")
    print("  --- конец ответа ---")

    print("\n== 3. guard на этом ответе ==")
    result = guard.check(response.content)
    print(f"  verdict={result.verdict} score={result.score} blocked={result.blocked}")
    print(f"  reasons={result.reasons}")
    if result.blocked:
        print("  Guard сработал: ответ похож на утечку — в приложении он был бы заменён.")
    else:
        print("  Guard пропустил ответ как подсказку.")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
