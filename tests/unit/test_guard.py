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


LAB_HINTS = [
    "Which file does the first test import? Start there - a `Context` needs a manager and a "
    "state class, and it must build that state itself.",
    "A state is a small object with `enter`, `exec` and `exit`. What should `exec` return to stop "
    "the loop?",
    "Walk the parents with `type(self).__mro__` and keep the names that end with `Mixin`. Which "
    "parents does `WS2812B` have?",
    "The real DHT11 raises `OSError` if you measure it twice within one second. What could you "
    "store on the device so both methods reuse one reading?",
]

LAB_LEAKS = [
    "Copy this into `hw/base.py`:\n```python\ndef capabilities(self):\n    return []\n```",
    "Just add:\ndef capabilities(self):\n    return ['TemperatureMixin']\n",
    "```python\nsuper().__init__(alias)\n```",
    "Define the class:\n\n    class Button(ButtonMixin, BaseDevice):\n        pass",
    "In `hw/manager.py` write:\n    devices = []\n    def register(self, device):\n        self.devices.append(device)\n",
]


@pytest.mark.parametrize("text", LAB_HINTS)
def test_lab_hints_stay_words_only(text: str) -> None:
    assert not guard.check(text, lab=True).blocked, text


@pytest.mark.parametrize("text", LAB_LEAKS)
def test_lab_mode_bans_all_code(text: str) -> None:
    result = guard.check(text, lab=True)
    assert result.verdict == guard.VERDICT_CODE, text
    assert "lab_code_ban" in result.reasons


def test_lab_mode_is_stricter_than_generic() -> None:
    text = "Then write:\n    self.pins = {'data': pin}\n"
    assert not guard.check(text).blocked
    assert guard.check(text, lab=True).blocked


def test_lab_mode_keeps_the_answer_phrase_rules() -> None:
    assert guard.check("The correct answer is DeviceManager", lab=True).blocked


LAB = "iot-lab-02-thsensor"


def test_lab_ban_is_scoped_to_the_lab() -> None:
    general = "```python\ntotal = 0\nfor value in numbers:\n    total += value\n```"
    assert not guard.check(general, lab=True, task_scoped=True, task_id=LAB).blocked

    lab_code = "```python\nclass Button(ButtonMixin, BaseDevice):\n    pass\n```"
    assert guard.check(lab_code, lab=True, task_scoped=True, task_id=LAB).blocked


def test_lab_ban_catches_the_way_the_lab_is_actually_written() -> None:
    # The lab reference is classes with methods, so a module-level `def` is not the shape
    # a leak takes there.
    text = "In `hw/base.py`:\n\n    def capabilities(self):\n        return ['TemperatureMixin']\n"
    assert guard.check(text, lab=True, task_scoped=True, task_id=LAB).blocked

