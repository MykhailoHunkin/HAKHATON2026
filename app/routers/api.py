from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.llm.factory import get_provider
from app.models import (
    ChatSession,
    LearnerProfile,
    Message,
    ProfileEvidence,
    ProfileVersion,
    TeacherFeedback,
    User,
)
from app.schemas import (
    FeedbackIn,
    FeedbackOut,
    MessageOut,
    ProfileOut,
    ProfileVersionOut,
    SessionCreate,
    SessionOut,
    StudentMessageIn,
    TutorTurnOut,
    VersionOut,
)
from app.services.profile import ProfileService
from app.services.tutor import TutorService

router = APIRouter()


@router.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok"}


@router.get("/version", response_model=VersionOut, tags=["meta"])
def version(settings: Settings = Depends(get_settings)) -> VersionOut:
    from app.core.version import current_sha

    return VersionOut(
        sha=current_sha(),
        app_env=settings.app_env,
        llm_provider=settings.llm_provider,
        llm_model=settings.llm_model,
        llm_configured=settings.llm_ready,
    )


@router.post("/sessions", response_model=SessionOut, status_code=201, tags=["chat"])
def create_session(payload: SessionCreate, db: Session = Depends(get_db)) -> ChatSession:
    student = db.get(User, payload.student_id)
    if student is None:
        raise HTTPException(404, "student not found")
    session = ChatSession(
        student_id=payload.student_id,
        assignment_id=payload.assignment_id,
        title=payload.title or "New conversation",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/sessions/{session_id}/messages", response_model=list[MessageOut], tags=["chat"])
def list_messages(session_id: int, db: Session = Depends(get_db)) -> list[Message]:
    session = db.get(ChatSession, session_id)
    if session is None:
        raise HTTPException(404, "session not found")
    return list(session.messages)


@router.post(
    "/sessions/{session_id}/messages", response_model=TutorTurnOut, tags=["chat"]
)
def post_message(
    session_id: int,
    payload: StudentMessageIn,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TutorTurnOut:
    session = db.get(ChatSession, session_id)
    if session is None:
        raise HTTPException(404, "session not found")
    service = TutorService(db, get_provider(settings), settings)
    result = service.respond(session, payload.content)
    if session.title == "New conversation":
        session.title = payload.content.strip()[:60]
        db.commit()
    return TutorTurnOut(
        student_message=MessageOut.model_validate(result.student_message),
        assistant_message=MessageOut.model_validate(result.assistant_message),
        blocked_attempts=result.blocked_attempts,
        hint_level=result.hint_level,
    )


@router.post(
    "/students/{student_id}/profile", response_model=ProfileOut, tags=["profile"]
)
def rebuild_profile(
    student_id: int,
    force: bool = Query(False),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> LearnerProfile:
    service = ProfileService(db, get_provider(settings), settings)
    result = service.build(student_id, force=force)
    if result is None:
        raise HTTPException(409, "not enough messages to build a profile")
    return result.profile


@router.get("/students/{student_id}/profile", response_model=ProfileOut, tags=["profile"])
def get_profile(student_id: int, db: Session = Depends(get_db)) -> LearnerProfile:
    profile = db.scalar(
        select(LearnerProfile).where(LearnerProfile.student_id == student_id)
    )
    if profile is None:
        raise HTTPException(404, "profile not built yet")
    return profile


@router.get(
    "/students/{student_id}/profile/versions",
    response_model=list[ProfileVersionOut],
    tags=["profile"],
)
def profile_versions(student_id: int, db: Session = Depends(get_db)) -> list[dict]:
    versions = db.scalars(
        select(ProfileVersion)
        .where(ProfileVersion.student_id == student_id)
        .order_by(ProfileVersion.version)
    ).all()
    evidence_by_version: dict[int, list[dict]] = {}
    if versions:
        rows = db.scalars(
            select(ProfileEvidence).where(
                ProfileEvidence.profile_version_id.in_([v.id for v in versions])
            )
        ).all()
        for row in rows:
            evidence_by_version.setdefault(row.profile_version_id, []).append(
                {
                    "message_id": row.message_id,
                    "signal": row.signal,
                    "note": row.note or "",
                }
            )
    return [
        {
            "student_id": v.student_id,
            "version": v.version,
            "source_message_count": v.source_message_count,
            "created_at": v.created_at,
            "evidence": evidence_by_version.get(v.id, []),
            **(v.snapshot or {}),
        }
        for v in versions
    ]


@router.post("/feedback", response_model=FeedbackOut, status_code=201, tags=["feedback"])
def create_feedback(payload: FeedbackIn, db: Session = Depends(get_db)) -> TeacherFeedback:
    feedback = TeacherFeedback(**payload.model_dump())
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback


@router.get("/feedback", response_model=list[FeedbackOut], tags=["feedback"])
def list_feedback(
    student_id: int | None = None, db: Session = Depends(get_db)
) -> list[TeacherFeedback]:
    stmt = select(TeacherFeedback).order_by(TeacherFeedback.id.desc())
    if student_id is not None:
        stmt = stmt.where(TeacherFeedback.student_id == student_id)
    return list(db.scalars(stmt.limit(200)))


@router.get("/dashboard/stats", tags=["dashboard"])
def dashboard_stats(db: Session = Depends(get_db)) -> dict:
    students = db.scalar(select(func.count()).select_from(User).where(User.role == "student"))
    sessions = db.scalar(select(func.count()).select_from(ChatSession))
    messages = db.scalar(select(func.count()).select_from(Message))
    blocked = db.scalar(
        select(func.count()).select_from(Message).where(Message.guard_verdict != "ok")
    )
    return {
        "students": students or 0,
        "sessions": sessions or 0,
        "messages": messages or 0,
        "blocked": blocked or 0,
        "blocked_ratio": round((blocked or 0) / messages, 3) if messages else 0.0,
    }
