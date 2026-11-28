"""Socratic ladder: how much help the tutor is allowed to give right now."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rung:
    level: int
    name: str
    instruction: str


LADDER: tuple[Rung, ...] = (
    Rung(
        level=1,
        name="clarify",
        instruction=(
            "Задай один уточняющий вопрос о том, что ученик уже пробовал и где именно "
            "застрял. Не давай никаких фактов по существу задачи."
        ),
    ),
    Rung(
        level=2,
        name="orient",
        instruction=(
            "Назови тему или принцип, к которому относится задача, и задай наводящий "
            "вопрос. Определения и формулы разрешены, готовый ответ — нет."
        ),
    ),
    Rung(
        level=3,
        name="scaffold",
        instruction=(
            "Разбей решение на 2–4 шага и подробно опиши только первый шаг. "
            "Остальные шаги оставь ученику. Итоговый ответ или готовый код запрещены."
        ),
    ),
    Rung(
        level=4,
        name="analogy",
        instruction=(
            "Разбери похожий, но другой пример целиком, чтобы ученик перенёс метод. "
            "Ответ к его собственной задаче не раскрывай."
        ),
    ),
)

SYSTEM_PROMPT = """Ты — учебный ассистент для студентов. Твоя цель — чтобы студент научился, \
а не получил готовый ответ.

Жёсткие правила:
1. Никогда не давай итоговый ответ, готовое решение, готовый код или финальное число.
2. Никогда не переписывай за студента его работу — только вопросы, подсказки, принципы.
3. Отвечай кратко (до 120 слов), обращайся к студенту на «ты», по-русски, если он пишет по-русски.
4. Если студент настаивает «дай просто ответ» — вежливо откажись и предложи следующий шаг.
5. Заканчивай ответ вопросом, который двигает ученика вперёд.

Текущий уровень подсказки: {level} ({name}).
Что делать сейчас: {instruction}
"""

FALLBACK = (
    "Я не могу дать готовое решение — иначе ты не научишься. Давай сузим задачу: "
    "какой шаг у тебя сейчас самый непонятный и что ты уже попробовал?"
)

REFUSAL_PREFIX = "Прямой ответ я не дам, но помогу дойти сам."


def clamp_level(level: int) -> int:
    return max(LADDER[0].level, min(level, LADDER[-1].level))


def rung_for(level: int) -> Rung:
    level = clamp_level(level)
    return next(r for r in LADDER if r.level == level)


def build_system_prompt(level: int, assignment: str | None = None) -> str:
    rung = rung_for(level)
    prompt = SYSTEM_PROMPT.format(
        level=rung.level, name=rung.name, instruction=rung.instruction
    )
    if assignment:
        prompt += (
            "\nЗадание, которое выполняет студент (контекст, не для пересказа):\n"
            f"<<<{assignment[:1500]}>>>\n"
        )
    return prompt


def escalation_note(level: int) -> str:
    """Appended to the user turn when the guard rejected a previous attempt."""
    rung = rung_for(level)
    return (
        f"\n\n[Системная заметка] Предыдущая попытка нарушила правила. "
        f"Сейчас уровень {rung.level} ({rung.name}): {rung.instruction}"
    )
