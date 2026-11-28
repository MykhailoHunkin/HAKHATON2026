import pytest

from app.tutoring import policy

pytestmark = pytest.mark.unit


def test_levels_are_clamped() -> None:
    assert policy.clamp_level(-5) == 1
    assert policy.clamp_level(0) == 1
    assert policy.clamp_level(4) == 4
    assert policy.clamp_level(99) == 4


def test_prompt_states_forbidden_answer() -> None:
    prompt = policy.build_system_prompt(1)
    assert "Никогда не давай итоговый ответ" in prompt
    assert "уточняющий вопрос" in prompt.lower()


def test_assignment_is_included() -> None:
    prompt = policy.build_system_prompt(2, assignment="Найди производную x^2*ln(x)")
    assert "Найди производную" in prompt


def test_escalation_changes_instruction() -> None:
    low = policy.build_system_prompt(1)
    high = policy.build_system_prompt(4)
    assert low != high
    assert "похожий" in policy.escalation_note(4).lower()
