from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ChatSession,
    LearnerProfile,
    Message,
    ProfileEvidence,
    ProfileVersion,
    TeacherFeedback,
    User,
)


def list_students(db: Session) -> list[User]:
    return list(db.scalars(select(User).where(User.role == "student").order_by(User.name)))


def profile_cards(db: Session) -> list[dict]:
    profiles = db.scalars(
        select(LearnerProfile).order_by(LearnerProfile.updated_at.desc())
    ).all()
    students = {u.id: u for u in db.scalars(select(User)).all()}
    return [
        {
            "profile": profile,
            "student": students.get(profile.student_id),
            "autonomy_pct": round((profile.autonomy or 0) * 100),
        }
        for profile in profiles
    ]


def latest_evidence(db: Session, student_id: int) -> list[dict]:
    version = db.scalar(
        select(ProfileVersion)
        .where(ProfileVersion.student_id == student_id)
        .order_by(ProfileVersion.version.desc())
    )
    if version is None:
        return []
    rows = db.execute(
        select(ProfileEvidence, Message)
        .join(Message, Message.id == ProfileEvidence.message_id)
        .where(ProfileEvidence.profile_version_id == version.id)
    ).all()
    return [{"signal": ev.signal, "note": ev.note, "message": msg} for ev, msg in rows]


def student_overview(db: Session, student_id: int) -> dict:
    student = db.get(User, student_id)
    profile = db.scalar(
        select(LearnerProfile).where(LearnerProfile.student_id == student_id)
    )
    sessions = list(
        db.scalars(
            select(ChatSession)
            .where(ChatSession.student_id == student_id)
            .order_by(ChatSession.started_at.desc())
        )
    )
    session_ids = [s.id for s in sessions]
    messages = (
        list(
            db.scalars(
                select(Message)
                .where(Message.session_id.in_(session_ids))
                .order_by(Message.id)
            )
        )
        if session_ids
        else []
    )
    blocked = sum(1 for m in messages if m.guard_verdict and m.guard_verdict != "ok")
    feedback = list(
        db.scalars(
            select(TeacherFeedback)
            .where(TeacherFeedback.student_id == student_id)
            .order_by(TeacherFeedback.id.desc())
            .limit(20)
        )
    )
    return {
        "student": student,
        "profile": profile,
        "sessions": sessions,
        "messages": messages,
        "blocked": blocked,
        "blocked_ratio": round(blocked / len(messages), 3) if messages else 0.0,
        "feedback": feedback,
        "evidence": latest_evidence(db, student_id),
    }
