"""Curated tutor replies built from course data. Used without a live model and as a safe fallback."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.tutoring.course import MAX_HINTS, Material, Task, materials_for
from app.tutoring.tukey_prompt import asks_for_answer


@dataclass(frozen=True)
class Reply:
    text: str
    attachment: dict | None = None


def attachment_for(action: str, task: Task) -> dict | None:
    if action not in {"diagram", "example"}:
        return None
    lesson = _lesson(task)
    if lesson is None:
        return None
    return {"kind": action, "material_id": lesson.id}


def _lesson(task: Task) -> Material | None:
    lessons = materials_for(task)
    return lessons[0] if lessons else None


def hint_text(task: Task, level: int) -> str:
    if not task.hints:
        return "**Hint:** Which part of the task can you solve first, on its own?"
    level = max(1, min(MAX_HINTS, level, len(task.hints)))
    return f"**Hint {level}/{MAX_HINTS}:** {task.hints[level - 1]}"


def offline_reply(action: str, task: Task, *, hint_level: int, run: dict | None, message: str) -> Reply:
    lesson = _lesson(task)
    attachment = attachment_for(action, task)
    if action == "greet":
        return Reply(
            f"Hi! I'm your AI tutor. I've read the task **{task.title}** and I'm ready to help you "
            "figure it out - step by step, without spoiling the answer.\n\nWhere do you want to start?"
        )
    if action == "hint":
        return Reply(f"{hint_text(task, hint_level)}\n\nWhat would you try first?")
    if action == "simpler":
        if lesson is None:
            return Reply("Let's slow down. Which part feels unclear - the idea, or how to write it in Python?")
        steps = "\n".join(f"{i}. **{s['title']}** - {s['text']}" for i, s in enumerate(lesson.steps, 1))
        return Reply(f"Let's make it simpler. {lesson.intro}\n\n{steps}\n\nWhich of these steps feels unclear?")
    if action == "diagram":
        return Reply(
            "Here is the idea as a picture. Follow the arrows - where in this picture does your code live?",
            attachment,
        )
    if action == "example":
        title = lesson.example["title"] if lesson else "a similar problem"
        return Reply(
            f"Here's a worked example on a **different** problem - **{title}**. "
            "Which line of it matches the step you're stuck on?",
            attachment,
        )
    if action == "check":
        return Reply(_check(run))
    if action == "similar":
        return Reply(
            f"Here's a practice idea on the same concept:\n\n**{task.title} - warm-up**\n"
            "Write a function that does a smaller version of this task, for example with fixed small "
            "numbers. Or press **Create similar task** to get a full practice task with tests."
        )
    if action == "why":
        return Reply(
            "🎉 All tests pass! Before you move on: **why** does your solution work? "
            "What would change if the input were empty?"
        )
    if action == "teach":
        return Reply(
            f"I'm a total beginner 🙋 Can you explain to me what **{task.topic.lower()}** are for, "
            "in your own words? Pretend I've never seen Python."
        )
    return Reply(_message(task, hint_level, run, message))


def _check(run: dict | None) -> str:
    if not run:
        return "Run the tests first (Tests tab or **Check my code**) - then I can tell you exactly what's wrong."
    tests = run.get("tests") or []
    if not run.get("ok", True) and not tests:
        lines = (run.get("error") or "").strip().splitlines()
        detail = lines[-1] if lines else "no details"
        return (
            f"Your code doesn't run yet: **{run.get('error_type') or 'Error'}** - `{detail}`.\n\n"
            "Read the line it points to. What does Python expect there?"
        )
    failed = [t for t in tests if not t.get("passed")]
    if not failed:
        return "🎉 All tests pass! Now a quick question: **why** does your solution work? Explain it in one or two sentences."
    first = failed[0]
    return (
        f"{len(tests) - len(failed)}/{len(tests)} tests pass. The first failing one is "
        f"**{first.get('name')}**: {first.get('error') or 'assertion failed'}.\n\n"
        "Try that call by hand: what value do you expect, and what does your code actually produce?"
    )


def _walkthrough(task: Task, hint_level: int) -> str:
    """Curated teaching reply for "just do it for me" when no model is available.

    Deliberately not a refusal: it walks the algorithm in words and keeps only the code back.
    """
    lesson = _lesson(task)
    if lesson is not None:
        plan = "\n".join(f"{i}. **{s['title']}** - {s['text']}" for i, s in enumerate(lesson.steps, 1))
    else:
        plan = "\n".join(f"- {r}" for r in task.requirements)
    return (
        f"I won't type it for you - typing it is the part that makes it stick. What I will do is walk "
        f"you through the whole thing, step by step.\n\n"
        f"**What this task is really training:** breaking a problem into a plan before writing a line, "
        f"then checking the plan one piece at a time.\n\n"
        f"**The plan, in order:**\n{plan}\n\n"
        f"**Start here:** {hint_text(task, hint_level)}\n\n"
        f"Which of these steps should I unpack further?"
    )


def _message(task: Task, hint_level: int, run: dict | None, message: str) -> str:
    text = (message or "").strip().lower()
    if asks_for_answer(text):
        return _walkthrough(task, hint_level)
    if re.search(r"(don'?t understand|confus|lost|no idea)", text):
        return offline_reply("simpler", task, hint_level=hint_level, run=run, message="").text
    if re.fullmatch(r"(ok|okay|got it|thanks|understood)[.!]*", text):
        return "Great! To be sure - can you explain the main idea back to me in one sentence?"
    if re.search(r"(can'?t anymore|tired|give up)", text):
        return "That's okay - take a short break. When you're back, try just one tiny step: run the tests and read the first failure. Deal?"
    first_hint = task.hints[0] if task.hints else "which part can you solve first?"
    return f"Good question! Think about it this way: {first_hint}\n\nWhat have you tried so far?"
