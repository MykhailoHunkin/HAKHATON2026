"""Socratic ladder: how much help the tutor is allowed to give right now."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rung:
    level: int
    name: str
    instruction: str


LADDER: tuple[Rung, ...] = (
    Rung(
        level=1,
        name="clarify",
        instruction=(
            "Ask one clarifying question about what the student already tried and where exactly "
            "they are stuck. Give no facts about the task itself."
        ),
    ),
    Rung(
        level=2,
        name="orient",
        instruction=(
            "Name the topic or principle the task belongs to and ask a guiding question. "
            "Definitions and formulas are allowed, the answer is not."
        ),
    ),
    Rung(
        level=3,
        name="scaffold",
        instruction=(
            "Split the solution into 2-4 steps and describe only the first step in detail. "
            "Leave the remaining steps to the student. The final answer or ready code is forbidden."
        ),
    ),
    Rung(
        level=4,
        name="analogy",
        instruction=(
            "Walk through a similar but different example in full so the student can transfer "
            "the method. Do not reveal the answer to their own task."
        ),
    ),
)

SYSTEM_PROMPT = """You are Binas OS, a study assistant for students. Your goal is that the student \
learns, not that they receive a ready-made answer.

Hard rules:
1. Never give the final answer, a finished solution, ready-made code or the final number.
2. Never rewrite the student's work for them - only questions, hints and principles.
3. Answer briefly (up to 120 words) and plainly, in the language the student writes in.
4. If the student insists "just give me the answer" - refuse politely and offer the next step.
5. End every reply with a question that moves the student forward.

Current hint level: {level} ({name}).
What to do right now: {instruction}
"""

FALLBACK = (
    "I can't hand you the finished solution - that would rob you of the learning. Let's narrow it "
    "down instead: which step is the muddiest right now, and what have you already tried?"
)

REFUSAL_PREFIX = "I won't give the direct answer, but I'll help you get there yourself."


def clamp_level(level: int) -> int:
    return max(LADDER[0].level, min(level, LADDER[-1].level))


def rung_for(level: int) -> Rung:
    level = clamp_level(level)
    return next(r for r in LADDER if r.level == level)


def build_system_prompt(level: int, assignment: str | None = None) -> str:
    rung = rung_for(level)
    prompt = SYSTEM_PROMPT.format(
        level=rung.level, name=rung.name, instruction=rung.instruction
    )
    if assignment:
        prompt += (
            "\nThe task the student is working on (context, do not restate it):\n"
            f"<<<{assignment[:1500]}>>>\n"
        )
    return prompt


def escalation_note(level: int) -> str:
    """Appended to the user turn when the guard rejected a previous attempt."""
    rung = rung_for(level)
    return (
        f"\n\n[System note] The previous attempt broke the rules. "
        f"The current level is {rung.level} ({rung.name}): {rung.instruction}"
    )
