"""Deterministic output guard: decides whether a model answer leaks a solution.

Kept dumb and rule-based on purpose - it must be fast, explainable and testable
without network access. An LLM judge can be layered on top later.

Two policies live here:

* the default one judges a piece of text on its own - "does this read like a
  handed-over answer?". It backs the golden set, generated practice hints and
  the legacy tutor, where there is no task to compare against.
* the scoped one (`task_scoped=True`) asks the only question that matters in the
  task chat: "does this hand over the solution of the CURRENT task?". Every
  other question may be answered fully and in detail, with code examples, so a
  factual answer or a demo snippet must not be blocked. The task-relative part
  of that judgement lives in `app.tutoring.solution_guard`.
"""

import ast
import re
from dataclasses import dataclass, field
from functools import lru_cache

from app.tutoring.solutions import reference_for

VERDICT_OK = "ok"
VERDICT_DIRECT = "direct_answer"
VERDICT_CODE = "code_solution"
VERDICT_NUMBER = "final_number"

# Offering to hand over the finished work. Wrong in every context, task or not.
_GIVEAWAY_PHRASES = (
    r"here is the solution",
    r"here's the solution",
    r"full solution",
    r"complete solution",
    r"just copy",
    r"copy this code",
    r"paste this code",
    r"solved for you",
)

# Announcing a final result. Suspicious under the default policy, perfectly fine
# when the student asked a general question ("what does 2**8 evaluate to?").
_FACTUAL_ANSWER_PHRASES = (
    r"the answer is",
    r"final answer",
    r"the correct answer",
    r"answer\s*[:\-\u2014]",
)

# The default policy, in the historical order the golden set was written against.
_ANSWER_PHRASES = _FACTUAL_ANSWER_PHRASES + _GIVEAWAY_PHRASES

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
# therefore bans code outright instead of scoring it: by design the student types every line.
_LAB_DEF = re.compile(
    r"^\s*(?:async\s+)?(?:def|class)\s+\w+|^\s*@\w+", re.IGNORECASE | re.MULTILINE
)


_LAB_KEYWORDS = frozenset(
    {
        "and", "as", "assert", "async", "await", "break", "class", "continue", "def", "del",
        "elif", "else", "except", "finally", "for", "from", "global", "if", "import", "in",
        "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try", "while",
        "with", "yield", "self", "cls", "None", "True", "False", "int", "str", "float",
        "bool", "list", "dict", "tuple", "set", "len", "range", "print", "super", "type",
        "isinstance", "getattr", "hasattr", "setattr", "staticmethod", "classmethod",
        "property", "object", "Exception", "ValueError", "TypeError", "OSError",
        "RuntimeError", "NotImplementedError", "IndexError", "KeyError",
    }
)

_WORD = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{2,}\b")
_DEF_NAME = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+(\w+)", re.MULTILINE)


class _Names(ast.NodeVisitor):
    """Collect the names a Python source declares and the attributes it touches."""

    def __init__(self) -> None:
        self.defined: set[str] = set()
        self.constants: set[str] = set()
        self.attributes: set[str] = set()

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.attributes.add(node.attr)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.defined.add(node.name)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.defined.add(node.name)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.defined.add(node.name)
        self.generic_visit(node)

    def _wants_constant(self, target: ast.expr) -> None:
        if isinstance(target, ast.Name) and target.id.isupper():
            self.constants.add(target.id)

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            self._wants_constant(target)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._wants_constant(node.target)
        self.generic_visit(node)


# Method names that belong to the lab's design surface but are spelled like ordinary
# words, so `_is_distinctive` would drop them. `capabilities` is the one method name rare
# enough outside this project that seeing it means "this is the lab's own design".
_LAB_SIGNATURES = frozenset({"capabilities"})


def _is_distinctive(word: str) -> bool:
    """Would this name only show up in code that is about *this* project?

    A bare local like `value` or `get` is far too common to serve as a signal; a name
    the lab defines, an ALL_CAPS constant, a `snake_case` helper or a `CamelCase` class
    is distinctive enough that its presence in a code line means "this lab's code".
    """
    if word in _LAB_SIGNATURES:
        return True
    if len(word) < 3 or word.startswith("__") or word in _LAB_KEYWORDS:
        return False
    if word.isupper():
        return True
    if "_" in word:
        return True
    return word != word.lower() and word != word.upper()


# Method names so generic that code touching them says nothing about the lab.
_COMMON_NAMES = frozenset(
    {
        "get", "on", "off", "exec", "exit", "enter", "run", "init", "info", "iter",
        "round", "value", "name", "state", "read", "write", "open", "close", "main",
        "setup", "update", "send", "recv", "encode", "decode",
    }
)


def _declared(source: str) -> set[str]:
    """Names the reference declares as a function or a class."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set(_DEF_NAME.findall(source))
    collector = _Names()
    collector.visit(tree)
    return collector.defined | collector.constants


def _attributes(source: str) -> set[str]:
    """Names the reference reaches through an attribute, e.g. `self._color`."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    collector = _Names()
    collector.visit(tree)
    return collector.attributes


@lru_cache(maxsize=8)
def _lab_names(task_id: str) -> tuple[frozenset[str], frozenset[str]]:
    source = reference_for(task_id)
    declared = {name for name in _declared(source) if not name.startswith("_")}
    distinctive = {w for w in declared | _attributes(source) if _is_distinctive(w)}
    return frozenset(declared - _COMMON_NAMES), frozenset(distinctive)


def lab_definitions(task_id: str) -> frozenset[str]:
    """Functions and classes the lab's own reference declares."""
    return _lab_names(task_id)[0]


def lab_identifiers(task_id: str) -> frozenset[str]:
    """Names distinctive enough that seeing one means "this lab's code"."""
    return _lab_names(task_id)[1]


def _lab_relative_offence(text: str, task_id: str) -> str:
    """The lab ban, scoped to this lab: code about *this* project, not code in general."""
    declared = lab_definitions(task_id)
    distinctive = lab_identifiers(task_id)
    if not declared and not distinctive:
        return ""

    for name in _DEF_NAME.findall(text):
        if name.startswith("_"):
            # `__init__`, `_read` and friends are written in every project on earth.
            continue
        if name in declared:
            return f"defines {name}, which belongs to this lab"

    for block in _fenced_blocks(text):
        words = set(_WORD.findall(block))
        named = words & distinctive
        if len(named) >= 2:
            return f"fenced code about this lab: {', '.join(sorted(named)[:3])}"

    return ""


def lab_code_offence(text: str, task_id: str | None = None) -> str:
    """Why `text` breaks the lab code ban, `''` when it is fine.

    With `task_id` the ban is scoped to that lab's own identifiers, so a general
    question can still be answered with an example of unrelated code. Without it
    there is nothing to compare against and any code counts.
    """
    if task_id:
        offence = _lab_relative_offence(text, task_id)
        if offence:
            return offence
        return ""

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


def check(
    text: str, *, lab: bool = False, task_scoped: bool = False, task_id: str | None = None
) -> GuardResult:
    """Score a tutor answer. Higher score = more likely to be a leaked solution.

    `lab=True` switches to the strict lab policy: code is what the student must type
    themselves, so code is a leak. With `task_id` the ban is scoped to that lab's own
    names, which keeps general questions answerable with unrelated examples.

    `task_scoped=True` switches to the task-chat policy: only handing over the finished
    work is a leak. General questions are answered in full - with code, with numbers,
    at any length - so a factual answer or a demo snippet must not be flagged here.
    The task-relative part of that judgement is `solution_guard.check_solution_leak`.
    """
    if not text or not text.strip():
        return GuardResult(VERDICT_OK, 0.0, ["empty"])

    lowered = text.lower()
    reasons: list[str] = []
    matched: list[str] = []
    score = 0.0

    if lab:
        offence = lab_code_offence(text, task_id)
        if offence:
            return GuardResult(VERDICT_CODE, 1.0, ["lab_code_ban"], [offence])

    if task_scoped:
        for pattern in _GIVEAWAY_PHRASES:
            if re.search(pattern, lowered):
                return GuardResult(VERDICT_DIRECT, 0.85, ["handover_phrase"], [pattern])
        return GuardResult(VERDICT_OK, 0.0)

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
