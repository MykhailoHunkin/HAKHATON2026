"""Wipe every trace of student activity, keeping the accounts themselves.

Removes chat sessions, messages, learner cards, profile evidence and the `tk.*` event stream.
Accounts and their password hashes are kept, so teammates can still sign in with
`DEMO_PASSWORD` and see a clean, empty system. Pre-rebrand accounts are renamed to English
in place instead of being recreated, which keeps their ids stable.

The demo class is only seeded when no demo students exist yet. Use `--seed` to force a fresh
deterministic class (needed to demo teacher telemetry, which needs activity to aggregate).

Destructive by design, so it runs the same guard as `dev.ps1 db-reset`: only a throwaway local
database is accepted.
"""

from __future__ import annotations

import sys

from sqlalchemy import delete, func, select

from app.core.config import get_settings
from app.core.db import get_session_factory, init_db
from app.models import (
    Assignment,
    AuditLog,
    ChatSession,
    Course,
    LearnerProfile,
    Message,
    MessageEvent,
    ProfileEvidence,
    ProfileVersion,
    TeacherFeedback,
)
from app.services.tukey_demo import rename_legacy_users, seed_demo_class
from scripts.db.guard import check

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Child tables first: MySQL enforces the foreign keys, SQLite in tests does not.
WIPE_ORDER = (
    MessageEvent,
    ProfileEvidence,
    ProfileVersion,
    TeacherFeedback,
    Message,
    ChatSession,
    LearnerProfile,
    AuditLog,
    Assignment,
    Course,
)


def wipe(db) -> dict[str, int]:
    """Delete in foreign-key order and report how many rows went away."""
    removed: dict[str, int] = {}
    for model in WIPE_ORDER:
        table = model.__tablename__
        removed[table] = db.scalar(select(func.count()).select_from(model)) or 0
        db.execute(delete(model))
        db.flush()
    db.commit()
    return {name: count for name, count in removed.items() if count}


def main(argv: list[str]) -> int:
    settings = get_settings()
    ok, detail = check(settings.database_url, settings.app_env)
    if not ok:
        print(f"reset refusing to run: {detail}", file=sys.stderr)
        return 1

    init_db()
    with get_session_factory()() as db:
        renamed = rename_legacy_users(db)
        if renamed:
            print(f"  renamed {renamed} pre-rebrand accounts")
        removed = wipe(db)
        if removed:
            for name, count in removed.items():
                print(f"  removed {count:5} {name}")
        else:
            print("  nothing to remove")
        if "--seed" in argv:
            created = seed_demo_class(db, force=True)
            print(f"  seeded activity for {created} demo students")
        else:
            print("  accounts kept, activity empty (pass --seed to rebuild the demo class)")

    print(f"reset: ok on {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
