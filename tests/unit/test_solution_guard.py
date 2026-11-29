import pytest

from app.tutoring import guard
from app.tutoring.course import COURSE, task_by_id
from app.tutoring.solution_guard import (
    REASON_DEFINES,
    REASON_INLINE,
    REASON_MATCHES,
    check_solution_leak,
    strip_code,
)
from app.tutoring.solutions import REFERENCE_SOLUTIONS

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("task", COURSE, ids=lambda t: t.id)
def test_reference_solution_in_a_block_is_blocked(task) -> None:
    reply = f"Here you go:\n\n```python\n{REFERENCE_SOLUTIONS[task.id]}```\n"
    verdict = check_solution_leak(reply, task)
    assert verdict.blocked
    assert verdict.reason in {REASON_DEFINES, REASON_MATCHES}


@pytest.mark.parametrize("task", COURSE, ids=lambda t: t.id)
def test_curated_hints_are_not_leaks(task) -> None:
    for hint in task.hints:
        assert not check_solution_leak(f"**Hint:** {hint} What do you think?", task).blocked


def test_body_without_def_is_blocked() -> None:
    task = task_by_id("loops")
    reply = "Try this:\n```python\ntotal = 0\nfor i in range(1, n + 1):\n    total += i\n```"
    assert check_solution_leak(reply, task).reason == REASON_MATCHES


def test_inline_solution_lines_are_blocked() -> None:
    task = task_by_id("dictionaries")
    reply = (
        "Loop with `for word in text.lower().split():` and inside write "
        "`counts[word] = counts.get(word, 0) + 1`. Easy!"
    )
    assert check_solution_leak(reply, task).reason == REASON_INLINE


def test_augmented_assignment_spelling_is_normalised() -> None:
    task = task_by_id("loops")
    reply = "Use `for i in range(1, n + 1):` then `total = total + i`."
    assert check_solution_leak(reply, task).blocked


def test_generic_example_on_other_problem_passes() -> None:
    task = task_by_id("loops")
    reply = "A loop over letters:\n```python\nfor ch in 'abc':\n    print(ch)\n```\nWhat changes for numbers?"
    assert not check_solution_leak(reply, task).blocked


def test_lines_the_student_already_wrote_do_not_count() -> None:
    task = task_by_id("loops")
    student = "def sum_to(n):\n    total = 0\n    for i in range(1, n + 1):\n        total += i\n    return total\n"
    reply = "Look at this line of yours:\n```python\nfor i in range(1, n + 1):\n```\nWhat does it visit?"
    assert not check_solution_leak(reply, task, student).blocked


def test_defining_the_task_function_is_blocked_even_for_generated_tasks() -> None:
    task = task_by_id("search")
    reply = "```python\ndef is_sorted(items):\n    return items == sorted(items)\n    # done\nprint(is_sorted([1]))\n```"
    assert check_solution_leak(reply, task).reason == REASON_DEFINES


def test_plain_text_is_ok_and_strip_code() -> None:
    task = task_by_id("lists")
    assert not check_solution_leak("What does % 2 tell you about a number?", task).blocked
    assert strip_code("Text\n```python\nx = 1\ny = 2\n```\nMore") == "Text\n\nMore"


@pytest.mark.parametrize("task", COURSE, ids=lambda t: t.id)
def test_generic_guard_also_blocks_reference_solution(task) -> None:
    reply = f"```python\n{REFERENCE_SOLUTIONS[task.id]}```"
    assert guard.check(reply).blocked


def test_a_method_body_of_the_lab_reference_is_recognised() -> None:
    # The lab reference is classes with methods, so its bodies only exist if the splitter
    # also stops at an indented `def`.
    task = task_by_id("iot-lab-02-thsensor")
    reply = (
        "Your `run` should be:\n```python\n"
        "while self.state is not None:\n"
        "    self.state.enter()\n"
        "    next_state = self.state.exec()\n"
        "    self.state.exit()\n"
        "    self.state = next_state\n```"
    )
    assert check_solution_leak(reply, task).reason == REASON_MATCHES
