"""Сводка задач: docs/tasks/*.md из main и всех task-веток (раздел 3).

Без внешних систем. Читает git-ветки, печатает таблицу и следующий номер.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FRONT = re.compile(r"^---\s*$(.*?)^---\s*$", re.MULTILINE | re.DOTALL)
TASK_PATH = re.compile(r"^docs/tasks/(T-\d{4})-[a-z0-9-]+\.md$")
STATUSES = ("backlog", "in_progress", "on_stage", "needs_rework", "merged", "cancelled")


@dataclass
class Task:
    id: str
    title: str
    status: str
    owner: str
    branch: str
    updated: str
    ref: str
    last_note: str
    touched: int = 0


def git(*args: str) -> str:
    try:
        return subprocess.check_output(
            ["git", *args], stderr=subprocess.DEVNULL, text=True, encoding="utf-8"
        )
    except (OSError, subprocess.SubprocessError):
        return ""


def _touched(ref: str, path: str) -> int:
    """Время последнего коммита, менявшего файл задачи в этой ветке."""
    stamp = git("log", "-1", "--format=%ct", ref, "--", path).strip()
    return int(stamp) if stamp.isdigit() else 0


def parse_front(text: str) -> dict[str, str]:
    match = FRONT.search(text)
    if not match:
        return {}
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        data[key.strip()] = value.split("#")[0].strip()
    return data


def last_journal_line(text: str) -> str:
    section = text.split("## Журнал итераций", 1)
    if len(section) < 2:
        return ""
    lines = [ln.strip("- ").strip() for ln in section[1].splitlines() if ln.strip().startswith("-")]
    return lines[-1][:70] if lines else ""


def refs() -> list[str]:
    raw = git("for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes")
    out = []
    for line in raw.splitlines():
        name = line.strip()
        if not name or name.endswith("/HEAD"):
            continue
        if name.startswith("origin/"):
            name = name[len("origin/") :]
        out.append(name)
    return sorted(set(out))


def collect() -> list[Task]:
    tasks: dict[str, Task] = {}
    for ref in refs():
        listing = git("ls-tree", "-r", "--name-only", ref, "docs/tasks/")
        for path in listing.splitlines():
            match = TASK_PATH.match(path.strip())
            if not match:
                continue
            content = git("show", f"{ref}:{path.strip()}")
            if not content:
                continue
            meta = parse_front(content)
            task_id = meta.get("id") or match.group(1)
            task = Task(
                id=task_id,
                title=meta.get("title", ""),
                status=meta.get("status", "unknown"),
                owner=meta.get("owner", ""),
                branch=meta.get("branch", ref),
                updated=meta.get("updated", meta.get("created", "")),
                ref=ref,
                last_note=last_journal_line(content),
                touched=_touched(ref, path.strip()),
            )
            known = tasks.get(task_id)
            if known is None or _rank(task) > _rank(known):
                tasks[task_id] = task
    return [tasks[k] for k in sorted(tasks)]


def _rank(task: Task) -> tuple[int, int]:
    """Свежесть записи: время коммита файла, затем приоритет main при равенстве.

    Дата `updated` в шапке задачи имеет дневную точность, поэтому одинаковые даты на ветке и в
    `main` не различаются — раньше из-за этого всегда выигрывал `main` и статус с
    ветки был не виден.
    """
    return (task.touched, int(task.ref == "main"))


def main() -> int:
    git("fetch", "--all", "--prune")
    tasks = collect()

    if not tasks:
        print("Задач пока нет. Создай docs/tasks/T-0001-slug.md в ветке task/T-0001-slug.")
        print("Следующий номер: T-0001")
        return 0

    print(f"{'ID':<7} {'STATUS':<14} {'OWNER':<18} {'BRANCH':<26} TITLE")
    print("-" * 110)
    for t in tasks:
        print(f"{t.id:<7} {t.status:<14} {t.owner:<18} {t.branch:<26} {t.title}")
        if t.last_note:
            print(f"{'':<7} └ {t.last_note}")

    numbers = [int(t.id.split("-")[1]) for t in tasks]
    print(f"\nВсего: {len(tasks)}. Следующий номер: T-{max(numbers) + 1:04d}")
    unknown = [t.id for t in tasks if t.status not in STATUSES]
    if unknown:
        print(f"ВНИМАНИЕ: неизвестный статус у {', '.join(unknown)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
