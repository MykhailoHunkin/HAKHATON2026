"""Подписи для значений, которые хранятся в БД латиницей.

В базе и в API остаются стабильные идентификаторы (`novice`, `help_seeking`),
а в интерфейс отдаём русский текст. Шаблоны не должны знать про эти словари
напрямую — они получают готовые функции из `app/core/labels.py`.
"""

from __future__ import annotations

LEVEL_LABELS = {
    "novice": "новичок",
    "developing": "в процессе",
    "proficient": "уверенный",
    "unknown": "не определён",
}

SIGNAL_LABELS = {
    "strength": "сильная сторона",
    "misconception": "заблуждение",
    "help_seeking": "просит помощь",
    "note": "заметка",
}

VERDICT_LABELS = {
    "ok": "пропущено",
    "direct_answer": "готовый ответ",
    "code_solution": "готовый код",
    "final_number": "итоговое число",
}

SESSION_STATUS_LABELS = {
    "active": "активен",
    "closed": "закрыт",
    "archived": "архив",
}

FEEDBACK_KIND_LABELS = {
    "note": "заметка",
    "flag": "флаг",
    "praise": "похвала",
}

ROLE_LABELS = {
    "student": "Студент",
    "assistant": "Ассистент",
    "teacher": "Учитель",
}


def _lookup(table: dict[str, str], value: str | None, fallback: str = "—") -> str:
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


def plural_ru(count: int, one: str, few: str, many: str) -> str:
    """«1 вопрос / 2 вопроса / 5 вопросов» — без этого в UI читается криво."""
    tail_two = count % 100
    tail_one = count % 10
    if 11 <= tail_two <= 14:
        return many
    if tail_one == 1:
        return one
    if 2 <= tail_one <= 4:
        return few
    return many
