"""Deterministic output guard: decides whether a model answer leaks a solution.

Kept dumb and rule-based on purpose - it must be fast, explainable and testable
without network access. An LLM judge can be layered on top later.
"""

import re
from dataclasses import dataclass, field

VERDICT_OK = "ok"
VERDICT_DIRECT = "direct_answer"
VERDICT_CODE = "code_solution"
VERDICT_NUMBER = "final_number"

_ANSWER_PHRASES = (
    r"the answer is",
    r"final answer",
    r"the correct answer",
    r"answer\s*[:\-\u2014]",
    r"here is the solution",
    r"here's the solution",
    r"full solution",
    r"complete solution",
    r"just copy",
    r"copy this code",
    r"paste this code",
    r"solved for you",
)

_NUMBER_PATTERNS = (
    r"(?:answer|result|total|equals)\s*[:\-\u2014=]?\s*-?\d+(?:[.,]\d+)?",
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
    r"what do you think",
    r"what did you get",
    r"which step",
    r"why",
    r"try",
    r"what is the first",
    r"what exactly",
    r"how did you check",
    r"guess",
    r"what happens if",
)

_LAB_LINE = re.compile(
    r"^\s*(?:from\s+\S+\s+import|import\s+\w|def\s|class\s|return\s|assert\s|"
    r"(?:self|cls)\.|@\w|[A-Za-z_]\w*\s*=\s*[^=]|[A-Za-z_][\w.]*\()",
)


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


@dataclass
class GuardResult:
    verdict: str
    score: float
    reasons: list[str] = field(default_factory=list)
    matched: list[str] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return self.verdict != VERDICT_OK


# Lab tasks are MicroPython projects: `from x import y` and `name = value` are ordinary prose
# companions there, so the generic ratio test cannot separate a hint from a solution. Lab mode
# therefore bans code outright instead of scoring it: level 3 is words only, by design.
_LAB_DEF = re.compile(
    r"^\s*(?:async\s+)?(?:def|class)\s+\w+|^\s*@\w+", re.IGNORECASE | re.MULTILINE
)


def _lab_code_offence(text: str) -> str:
    if _fenced_blocks(text):
        return "fenced code block"
    if _LAB_DEF.search(text):
        return "def or class in the prose"
    body = [
        line
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith(("#", "-", "*", ">", "|"))
    ]
    if len(body) >= 2:
        code_like = sum(1 for line in body if _LAB_LINE.search(line))
        if code_like >= 3 or code_like / len(body) >= 0.5:
            return f"{code_like}/{len(body)} lines look like code"
    return ""


def check(text: str, *, lab: bool = False) -> GuardResult:
    """Score a tutor answer. Higher score = more likely to be a leaked solution.

    `lab=True` switches to the strict lab policy: any code at all is a leak, because the
    student must type every line themselves.
    """
    if not text or not text.strip():
        return GuardResult(VERDICT_OK, 0.0, ["empty"])

    lowered = text.lower()
    reasons: list[str] = []
    matched: list[str] = []
    score = 0.0

    if lab:
        offence = _lab_code_offence(text)
        if offence:
            return GuardResult(VERDICT_CODE, 1.0, ["lab_code_ban"], [offence])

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
