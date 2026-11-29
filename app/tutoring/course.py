"""Typed access to the Binas OS course: tasks, lessons, mistake types, achievements."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.tutoring.course_data import MATERIALS, TASKS

TOPICS: tuple[str, ...] = ("Loops", "Functions", "Data structures", "Algorithms", "Basics", "Files")
MAX_HINTS = 3
HINT_PENALTY = 0.15


@dataclass(frozen=True)
class TestCase:
    name: str
    code: str


@dataclass(frozen=True)
class Task:
    id: str
    step: int
    title: str
    summary: str
    topic: str
    difficulty: str
    xp: int
    goal: str
    description: list[str]
    requirements: list[str]
    examples: list[dict]
    starter_code: str
    function_names: list[str]
    tests: list[TestCase]
    hints: list[str]
    quick_prompts: list[str]
    material_ids: list[str]
    generated: bool = False
    lab: bool = False

    @property
    def is_lab(self) -> bool:
        return self.lab

    def public(self) -> dict:
        return {
            "id": self.id,
            "step": self.step,
            "title": self.title,
            "summary": self.summary,
            "topic": self.topic,
            "difficulty": self.difficulty,
            "xp": self.xp,
            "goal": self.goal,
            "requirements": list(self.requirements),
            "examples": list(self.examples),
            "starter_code": self.starter_code,
            "function_names": list(self.function_names),
            "tests": [{"name": t.name, "code": t.code} for t in self.tests],
            "generated": self.generated,
            "lab": self.lab,
        }


@dataclass(frozen=True)
class Material:
    id: str
    title: str
    topic: str
    minutes: int
    intro: str
    steps: list[dict]
    diagram: str
    example: dict
    mistakes: list[str]
    docs: list[dict] = field(default_factory=list)

    def diagram_nodes(self) -> list[str]:
        return diagram_labels(self.diagram)


_NODE_LABEL = re.compile(r"\b\w+\s*[\[({]+\"([^\"]+)\"")


def diagram_labels(source: str) -> list[str]:
    labels: list[str] = []
    for match in _NODE_LABEL.finditer(source):
        label = match.group(1).strip()
        if label and label not in labels:
            labels.append(label)
    return labels


def task_from_dict(raw: dict, generated: bool = False) -> Task:
    return Task(
        id=str(raw["id"]),
        step=int(raw.get("step", 0)),
        title=str(raw["title"]),
        summary=str(raw.get("summary", "")),
        topic=str(raw.get("topic", "Basics")),
        difficulty=str(raw.get("difficulty", "Easy")),
        xp=int(raw.get("xp", 50)),
        goal=str(raw.get("goal", "")),
        description=[str(x) for x in raw.get("description", [])],
        requirements=[str(x) for x in raw.get("requirements", [])],
        examples=[dict(x) for x in raw.get("examples", [])],
        starter_code=str(raw.get("starter_code", "")),
        function_names=[str(x) for x in raw.get("function_names", [])],
        tests=[TestCase(str(t["name"]), str(t["code"])) for t in raw.get("tests", [])],
        hints=[str(x) for x in raw.get("hints", [])],
        quick_prompts=[str(x) for x in raw.get("quick_prompts", [])],
        material_ids=[str(x) for x in raw.get("material_ids", [])],
        generated=generated or bool(raw.get("generated", False)),
        lab=bool(raw.get("lab", False)),
    )


COURSE: tuple[Task, ...] = tuple(task_from_dict(t) for t in TASKS)
LESSONS: tuple[Material, ...] = tuple(Material(**m) for m in MATERIALS)

_TASKS = {t.id: t for t in COURSE}
_LESSONS = {m.id: m for m in LESSONS}


def task_by_id(task_id: str) -> Task | None:
    task = _TASKS.get(task_id)
    if task is not None:
        return task
    # Lazy: `lab_data` imports this module for its dataclasses.
    from app.tutoring.lab_data import lab_task_by_id

    return lab_task_by_id(task_id)


def labs() -> tuple[Task, ...]:
    """Lab tasks live in `lab_data` to keep `COURSE` (and its progress maths) untouched."""
    from app.tutoring.lab_data import LABS

    return LABS


def all_tasks() -> tuple[Task, ...]:
    return (*COURSE, *labs())


def material_by_id(material_id: str) -> Material | None:
    return _LESSONS.get(material_id)


def materials_for(task: Task) -> list[Material]:
    return [m for m in (material_by_id(i) for i in task.material_ids) if m]


def classify_error(error_type: str | None) -> str:
    mapping = {
        "SyntaxError": "Syntax",
        "IndentationError": "Syntax",
        "TabError": "Syntax",
        "NameError": "Undefined name",
        "TypeError": "Wrong type",
        "AssertionError": "Wrong result",
        "Timeout": "Infinite loop",
        "IndexError": "Out of range",
        "KeyError": "Out of range",
    }
    if not error_type:
        return "Other"
    return mapping.get(error_type, error_type)


@dataclass(frozen=True)
class Achievement:
    id: str
    icon: str
    title: str
    description: str


ACHIEVEMENTS: tuple[Achievement, ...] = (
    Achievement("first-code", "</>", "First code", "Run your code for the first time"),
    Achievement("first-task", "🎯", "First task", "Complete your first task"),
    Achievement("five-tasks", "🏅", "5 tasks", "Complete five tasks"),
    Achievement("streak-3", "🔥", "3-day streak", "Learn three days in a row"),
    Achievement("streak-7", "🌋", "7-day streak", "Learn seven days in a row"),
    Achievement("fast", "⚡", "Fast solver", "Complete a task in under 5 minutes"),
    Achievement("no-hints", "🧠", "On my own", "Complete a task without hints"),
    Achievement("never-give-up", "💪", "Never gave up", "Finish a task after using all 3 hints"),
    Achievement("debugger", "🐞", "Debugger", "Fix a task after 3 failed runs"),
    Achievement("explainer", "💬", "Explainer", "Explain why your solution works"),
    Achievement("loop-master", "🔁", "Loop master", "Complete both loop tasks"),
    Achievement("practice", "✨", "Self-starter", "Create your own practice task"),
)
