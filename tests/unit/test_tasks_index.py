import os
import subprocess

import pytest

from scripts.ci import tasks_index

pytestmark = pytest.mark.unit

TASK_FILE = "docs/tasks/T-0001-demo.md"
FRONT = """---
id: T-0001
title: Demo
status: {status}
branch: task/T-0001-demo
owner: tester
created: 2026-11-28
updated: 2026-11-28
stage_sha:
pr:
---

## Журнал итераций

- 2026-11-28 — created.
"""


def _git(*args: str, env: dict[str, str] | None = None) -> None:
    subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, **(env or {})},
    )


def _commit_task(tmp_path, status: str, sequence: int = 0) -> None:
    path = tmp_path / TASK_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(FRONT.format(status=status), encoding="utf-8")
    _git("add", TASK_FILE)
    # Явные даты: время коммита сравнивается с секундной точностью, а тест
    # выполняется быстрее секунды. Последовательность задаёт порядок во времени.
    stamp = f"2026-11-28T10:{sequence:02d}:00+00:00"
    _git(
        "commit",
        "-q",
        "-m",
        f"task status {status}",
        env={"GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp},
    )


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _git("init", "-q", "-b", "main")
    _git("config", "user.email", "tester@example.com")
    _git("config", "user.name", "Tester")
    _commit_task(tmp_path, "in_progress", sequence=0)
    return tmp_path


def test_branch_status_wins_over_stale_main(repo) -> None:
    # Одинаковая дата `updated` в шапке не должна отдавать приоритет `main`.
    _git("checkout", "-q", "-b", "task/T-0001-demo")
    _commit_task(repo, "merged", sequence=5)

    tasks = {task.id: task for task in tasks_index.collect()}

    assert tasks["T-0001"].status == "merged"
    assert tasks["T-0001"].ref == "task/T-0001-demo"


def test_newer_main_commit_wins_over_branch(repo) -> None:
    _git("checkout", "-q", "-b", "task/T-0001-demo")
    _commit_task(repo, "needs_rework", sequence=5)
    _git("checkout", "-q", "main")
    _commit_task(repo, "merged", sequence=9)

    tasks = {task.id: task for task in tasks_index.collect()}

    assert tasks["T-0001"].status == "merged"
    assert tasks["T-0001"].ref == "main"
