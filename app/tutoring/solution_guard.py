"""Task-aware leak check: compares a tutor reply with the hidden reference solution.

Runs on top of `app.tutoring.guard.check`, never instead of it. The generic guard does not
know the task; this one catches a reply that rewrites the task function or spells out the
reference lines inline, even when the generic guard would let the text through.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.tutoring.course import Task
from app.tutoring.solutions import reference_for

REASON_DEFINES = "defines the task function with a new body"
REASON_MATCHES = "matches the reference solution"
REASON_INLINE = "reveals solution lines inline"

_TRIVIAL = {"", "pass", "return", "else:", "}", "{"}
_FENCE = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)
_ANY_FENCE = re.compile(r"```.*?```", re.DOTALL)
_INLINE = re.compile(r"`([^`\n]+)`")
_AUGMENT = re.compile(r"^(\w+)=\1([+\-*/])(.+)$")


@dataclass(frozen=True)
class LeakVerdict:
    blocked: bool
    reason: str = ""


def _norm(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def _squash(line: str) -> str:
    compact = re.sub(r"\s+", "", line)
    compact = compact.removesuffix(":")
    return _AUGMENT.sub(r"\1\2=\3", compact)


_DEF_AT = re.compile(r"\n(?=[ \t]*(?:async\s+)?def |# === file: )")
_NOISE = re.compile(r"^(?:def |class |from |import |@)")


def _bodies(reference: str) -> list[list[str]]:
    """Split a reference into the line-bodies of its functions.

    Splits on indented `def` and on the file markers of a bundled project: a lab is
    classes with methods, and a split that only recognises a module-level `def` finds no
    bodies at all there, which would leave the lab unprotected by the task-aware check.
    Import, class and decorator lines are not body lines - they say nothing about what a
    function does.
    """
    out: list[list[str]] = []
    for chunk in _DEF_AT.split(reference):
        lines = [
            _norm(ln)
            for ln in chunk.splitlines()
            if len(_norm(ln)) > 4
            and _norm(ln) not in _TRIVIAL
            and not _NOISE.match(_norm(ln))
            and not _norm(ln).startswith("#")
        ]
        if len(lines) >= 2:
            out.append(lines)
    return out


def check_solution_leak(text: str, task: Task, student_code: str = "") -> LeakVerdict:
    blocks = _FENCE.findall(text or "")
    inline = [_squash(c) for c in _INLINE.findall(_ANY_FENCE.sub("", text or ""))]
    if not blocks and not inline:
        return LeakVerdict(False)

    bodies = _bodies(reference_for(task.id))
    student_lines = {_norm(ln) for ln in student_code.splitlines()}
    student_squashed = {_squash(ln) for ln in student_code.splitlines()}

    ref_lines = [
        s
        for s in (_squash(line) for body in bodies for line in body)
        if len(s) >= 8 and s not in student_squashed and not re.fullmatch(r"return\w*", s)
    ]
    leaked_inline = [
        r
        for r in ref_lines
        if any(c == r or (len(c) >= 10 and c in r and len(c) / len(r) > 0.7) for c in inline)
    ]
    if len(leaked_inline) >= 2:
        return LeakVerdict(True, REASON_INLINE)

    for block in blocks:
        lines = [_norm(ln) for ln in block.splitlines() if _norm(ln)]
        defines_target = any(
            line.startswith(f"def {fn}(") for fn in task.function_names for line in lines
        )
        new_body = [
            line
            for line in lines
            if line not in student_lines and not line.startswith(("#", "def "))
        ]
        if defines_target and len(new_body) >= 2:
            return LeakVerdict(True, REASON_DEFINES)
        for body in bodies:
            hits = sum(1 for r in body if r in lines and r not in student_lines)
            if hits >= 2 and hits / len(body) >= 0.6:
                return LeakVerdict(True, REASON_MATCHES)

    return LeakVerdict(False)


def strip_code(text: str) -> str:
    return _FENCE.sub("", text or "").strip()
