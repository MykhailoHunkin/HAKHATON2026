"""CI guard: branch naming + task file presence (раздел 3 и 5.2 фреймворка)."""

import os
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BRANCH_RE = re.compile(r"^task/T-(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*$")
TASKS_DIR = Path("docs/tasks")


def resolve_branch() -> str:
    for env in ("GITHUB_HEAD_REF", "GITHUB_REF_NAME", "CI_BRANCH"):
        value = os.getenv(env)
        if value:
            return value
    return ""


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    branch = argv[0] if argv else resolve_branch()

    if not branch:
        print("guard: branch name is unknown (set GITHUB_HEAD_REF or pass as argv[1])")
        return 2

    if branch in {"main", "master"}:
        print(f"guard: {branch} is a protected branch, nothing to check")
        return 0

    match = BRANCH_RE.match(branch)
    if not match:
        print(f"guard::error::branch '{branch}' must match task/T-NNNN-slug", file=sys.stderr)
        return 1

    task_id = f"T-{match.group(1)}"
    if not TASKS_DIR.exists():
        print(f"guard::error::missing {TASKS_DIR}/ directory", file=sys.stderr)
        return 1

    found = sorted(TASKS_DIR.glob(f"{task_id}-*.md"))
    if not found:
        print(
            f"guard::error::no docs/tasks/{task_id}-*.md in branch {branch}",
            file=sys.stderr,
        )
        return 1

    duplicates = list(TASKS_DIR.glob(f"{task_id}-*.md"))
    if len(duplicates) > 1:
        print(
            f"guard::error::task id {task_id} used by several files: "
            + ", ".join(p.name for p in duplicates),
            file=sys.stderr,
        )
        return 1

    print(f"guard: ok — {branch} -> {found[0].as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
