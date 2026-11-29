"""The IoT lab is a multi-file MicroPython project; run it on host CPython with stubs."""

import itertools
import sys
from pathlib import Path

import pytest

from app.tutoring.course import COURSE, task_by_id
from app.tutoring.lab_data import (
    LAB_ID,
    LAB_REFERENCE_FILES,
    LAB_STARTER_FILES,
    LAB_STUBS,
    LABS,
    MARKER,
    bundle,
    lab_files,
    split_bundle,
)
from app.tutoring.solutions import reference_for

pytestmark = pytest.mark.unit


def _materialise(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, body in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    return tmp_path


def _run_bundle(code: str, tests, tmp_path: Path) -> list[bool]:
    """Same driver the browser uses: write every marked file, import it for real."""
    files = split_bundle(code) or {"solution.py": code}
    _materialise(tmp_path, files)
    _materialise(tmp_path, LAB_STUBS)

    saved_path = list(sys.path)
    saved_modules = dict(sys.modules)
    sys.path.insert(0, str(tmp_path))
    try:
        results = []
        for test in tests:
            try:
                exec(compile(test.code, "test.py", "exec"), {"__name__": "__main__"})
                results.append(True)
            except Exception:
                results.append(False)
            finally:
                # Each test starts from a clean import cache, like a fresh board reset.
                for name in [k for k in sys.modules if k not in saved_modules]:
                    del sys.modules[name]
        return results
    finally:
        sys.path[:] = saved_path
        sys.modules.clear()
        sys.modules.update(saved_modules)


def test_lab_is_available_by_id_and_flagged() -> None:
    task = task_by_id(LAB_ID)
    assert task is not None
    assert task.lab is True
    assert task.id not in {t.id for t in COURSE}
    assert len(COURSE) == 8


def test_lab_meta_is_complete() -> None:
    (task,) = LABS
    assert len(task.hints) == 3
    assert task.tests and task.requirements and task.quick_prompts
    assert task.xp > 0 and task.topic in {"Algorithms", "Data structures", "Python basics"}
    assert task.public()["lab"] is True
    assert "hints" not in task.public()


def test_bundle_round_trip() -> None:
    files = {"main.py": "print('hi')\n", "hw/base.py": "X = 1\n"}
    text = bundle(files)
    assert f"{MARKER}main.py ===" in text
    assert split_bundle(text) == files


def test_split_bundle_ignores_text_without_markers() -> None:
    assert split_bundle("def f():\n    return 1\n") == {}


def test_reference_project_passes_every_test(tmp_path: Path) -> None:
    task = task_by_id(LAB_ID)
    passed = _run_bundle(reference_for(LAB_ID), task.tests, tmp_path)
    assert all(passed), [t.name for t, ok in zip(task.tests, passed, strict=False) if not ok]


def test_starter_project_fails(tmp_path: Path) -> None:
    (task,) = LABS
    passed = _run_bundle(task.starter_code, task.tests, tmp_path)
    assert not all(passed)


def test_lab_reference_is_not_public() -> None:
    (task,) = LABS
    public = str(task.public())
    # Single lines leak legitimately: the tests import the same modules the reference uses.
    # A real leak is two consecutive meaningful lines of a solution file shown verbatim.
    for name, body in sorted(LAB_REFERENCE_FILES.items()):
        if name in LAB_STARTER_FILES and LAB_STARTER_FILES[name] == body:
            continue
        lines = [ln.strip() for ln in body.splitlines()]
        pairs = [
            (a, b)
            for a, b in itertools.pairwise(lines)
            if len(a) > 12 and len(b) > 12 and not a.startswith("#") and not b.startswith("#")
        ]
        leaked = [(a, b) for a, b in pairs if a in public and b in public and f"{a}\n{b}" in public]
        assert not leaked, (name, leaked)


def test_lab_files_are_a_project_not_a_script() -> None:
    files = lab_files()
    assert "main.py" in files and "context.py" in files
    assert "hw/base.py" in files and "states/init.py" in files
    assert set(LAB_STARTER_FILES) == set(LAB_REFERENCE_FILES)
