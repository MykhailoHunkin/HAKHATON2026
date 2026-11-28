import os

import pytest

from app.tutoring.course import (
    COURSE,
    LESSONS,
    MAX_HINTS,
    classify_error,
    material_by_id,
    materials_for,
    task_by_id,
)
from app.tutoring.solutions import REFERENCE_SOLUTIONS

pytestmark = pytest.mark.unit


def _run(code: str, tests, tmp_path) -> list[bool]:
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        ns: dict = {"__name__": "__main__"}
        exec(compile(code, "solution.py", "exec"), ns)
        results = []
        for test in tests:
            try:
                exec(compile(test.code, "test.py", "exec"), dict(ns))
                results.append(True)
            except Exception:
                results.append(False)
        return results
    finally:
        os.chdir(cwd)


def test_course_has_eight_ordered_tasks() -> None:
    assert len(COURSE) == 8
    assert [t.step for t in COURSE] == list(range(1, 9))
    assert len({t.id for t in COURSE}) == 8


@pytest.mark.parametrize("task", COURSE, ids=lambda t: t.id)
def test_task_is_complete(task) -> None:
    assert len(task.hints) == MAX_HINTS
    assert task.tests and task.function_names and task.requirements
    assert materials_for(task), f"{task.id} has no lesson"
    for name in task.function_names:
        assert f"def {name}(" in task.starter_code


@pytest.mark.parametrize("task", COURSE, ids=lambda t: t.id)
def test_reference_solution_passes_all_tests(task, tmp_path) -> None:
    assert all(_run(REFERENCE_SOLUTIONS[task.id], task.tests, tmp_path))


@pytest.mark.parametrize("task", COURSE, ids=lambda t: t.id)
def test_starter_code_does_not_pass(task, tmp_path) -> None:
    assert not all(_run(task.starter_code, task.tests, tmp_path))


def test_public_view_never_contains_reference() -> None:
    for task in COURSE:
        public = str(task.public())
        starter = {ln.strip() for ln in task.starter_code.splitlines()}
        body = [ln.strip() for ln in REFERENCE_SOLUTIONS[task.id].splitlines()]
        leaked = [
            ln
            for ln in body
            if len(ln) > 12 and not ln.startswith("def ") and ln not in starter and ln in public
        ]
        assert not leaked, f"{task.id}: {leaked}"


def test_lookups() -> None:
    assert task_by_id("loops").title.startswith("Loops")
    assert task_by_id("nope") is None
    assert material_by_id("dicts").topic == "Data structures"
    assert all(m.diagram_nodes() for m in LESSONS)


@pytest.mark.parametrize(
    ("raw", "kind"),
    [
        ("SyntaxError", "Syntax"),
        ("IndentationError", "Syntax"),
        ("NameError", "Undefined name"),
        ("AssertionError", "Wrong result"),
        ("Timeout", "Infinite loop"),
        ("KeyError", "Out of range"),
        (None, "Other"),
        ("ZeroDivisionError", "ZeroDivisionError"),
    ],
)
def test_classify_error(raw, kind) -> None:
    assert classify_error(raw) == kind
