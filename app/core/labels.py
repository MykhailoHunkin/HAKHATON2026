"""Display labels for values stored as stable latin identifiers.

The database and the API keep machine identifiers (`novice`, `help_seeking`);
the UI renders human text through these dictionaries. Templates must not know
about the tables directly ? they call the helpers below instead.
"""

from __future__ import annotations

LEVEL_LABELS = {
    "novice": "novice",
    "developing": "developing",
    "proficient": "proficient",
    "unknown": "not determined",
}

SIGNAL_LABELS = {
    "strength": "strength",
    "misconception": "misconception",
    "help_seeking": "asks for help",
    "note": "note",
}

VERDICT_LABELS = {
    "ok": "passed",
    "direct_answer": "direct answer",
    "code_solution": "ready-made code",
    "final_number": "final number",
}

SESSION_STATUS_LABELS = {
    "active": "active",
    "closed": "closed",
    "archived": "archived",
}

FEEDBACK_KIND_LABELS = {
    "note": "note",
    "flag": "flag",
    "praise": "praise",
}

ROLE_LABELS = {
    "student": "Student",
    "assistant": "Assistant",
    "teacher": "Teacher",
}


def _lookup(table: dict[str, str], value: str | None, fallback: str = "?") -> str:
    if not value:
        return fallback
    return table.get(value, value)


def level(value: str | None) -> str:
    return _lookup(LEVEL_LABELS, value)


def signal(value: str | None) -> str:
    return _lookup(SIGNAL_LABELS, value)


def verdict(value: str | None) -> str:
    return _lookup(VERDICT_LABELS, value)


def session_status(value: str | None) -> str:
    return _lookup(SESSION_STATUS_LABELS, value)


def feedback_kind(value: str | None) -> str:
    return _lookup(FEEDBACK_KIND_LABELS, value)


def role(value: str | None) -> str:
    return _lookup(ROLE_LABELS, value)


def plural_en(count: int, one: str, many: str) -> str:
    """`1 question` / `2 questions` ? English needs only two forms."""
    return one if count == 1 else many
