"""Deterministic demo class for Tukey Tutor: 24 students with 30 days of learning activity."""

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
    "Ana Novak", "Ben Carter", "Chloe Kim", "Daniel Hruska", "Ella Moreau", "Felix Braun",
    "Grace Lee", "Hugo Silva", "Iris Kovac", "Jonas Berg", "Kira Ivanova", "Leo Rossi",
    "Maya Patel", "Noah Fischer", "Olivia Horvat", "Peter Varga", "Quinn Murphy", "Rosa Diaz",
    "Sam Taylor", "Tara Nowak", "Umar Khan", "Vera Petrova", "Will Turner", "Zoe Martin",
)
QUESTIONS = (
    ("loops", "Why does range(1, n) skip the last number?"),
    ("lists", "Is sorted() slower than sort()?"),
    ("files", "Do I have to close the file if I use with?"),
    ("dictionaries", "What is the difference between d[key] and d.get(key)?"),
)
INACTIVE_GAP_DAYS = 9
ERRORS = ("AssertionError", "AssertionError", "AssertionError", "TypeError", "NameError", "IndexError", "Timeout")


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


def seed_demo_class(
    db: Session,
    seed: int = 2026,
    now: datetime | None = None,
    password: str | None = None,
) -> int:
    if db.scalar(select(User).where(User.email == "student01@tukey.demo")):
        return 0
    st.ensure_course(db)
    now = now or utcnow()
    rng = random.Random(seed)
    password_hash = hash_password(password or get_settings().demo_password)
    teacher = st.teacher(db)
    if teacher is None:
        teacher = User(email="teacher@tukey.demo", name="Ms. Rivera", role="teacher",
                       password_hash=password_hash)
        db.add(teacher)
        db.flush()
    elif not teacher.password_hash:
        teacher.password_hash = password_hash
        db.flush()

    created = 0
    for idx, name in enumerate(NAMES, 1):
        student = User(email=f"student{idx:02d}@tukey.demo", name=name, role="student",
                       password_hash=password_hash)
        db.add(student)
        db.flush()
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
