"""Проверка схемы и кириллицы на MySQL после миграций. Только для CI.

Локально не нужен: там достаточно `python scripts/db/check.py`.
"""

from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from sqlalchemy import inspect, text

from app.core.db import get_engine
from app.models import Base

SAMPLE = "Проверка кириллицы"
failures: list[str] = []

engine = get_engine()

names = set(inspect(engine).get_table_names())
missing = set(Base.metadata.tables) - names
if missing:
    failures.append(f"missing tables: {sorted(missing)}")
else:
    print(f"schema ok: {len(names)} tables")

with engine.begin() as conn:
    conn.execute(
        text(
            "INSERT INTO users (email, name, role, created_at) "
            "VALUES (:email, :name, 'student', NOW())"
        ),
        {"email": "utf8@ci", "name": SAMPLE},
    )

with engine.connect() as conn:
    got = conn.execute(text("SELECT name FROM users WHERE email = 'utf8@ci'")).scalar()

if got != SAMPLE:
    failures.append(f"utf8mb4 roundtrip broken: {got!r}")
else:
    print(f"utf8mb4 roundtrip ok: {got}")

if failures:
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    raise SystemExit(1)

print("mysql check passed")
