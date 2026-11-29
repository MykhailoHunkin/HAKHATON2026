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
    assert "Never give the final answer" in prompt
    assert "clarifying question" in prompt.lower()


def test_assignment_is_included() -> None:
    prompt = policy.build_system_prompt(2, assignment="Find the derivative of x^2*ln(x)")
    assert "Find the derivative" in prompt


def test_escalation_changes_instruction() -> None:
    low = policy.build_system_prompt(1)
    high = policy.build_system_prompt(4)
    assert low != high
    assert "similar" in policy.escalation_note(4).lower()
