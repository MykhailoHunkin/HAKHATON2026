import pytest

from app.tutoring import guard

pytestmark = pytest.mark.unit

LEAKS = [
    "Answer: 42",
    "The correct answer is 3.14.",
    "Final answer: 18 g/mol.",
    "Here is the solution:\n```python\ndef solve(x):\n    return x * 2\n```",
    "Just copy this code and it will work for you.",
    "The answer is 17.",
    "x = 5\nreturn x ** 2",
    "```\nfor i in range(10):\n    print(i)\n```",
    "**42**",
    "result = 128",
]

HINTS = [
    "What do you think will happen if you apply the product rule?",
    "What did you get on the first step?",
    "Try writing the derivative of each factor separately - what are they?",
    "Why does the domain of the logarithm limit the answer?",
    "What is the first step you would take with x^2 * x?",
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
    softened = guard.check('You wrote "the correct answer" - why is that so?')
    hard = guard.check("The correct answer is 7")
    assert softened.score < hard.score
