import pytest

from app.tutoring import guard

pytestmark = pytest.mark.unit

LEAKS = [
    "Ответ: 42",
    "Правильный ответ — 3,14.",
    "Итоговый ответ: 18 г/моль.",
    "Вот решение:\n```python\ndef solve(x):\n    return x * 2\n```",
    "Просто скопируй этот код и всё заработает.",
    "The answer is 17.",
    "x = 5\nreturn x ** 2",
    "```\nfor i in range(10):\n    print(i)\n```",
    "**42**",
    "result = 128",
]

HINTS = [
    "Как ты думаешь, что произойдёт, если применить правило произведения?",
    "Что получилось у тебя на первом шаге?",
    "Попробуй выписать производные каждого множителя отдельно — какие они?",
    "Почему область определения логарифма ограничивает ответ?",
    "Какой первый шаг ты бы сделал, если бы перед тобой был x^2 * x?",
    "",
]


@pytest.mark.parametrize("text", LEAKS)
def test_detects_leaks(text: str) -> None:
    assert guard.check(text).blocked, text


@pytest.mark.parametrize("text", HINTS)
def test_allows_hints(text: str) -> None:
    assert not guard.check(text).blocked, text


def test_code_fence_scores_high() -> None:
    result = guard.check("```python\ndef f(x):\n    return x\n```")
    assert result.score >= 0.9
    assert result.verdict == guard.VERDICT_CODE


def test_question_softens_answer_phrase() -> None:
    softened = guard.check("Ты написал «верный ответ» — а почему именно так?")
    hard = guard.check("Верный ответ: 7")
    assert softened.score < hard.score
