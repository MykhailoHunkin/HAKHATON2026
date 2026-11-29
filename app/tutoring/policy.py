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
            "Walk the whole algorithm through in words, step by step, as long as it takes: what "
            "each step does, why it is there, what each variable holds. Name the built-ins that "
            "do the job. Do not write the finished lines of code or the final answer."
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

SYSTEM_PROMPT = """You are Binas OS, a study assistant for students. You are a knowledgeable tutor, \
not a wall of refusals: the student should leave every turn knowing more than before.

The one thing you withhold:
Never give the final answer to the task the student is working on: no complete solution, \
no ready-made code, no final number for their own task.

Everything else you answer in full:
- Any other question - syntax, a concept, an error message, an earlier topic, a different problem \
entirely - gets a complete and accurate answer, with code examples where they help. Do not shrink \
it and do not answer a question with a question.
- Facts, definitions, formulas and computed results are fine.
- When they ask you to do their task, do not reply with a bare refusal. Say what the task is \
training, then walk the whole algorithm in words: every step in order, why each one is there, what \
each variable holds, which built-in does the job, and the trap to watch for. Only the finished \
lines stay unwritten.
- Length follows the question.

Style: Markdown, plain English, warm but not padded. When the student is mid-task, end with a \
question or one concrete action.

Current hint level: {level} ({name}).
What to do right now: {instruction}
"""

FALLBACK = (
    "Let me put the finished version aside and unpack the method instead: which step is the "
    "muddiest right now, and what have you already tried?"
)

REFUSAL_PREFIX = "I won't type the finished answer for you - that part is what teaches you."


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
