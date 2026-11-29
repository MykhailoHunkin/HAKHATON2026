"""Deterministic demo class for Binas OS: 24 students with 30 days of learning activity."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import hash_password
from app.core.config import get_settings
from app.models import AuditLog, User, utcnow
from app.services import tukey_store as st
from app.tutoring.course import COURSE

NAMES = (
    "Ana", "Ben", "Chloe", "Daniel", "Ella", "Felix",
    "Grace", "Hugo", "Iris", "Jonas", "Kira", "Leo",
    "Maya", "Noah", "Olivia", "Peter", "Quinn", "Rosa",
    "Sam", "Tara", "Umar", "Vera", "Will", "Zoe",
)
TEACHER_NAME = "Ms. Rivera"
TEACHER_EMAIL = "teacher@binas.demo"
STUDENT_EMAIL_DOMAIN = "binas.demo"
QUESTIONS = (
    ("loops", "Why does range(1, n) skip the last number?"),
    ("lists", "Is sorted() slower than sort()?"),
    ("files", "Do I have to close the file if I use with?"),
    ("dictionaries", "What is the difference between d[key] and d.get(key)?"),
)
INACTIVE_GAP_DAYS = 9
ERRORS = ("AssertionError", "AssertionError", "AssertionError", "TypeError", "NameError", "IndexError", "Timeout")

# Accounts created before the rebrand kept Cyrillic names and addresses. Stored data is
# English-only from now on, so these rows are rewritten in place rather than recreated.
LEGACY_USERS: dict[str, tuple[str, str | None]] = {
    "teacher@school.demo": (TEACHER_NAME, TEACHER_EMAIL),
    "анна.ковальчук@student.demo": ("Ana Kovalenko", "ana.kovalenko@student.demo"),
    "дмитрий.соколов@student.demo": ("Dmytro Sokolov", "dmytro.sokolov@student.demo"),
    "мария.лебедева@student.demo": ("Maria Lebedeva", "maria.lebedeva@student.demo"),
}


def rename_legacy_users(db: Session) -> int:
    """Rewrite pre-rebrand account rows in place. Returns how many rows actually changed."""
    changed = 0
    for email, (name, new_email) in LEGACY_USERS.items():
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            continue
        touched = False
        if user.name != name:
            user.name = name
            touched = True
        if new_email and user.email != new_email:
            taken = db.scalar(select(User).where(User.email == new_email))
            if taken is None:
                user.email = new_email
                touched = True
        if touched:
            changed += 1
    if changed:
        db.commit()
    return changed


def _add(db: Session, actor: int, action: str, at: datetime, **payload) -> AuditLog:
    row = AuditLog(actor_id=actor, action=action, payload=payload, created_at=at)
    db.add(row)
    return row


def _run_payload(task, rng: random.Random, all_pass: bool) -> dict:
    tests = []
    if not all_pass and rng.random() < 0.12:
        kind = rng.choice(("SyntaxError", "IndentationError", "NameError"))
        return {"task": task.id, "code": task.starter_code, "ok": False, "error_type": kind,
                "error": f"{kind}: demo", "tests": [], "passed": 0, "total": len(task.tests), "ms": 40}
    fail_from = len(task.tests) if all_pass else rng.randrange(0, len(task.tests))
    for i, t in enumerate(task.tests):
        passed = all_pass or (i < fail_from and rng.random() < 0.7)
        kind = None if passed else rng.choice(ERRORS)
        tests.append({"name": t.name, "passed": passed, "error_type": kind,
                      "error": None if passed else f"{kind}: demo"})
    if not all_pass and all(t["passed"] for t in tests):
        tests[-1] = {**tests[-1], "passed": False, "error_type": "AssertionError", "error": "demo"}
    passed = sum(1 for t in tests if t["passed"])
    return {"task": task.id, "code": task.starter_code, "ok": True, "tests": tests,
            "passed": passed, "total": len(task.tests), "ms": rng.randint(30, 400)}


def _demo_students(db: Session, password_hash: str) -> list[tuple[User, bool]]:
    """Find-or-create the demo students, in `NAMES` order, with an is-new flag."""
    out: list[tuple[User, bool]] = []
    for idx, name in enumerate(NAMES, 1):
        email = f"student{idx:02d}@{STUDENT_EMAIL_DOMAIN}"
        student = db.scalar(select(User).where(User.email == email))
        if student is None:
            student = User(email=email, name=name, role="student", password_hash=password_hash)
            db.add(student)
            db.flush()
            out.append((student, True))
        else:
            out.append((student, False))
    return out


def seed_demo_class(
    db: Session,
    seed: int = 2026,
    now: datetime | None = None,
    password: str | None = None,
    force: bool = False,
) -> int:
    st.ensure_course(db)
    now = now or utcnow()
    rng = random.Random(seed)
    password_hash = hash_password(password or get_settings().demo_password)
    teacher = st.teacher(db)
    if teacher is None:
        teacher = User(email=TEACHER_EMAIL, name=TEACHER_NAME, role="teacher",
                       password_hash=password_hash)
        db.add(teacher)
        db.flush()
    elif not teacher.password_hash:
        teacher.password_hash = password_hash
        db.flush()

    students = _demo_students(db, password_hash)
    if not force and not any(is_new for _, is_new in students):
        return 0

    created = 0
    for idx, (student, is_new) in enumerate(students, 1):
        if not (is_new or force):
            continue
        created += 1
        skill = rng.random()
        target = min(len(COURSE), int(skill * 9))
        if idx in (5, 17):
            continue
        span = (target + 1) * rng.uniform(1.2, 2.6) + rng.uniform(0, 2)
        if idx in (6, 13):
            span += INACTIVE_GAP_DAYS
        day = now - timedelta(days=span)
        for task in COURSE[: target + 1]:
            day += timedelta(days=rng.uniform(0.6, 2.2), minutes=rng.randint(10, 90))
            if day > now:
                day = now - timedelta(minutes=rng.randint(5, 60))
            t = day
            _add(db, student.id, st.START, t, task=task.id)
            hints = rng.choice((0, 0, 1, 1, 2, 3)) if skill < 0.8 else rng.choice((0, 0, 1))
            for _ in range(hints):
                t += timedelta(minutes=rng.randint(1, 6))
                _add(db, student.id, st.HINT, t, task=task.id)
            if rng.random() < 0.15:
                t += timedelta(minutes=2)
                _add(db, student.id, st.ANSWER_REQUEST, t, task=task.id)
            fails = rng.randint(0, 4 if skill < 0.5 else 2)
            for _ in range(fails):
                t += timedelta(minutes=rng.randint(1, 8))
                _add(db, student.id, st.RUN, t, **_run_payload(task, rng, False))
            finished = task.step <= target
            if finished:
                t += timedelta(minutes=rng.randint(1, 10))
                _add(db, student.id, st.RUN, t, **_run_payload(task, rng, True))
                _add(db, student.id, st.COMPLETED, t, task=task.id)
                if rng.random() < 0.35:
                    _add(db, student.id, st.WHY, t + timedelta(minutes=2), task=task.id)
            elif idx in (3, 11, 20):
                for _ in range(3):
                    t += timedelta(minutes=rng.randint(1, 4))
                    _add(db, student.id, st.RUN, t, **_run_payload(task, rng, False))
            for mid in task.material_ids[:1]:
                if rng.random() < 0.5:
                    _add(db, student.id, st.MATERIAL, t - timedelta(minutes=30), material=mid)
            day = t
        if idx in (2, 9, 14, 22):
            task_id, body = QUESTIONS[idx % len(QUESTIONS)]
            _add(db, student.id, st.QUESTION, now - timedelta(hours=idx), task=task_id, body=body)

    _add(db, teacher.id, st.DEADLINE, now - timedelta(days=3), task="dictionaries",
         due=(now + timedelta(days=4)).strftime("%Y-%m-%d"))
    _add(db, teacher.id, st.ANNOUNCE, now - timedelta(days=1),
         body="Welcome to week 4! Finish “Dictionaries in Python” before Friday.")
    db.commit()
    return created
