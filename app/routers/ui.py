from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core import labels
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.llm.factory import get_provider
from app.models import ChatSession, TeacherFeedback, User
from app.services import dashboard
from app.services.profile import ProfileService
from app.services.tutor import TutorService

router = APIRouter(include_in_schema=False)

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.globals["labels"] = labels
templates.env.filters["plural"] = labels.plural_en


def _student_or_404(db: Session, student_id: int) -> User:
    student = db.get(User, student_id)
    if student is None:
        raise HTTPException(404, "student not found")
    return student


@router.get("/classic", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    students = dashboard.list_students(db)
    cards = dashboard.profile_cards(db)
    return templates.TemplateResponse(
        request,
        "index.html",
        {"students": students, "cards": cards, "active": "dashboard"},
    )


@router.get("/students/{student_id}", response_class=HTMLResponse)
def student_page(request: Request, student_id: int, db: Session = Depends(get_db)):
    overview = dashboard.student_overview(db, student_id)
    if overview["student"] is None:
        raise HTTPException(404, "student not found")
    return templates.TemplateResponse(
        request,
        "student.html",
        {**overview, "active": "dashboard"},
    )


@router.post("/students/{student_id}/rebuild-profile")
def rebuild_profile(
    student_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    _student_or_404(db, student_id)
    service = ProfileService(db, get_provider(settings), settings)
    service.build(student_id, force=True)
    return RedirectResponse(f"/students/{student_id}", status_code=303)


@router.post("/students/{student_id}/feedback")
def add_feedback(
    student_id: int,
    body: str = Form(...),
    kind: str = Form("note"),
    session_id: int | None = Form(None),
    db: Session = Depends(get_db),
):
    _student_or_404(db, student_id)
    teacher = db.query(User).filter(User.role == "teacher").first()
    db.add(
        TeacherFeedback(
            teacher_id=teacher.id if teacher else 0,
            student_id=student_id,
            session_id=session_id,
            kind=kind,
            body=body,
        )
    )
    db.commit()
    return RedirectResponse(f"/students/{student_id}", status_code=303)


@router.get("/chat/{student_id}", response_class=HTMLResponse)
def chat_page(request: Request, student_id: int, session_id: int | None = None,
              db: Session = Depends(get_db)):
    student = _student_or_404(db, student_id)
    if session_id is not None:
        session = db.get(ChatSession, session_id)
    else:
        session = db.query(ChatSession).filter(
            ChatSession.student_id == student_id, ChatSession.status == "active"
        ).order_by(ChatSession.id.desc()).first()
    return templates.TemplateResponse(
        request,
        "chat.html",
        {
            "student": student,
            "session": session,
            "messages": list(session.messages) if session else [],
            "active": "chat",
        },
    )


@router.post("/chat/{student_id}/new")
def new_chat(student_id: int, db: Session = Depends(get_db)):
    student = _student_or_404(db, student_id)
    session = ChatSession(student_id=student.id, title="New conversation")
    db.add(session)
    db.commit()
    db.refresh(session)
    return RedirectResponse(f"/chat/{student_id}?session_id={session.id}", status_code=303)


@router.post("/chat/{student_id}/send", response_class=HTMLResponse)
def send_message(
    request: Request,
    student_id: int,
    content: str = Form(...),
    session_id: int | None = Form(None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    student = _student_or_404(db, student_id)
    session = db.get(ChatSession, session_id) if session_id else None
    if session is None:
        session = ChatSession(student_id=student.id, title=content[:60] or "New conversation")
        db.add(session)
        db.commit()
        db.refresh(session)

    service = TutorService(db, get_provider(settings), settings)
    result = service.respond(session, content)
    return templates.TemplateResponse(
        request,
        "partials/turn.html",
        {
            "student": student,
            "session": session,
            "turn": result,
            "active": "chat",
        },
    )


@router.post("/chat/{student_id}/reset")
def reset_chat(request: Request, student_id: int, session_id: int = Form(...),
               db: Session = Depends(get_db)):
    session = db.get(ChatSession, session_id)
    if session:
        session.status = "closed"
        db.add(session)
        db.commit()
    return RedirectResponse(f"/chat/{student_id}", status_code=303)
