"""Binas OS persistence on top of the existing schema (no migration).

Course tasks are `assignments` rows; each student+task chat is a `chat_sessions` row titled
`tukey:<task_id>`; learning activity is an append-only stream of `audit_log` rows whose action
starts with `tk.` (actor_id = the user, payload = event data). Progress is derived from that
stream by `app.services.tukey_progress`.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Assignment, AuditLog, ChatSession, Course, User
from app.tutoring.course import COURSE, Task, task_by_id, task_from_dict

COURSE_TITLE = "Binas OS: Python"
LEGACY_COURSE_TITLES = ("Tukey Tutor: Python",)
# Kept as `tukey:` on purpose: it is the lookup key stored in `assignments.learning_objectives`
# and in `chat_sessions.title`, and it is never rendered. Renaming it would orphan every row
# written before the rebrand, for no user-visible gain.
SESSION_PREFIX = "tukey:"
EVENT_PREFIX = "tk."

START = "tk.start"
CODE = "tk.code"
RUN = "tk.run"
HINT = "tk.hint"
ANSWER_REQUEST = "tk.answer_request"
COMPLETED = "tk.completed"
WHY = "tk.why"
MATERIAL = "tk.material"
PRACTICE = "tk.practice"
QUESTION = "tk.question"
REPLY = "tk.reply"
DEADLINE = "tk.deadline"
ANNOUNCE = "tk.announce"
INSIGHT = "tk.insight"
SUMMARY = "tk.summary"
PROMPT_ATTACK = "tk.prompt_attack"


def ensure_course(db: Session) -> dict[str, Assignment]:
    course = db.scalar(select(Course).where(Course.title == COURSE_TITLE))
    if course is None:
        # Rebrand without a migration: adopt the pre-rename row instead of creating a duplicate
        # course, which would orphan every assignment and every linked chat session.
        course = db.scalar(select(Course).where(Course.title.in_(LEGACY_COURSE_TITLES)))
        if course is not None:
            course.title = COURSE_TITLE
            db.flush()
    if course is None:
        course = Course(title=COURSE_TITLE, description="Eight Python tasks with tests and hints.")
        db.add(course)
        db.flush()
    existing = {
        (a.learning_objectives or [""])[0]: a
        for a in db.scalars(select(Assignment).where(Assignment.course_id == course.id))
    }
    out: dict[str, Assignment] = {}
    for task in COURSE:
        key = f"{SESSION_PREFIX}{task.id}"
        row = existing.get(key)
        if row is None:
            row = Assignment(
                course_id=course.id,
                title=task.title,
                statement=f"{task.goal}\n" + "\n".join(f"- {r}" for r in task.requirements),
                learning_objectives=[key],
            )
            db.add(row)
        out[task.id] = row
    db.commit()
    return out


def record(db: Session, actor_id: int, action: str, commit: bool = True, **payload) -> AuditLog:
    row = AuditLog(actor_id=actor_id, action=action, payload=payload)
    db.add(row)
    if commit:
        db.commit()
    else:
        db.flush()
    return row


def events(db: Session, actor_id: int | None = None, actions: tuple[str, ...] = ()) -> list[AuditLog]:
    query = select(AuditLog).where(AuditLog.action.like(f"{EVENT_PREFIX}%"))
    if actor_id is not None:
        query = query.where(AuditLog.actor_id == actor_id)
    if actions:
        query = query.where(AuditLog.action.in_(actions))
    return list(db.scalars(query.order_by(AuditLog.id)))


def students(db: Session) -> list[User]:
    return list(db.scalars(select(User).where(User.role == "student").order_by(User.name)))


def teacher(db: Session) -> User | None:
    return db.scalar(select(User).where(User.role == "teacher").order_by(User.id))


def generated_tasks(db: Session, student_id: int) -> list[Task]:
    return [
        task_from_dict(row.payload["data"], generated=True)
        for row in events(db, student_id, (PRACTICE,))
        if isinstance(row.payload, dict) and isinstance(row.payload.get("data"), dict)
    ]


def resolve_task(db: Session, student_id: int, task_id: str) -> Task | None:
    task = task_by_id(task_id)
    if task is not None:
        return task
    return next((t for t in generated_tasks(db, student_id) if t.id == task_id), None)


def chat_session(db: Session, student_id: int, task: Task, create: bool = True) -> ChatSession | None:
    title = f"{SESSION_PREFIX}{task.id}"
    session = db.scalar(
        select(ChatSession)
        .where(
            ChatSession.student_id == student_id,
            ChatSession.title == title,
            ChatSession.status == "active",
        )
        .order_by(ChatSession.id.desc())
    )
    if session is None and create:
        assignment = None if task.generated else ensure_course(db).get(task.id)
        session = ChatSession(
            student_id=student_id,
            title=title,
            assignment_id=assignment.id if assignment else None,
        )
        db.add(session)
        db.commit()
        db.refresh(session)
    return session


def deadlines(db: Session) -> dict[str, str]:
    out: dict[str, str] = {}
    for row in events(db, actions=(DEADLINE,)):
        task_id = row.payload.get("task")
        if row.payload.get("due"):
            out[task_id] = row.payload["due"]
        else:
            out.pop(task_id, None)
    return out


def announcements(db: Session, limit: int = 5) -> list[dict]:
    rows = events(db, actions=(ANNOUNCE,))[-limit:]
    return [
        {"id": r.id, "body": r.payload.get("body", ""), "at": r.created_at}
        for r in reversed(rows)
    ]


def questions(db: Session, student_id: int | None = None) -> list[dict]:
    replies: dict[int, AuditLog] = {}
    for row in events(db, actions=(REPLY,)):
        replies[int(row.payload.get("question_id", 0))] = row
    names = {u.id: u.name for u in db.scalars(select(User))}
    out = []
    for row in events(db, student_id, (QUESTION,)):
        reply = replies.get(row.id)
        out.append(
            {
                "id": row.id,
                "student_id": row.actor_id,
                "student": names.get(row.actor_id, "?"),
                "task": row.payload.get("task"),
                "body": row.payload.get("body", ""),
                "at": row.created_at,
                "reply": reply.payload.get("body") if reply else None,
                "replied_at": reply.created_at if reply else None,
            }
        )
    return list(reversed(out))


def latest_payload(db: Session, actor_id: int, action: str) -> tuple[dict, datetime] | None:
    rows = events(db, actor_id, (action,))
    if not rows:
        return None
    return rows[-1].payload or {}, rows[-1].created_at
