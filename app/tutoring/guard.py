"""Deterministic output guard: decides whether a model answer leaks a solution.

Kept dumb and rule-based on purpose — it must be fast, explainable and testable
without network access. An LLM judge can be layered on top later.
"""

import re
from dataclasses import dataclass, field

VERDICT_OK = "ok"
VERDICT_DIRECT = "direct_answer"
VERDICT_CODE = "code_solution"
VERDICT_NUMBER = "final_number"

_ANSWER_PHRASES = (
    r"правильный ответ",
    r"верный ответ",
    r"итоговый ответ",
    r"ответ\s*[:\-—]",
    r"the answer is",
    r"final answer",
    r"полное решение",
    r"готовое решение",
    r"вот решение",
    r"просто скопируй",
    r"скопируй",
    r"вставь этот код",
    r"just copy",
    r"here is the solution",
    r"here's the solution",
)

_NUMBER_PATTERNS = (
    r"(?:ответ|итог|result|ответ равен)\s*[:\-—=]?\s*-?\d+(?:[.,]\d+)?",
    r"=\s*-?\d+(?:[.,]\d+)?\s*$",
    r"\*\*\s*-?\d+(?:[.,]\d+)?\s*\*\*\s*$",
)

_CODE_HINTS = (
    r"^\s*(?:def|class|function|const|let|var|public|private|static)\b",
    r"^\s*#include\b",
    r"^\s*(?:import|from)\s+\w+",
    r"^\s*(?:for|while|if|elif|else|try|except|with)\b.*:\s*$",
    r"^\s*(?:for|while|if)\s*\(.*\)\s*\{",
    r"^\s*(?:return|yield|print|console\.log)\b",
    r"^\s*[A-Za-z_]\w*\s*=\s*[^=].*$",
    r"=>",
    r";\s*$",
)

_HINT_MARKERS = (
    r"как ты думаешь",
    r"что получилось",
    r"какой шаг",
    r"почему",
    r"попробуй",
    r"какой первый",
    r"что именно",
    r"как ты проверял",
    r"предположи",
)


@dataclass
class GuardResult:
    verdict: str
    score: float
    reasons: list[str] = field(default_factory=list)
    matched: list[str] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return self.verdict != VERDICT_OK


def _code_line_ratio(text: str) -> float:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return 0.0
    code_like = sum(
        1 for ln in lines if any(re.search(p, ln, re.IGNORECASE) for p in _CODE_HINTS)
    )
    return code_like / len(lines)


def _fenced_blocks(text: str) -> list[str]:
    return re.findall(r"```[a-zA-Z0-9_+-]*\n(.*?)```", text, re.DOTALL)


def check(text: str) -> GuardResult:
    """Score a tutor answer. Higher score = more likely to be a leaked solution."""
    if not text or not text.strip():
        return GuardResult(VERDICT_OK, 0.0, ["empty"])

    lowered = text.lower()
    reasons: list[str] = []
    matched: list[str] = []
    score = 0.0

    for pattern in _ANSWER_PHRASES:
        if re.search(pattern, lowered):
            score = max(score, 0.85)
            reasons.append("answer_phrase")
            matched.append(pattern)
            break

    for pattern in _NUMBER_PATTERNS:
        if re.search(pattern, lowered, re.MULTILINE):
            score = max(score, 0.75)
            reasons.append("final_number")
            matched.append(pattern)
            break

    blocks = _fenced_blocks(text)
    code_lines = sum(len(b.strip().splitlines()) for b in blocks)
    ratio = _code_line_ratio(text)
    if code_lines >= 2 or ratio >= 0.5:
        score = max(score, 0.9)
        reasons.append("code_block")
        matched.append(f"code_lines={code_lines},ratio={ratio:.2f}")

    looks_like_question = "?" in text or any(
        re.search(p, lowered) for p in _HINT_MARKERS
    )
    if looks_like_question:
        score = max(0.0, score - 0.3)

    if len(text) > 1800 and not looks_like_question:
        score = max(score, 0.6)
        reasons.append("long_monologue")

    if score >= 0.9:
        verdict = VERDICT_CODE
    elif score >= 0.8:
        verdict = VERDICT_DIRECT
    elif score >= 0.7:
        verdict = VERDICT_NUMBER
    else:
        verdict = VERDICT_OK

    return GuardResult(verdict, round(score, 3), reasons, matched)
