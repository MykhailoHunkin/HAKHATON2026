"""Binas OS pages: student (/learn/...) and teacher (/teach/...) views, HTMX partials."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Body, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core import charts
from app.core.auth import hash_password, verify_password
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.markdown import render as render_md
from app.llm.base import LLMProvider
from app.llm.factory import get_provider
from app.models import ChatSession, MessageEvent, User, utcnow
from app.services import tukey_store as st
from app.services.tukey import ACTION_LABELS, TukeyService, record_run
from app.services.tukey_class import ClassView
from app.services.tukey_demo import seed_demo_class
from app.services.tutor import TutorService
from app.tutoring.course import (
    ACHIEVEMENTS,
    COURSE,
    LESSONS,
    MAX_HINTS,
    TOPICS,
    all_tasks,
    classify_error,
    material_by_id,
    materials_for,
)
from app.tutoring.lab_data import LAB_STUBS

router = APIRouter(include_in_schema=False)

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.filters["md"] = render_md
templates.env.globals.update(
    charts=charts,
    max_hints=MAX_HINTS,
    classify_error=classify_error,
    material_by_id=material_by_id,
    action_labels=ACTION_LABELS,
    achievements=ACHIEVEMENTS,
)

TABS = ("chat", "description", "hints", "tests", "resources", "solution")
TASK_FILTERS = ("active", "completed", "drafts")


def tutor_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    return get_provider(settings)


def ago(value: datetime | None) -> str:
    if value is None:
        return "never"
    seconds = int((utcnow() - value).total_seconds())
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60} min ago"
    if seconds < 86400:
        return f"{seconds // 3600} h ago"
    return f"{seconds // 86400} d ago"


templates.env.filters["ago"] = ago


def _student(db: Session, student_id: int) -> User:
    user = db.get(User, student_id)
    if user is None or user.role != "student":
        raise HTTPException(404, "student not found")
    return user


def _render(request: Request, name: str, ctx: dict, settings: Settings | None = None) -> HTMLResponse:
    settings = settings or get_settings()
    base = {
        "llm_live": settings.llm_ready,
        "llm_model": settings.llm_model if settings.llm_ready else None,
        "pyodide_url": settings.pyodide_url,
    }
    return templates.TemplateResponse(request, name, {**base, **ctx})


def _student_ctx(db: Session, service: TukeyService, student: User, active: str) -> dict:
    progress = service.progress(student.id)
    return {
        "role": "student",
        "student": student,
        "progress": progress,
        "active": active,
        "announcements": st.announcements(db, 3),
        "deadlines": st.deadlines(db),
    }


def _demo_ctx(db: Session, settings: Settings) -> dict:
    """Demo affordances for the welcome page (seeded accounts or the seed button)."""
    students = st.students(db)
    teacher = st.teacher(db)
    show_creds = (
        teacher is not None
        and bool(students)
        and settings.app_env in {"local", "test"}
    )
    return {
        "students": students,
        "demo_available": not students,
        "classic_enabled": settings.app_env in {"local", "test"},
        "demo_credentials": (
            {
                "teacher_email": teacher.email,
                "student_email": students[0].email,
                "password": settings.demo_password,
            }
            if show_creds
            else None
        ),
    }


@router.get("/", response_class=HTMLResponse)
def welcome(request: Request, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    st.ensure_course(db)
    if request.session.get("user_id"):
        user = db.get(User, request.session["user_id"])
        if user and user.role == "teacher":
            return RedirectResponse("/teach", status_code=303)
        if user and user.role == "student":
            return RedirectResponse(f"/learn/{user.id}", status_code=303)
    return _render(
        request,
        "tk_welcome.html",
        {
            "error": None,
            "selected_role": "",
            "teacher_invite_required": bool(settings.teacher_invite_code),
            **_demo_ctx(db, settings),
        },
        settings,
    )


@router.post("/demo/seed")
def demo_seed(db: Session = Depends(get_db)):
    seed_demo_class(db)
    return RedirectResponse("/", status_code=303)


@router.post("/auth/login")
def login(
    request: Request,
    role: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    role = role.strip().lower()
    email = email.strip().lower()
    error = None
    user = db.query(User).filter(User.email == email, User.role == role).first()
    if role not in {"student", "teacher"}:
        error = "Choose a role to sign in."
    elif user is None:
        error = "No account found with that email."
    elif len(password) < 6:
        error = "Password must contain at least 6 characters."
    elif not user.password_hash:
        # Раньше здесь пароль из формы записывался как новый — это позволяло
        # войти в любой неактивированный аккаунт чужим паролем.
        error = "This account is not activated yet. Register or set a password first."
    elif not verify_password(password, user.password_hash):
        error = "Wrong email or password."
    else:
        request.session.clear()
        request.session["user_id"] = user.id
        request.session["role"] = user.role
        return RedirectResponse("/teach" if role == "teacher" else f"/learn/{user.id}", status_code=303)

    return _render(
        request,
        "tk_welcome.html",
        {
            "error": error,
            "selected_role": role,
            "email": email,
            "teacher_invite_required": bool(settings.teacher_invite_code),
            **_demo_ctx(db, settings),
        },
        settings,
    )


@router.post("/auth/register")
def register(
    request: Request,
    role: str = Form(...),
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    password_confirmation: str = Form(...),
    invite_code: str = Form(""),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    role = role.strip().lower()
    name = name.strip()
    email = email.strip().lower()
    invite_code = invite_code.strip()
    error = None
    if role not in {"student", "teacher"}:
        error = "Choose a role to continue."
    elif not name:
        error = "Enter your name."
    elif db.query(User).filter(User.email == email).first() is not None:
        error = "An account with this email already exists."
    elif len(password) < 6:
        error = "Password must contain at least 6 characters."
    elif password != password_confirmation:
        error = "Passwords do not match."
    elif role == "teacher" and settings.teacher_invite_code and invite_code != settings.teacher_invite_code:
        # Регистрация учителя открывает весь класс, поэтому без кода её нельзя.
        error = "Teacher invite code is incorrect."
    else:
        user = User(name=name, email=email, role=role, password_hash=hash_password(password))
        db.add(user)
        db.commit()
        db.refresh(user)
        request.session.clear()
        request.session["user_id"] = user.id
        request.session["role"] = user.role
        return RedirectResponse("/teach" if role == "teacher" else f"/learn/{user.id}", status_code=303)

    return _render(
        request,
        "tk_welcome.html",
        {
            "error": error,
            "selected_role": role,
            "auth_mode": "register",
            "name": name,
            "email": email,
            "teacher_invite_required": bool(settings.teacher_invite_code),
        },
        settings,
    )


@router.post("/auth/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)


@router.get("/learn/{student_id}", response_class=HTMLResponse)
def student_home(request: Request, student_id: int, db: Session = Depends(get_db),
                 settings: Settings = Depends(get_settings), provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    ctx = _student_ctx(db, TukeyService(db, provider, settings), student, "home")
    sessions = _student_chat_sessions(db, student.id)
    session = _student_chat_session(db, student.id, request.query_params.get("session_id"))
    return _render(request, "tk_chat.html", {**ctx, "sessions": sessions, "session": session}, settings)


def _student_chat_sessions(db: Session, student_id: int) -> list[ChatSession]:
    return list(
        db.query(ChatSession)
        .filter(ChatSession.student_id == student_id, ChatSession.assignment_id.is_(None))
        .order_by(ChatSession.started_at.desc(), ChatSession.id.desc())
        .all()
    )


def _student_chat_session(db: Session, student_id: int, session_id: str | None) -> ChatSession | None:
    if not session_id or not session_id.isdigit():
        return None
    session = db.get(ChatSession, int(session_id))
    if session is None or session.student_id != student_id or session.assignment_id is not None:
        raise HTTPException(404, "chat not found")
    return session


@router.post("/learn/{student_id}/chat/new")
def student_new_chat(student_id: int, db: Session = Depends(get_db)):
    student = _student(db, student_id)
    session = ChatSession(student_id=student.id, title="New conversation")
    db.add(session)
    db.commit()
    db.refresh(session)
    return RedirectResponse(f"/learn/{student.id}?session_id={session.id}", status_code=303)


@router.post("/learn/{student_id}/chat/send", response_class=HTMLResponse)
def student_chat_send(
    request: Request,
    student_id: int,
    content: str = Form(...),
    session_id: int | None = Form(None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    provider: LLMProvider = Depends(tutor_provider),
):
    student = _student(db, student_id)
    content = content.strip()
    if not content:
        raise HTTPException(422, "empty message")
    session = _student_chat_session(db, student.id, str(session_id) if session_id else None)
    if session is None:
        session = ChatSession(student_id=student.id, title=content[:60])
        db.add(session)
        db.commit()
        db.refresh(session)
    elif session.title == "New conversation":
        session.title = content[:60]
        db.commit()

    result = TutorService(db, provider, settings).respond(session, content)
    return templates.TemplateResponse(request, "partials/tk_chat_turn.html", {"turn": result})


@router.get("/learn/{student_id}/tasks", response_class=HTMLResponse)
def student_tasks(request: Request, student_id: int, filter: str = "active", q: str = "",
                  db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
                  provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    ctx = _student_ctx(db, TukeyService(db, provider, settings), student, "tasks")
    filter = filter if filter in TASK_FILTERS else "active"
    states = list(ctx["progress"].tasks.values())
    groups = {
        "active": [s for s in states if s.status in {"active", "new"}],
        "completed": [s for s in states if s.status == "completed"],
        "drafts": [s for s in states if s.status == "draft"],
    }
    needle = q.strip().lower()
    shown = [
        s for s in groups[filter]
        if not needle or needle in s.task.title.lower() or needle in s.task.topic.lower()
    ]
    shown.sort(key=lambda s: (s.task.step or 99, s.task.title))
    counts = {k: len(v) for k, v in groups.items()}
    return _render(request, "tk_tasks.html", {**ctx, "items": shown, "filter": filter, "q": q, "counts": counts}, settings)


def _task_or_404(db: Session, student_id: int, task_id: str):
    task = st.resolve_task(db, student_id, task_id)
    if task is None:
        raise HTTPException(404, "task not found")
    return task


def _chat_items(db: Session, session) -> list[dict]:
    if session is None:
        return []
    ids = [m.id for m in session.messages if m.role == "assistant"]
    attachments: dict[int, dict] = {}
    if ids:
        for ev in db.query(MessageEvent).filter(
            MessageEvent.message_id.in_(ids), MessageEvent.event_type == "tukey_action"
        ):
            if ev.detail and ev.detail.get("attachment"):
                attachments[ev.message_id] = ev.detail["attachment"]
    return [{"message": m, "attachment": attachments.get(m.id)} for m in session.messages]


@router.get("/learn/{student_id}/tasks/{task_id}", response_class=HTMLResponse)
def task_page(request: Request, student_id: int, task_id: str, tab: str = "chat",
              db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
              provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    task = _task_or_404(db, student_id, task_id)
    service = TukeyService(db, provider, settings)
    session = st.chat_session(db, student.id, task, create=False)
    if session is None or not session.messages:
        service.turn(student, task, action="greet")
        session = st.chat_session(db, student.id, task, create=False)
    ctx = _student_ctx(db, service, student, "tasks")
    state = ctx["progress"].tasks[task.id]
    return _render(request, "tk_task.html", {
        **ctx,
        "task": task,
        "base": f"/learn/{student.id}/tasks/{task.id}",
        "state": state,
        "tab": tab if tab in TABS else "chat",
        "tabs": TABS,
        "chat": _chat_items(db, session),
        "lessons": materials_for(task),
        "deadline": ctx["deadlines"].get(task.id),
        "questions": [x for x in st.questions(db, student.id) if x["task"] == task.id],
        "stubs": LAB_STUBS if task.lab else {},
    }, settings)


def _turn_response(request: Request, db: Session, service: TukeyService, student: User, task, turn) -> HTMLResponse:
    state = service.progress(student.id).tasks[task.id]
    return templates.TemplateResponse(request, "partials/tk_turn.html", {
        "student": student, "task": task, "state": state, "turn": turn, "oob": True,
    })


@router.post("/learn/{student_id}/tasks/{task_id}/chat", response_class=HTMLResponse)
def task_chat(request: Request, student_id: int, task_id: str,
              action: str = Form("message"), text: str = Form(""), code: str | None = Form(None),
              idle: bool = Form(False), db: Session = Depends(get_db),
              settings: Settings = Depends(get_settings), provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    task = _task_or_404(db, student_id, task_id)
    if action == "message" and not text.strip():
        raise HTTPException(422, "empty message")
    service = TukeyService(db, provider, settings)
    turn = service.turn(student, task, action=action, text=text, code=code, idle=idle)
    return _turn_response(request, db, service, student, task, turn)


@router.post("/learn/{student_id}/tasks/{task_id}/code")
def task_code(student_id: int, task_id: str, code: str = Form(...), db: Session = Depends(get_db)):
    student = _student(db, student_id)
    task = _task_or_404(db, student_id, task_id)
    st.record(db, student.id, st.CODE, task=task.id, code=code[:6000])
    return {"saved": True}


@router.post("/learn/{student_id}/tasks/{task_id}/runs", response_class=HTMLResponse)
def task_run(request: Request, student_id: int, task_id: str, payload: dict = Body(...),
             db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
             provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    task = _task_or_404(db, student_id, task_id)
    result = record_run(db, student, task, payload)
    state = TukeyService(db, provider, settings).progress(student.id).tasks[task.id]
    return templates.TemplateResponse(request, "partials/tk_tests.html", {
        "student": student, "task": task, "state": state, "result": result, "oob": True,
    })


@router.post("/learn/{student_id}/tasks/{task_id}/question")
def task_question(student_id: int, task_id: str, body: str = Form(...), db: Session = Depends(get_db)):
    student = _student(db, student_id)
    task = _task_or_404(db, student_id, task_id)
    if body.strip():
        st.record(db, student.id, st.QUESTION, task=task.id, body=body.strip()[:1000])
    return RedirectResponse(f"/learn/{student.id}/tasks/{task.id}?tab=resources", status_code=303)


@router.post("/learn/{student_id}/practice")
def create_practice(student_id: int, task_id: str = Form(""), db: Session = Depends(get_db),
                    settings: Settings = Depends(get_settings), provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    base = st.resolve_task(db, student.id, task_id) if task_id else None
    task, _mode = TukeyService(db, provider, settings).create_practice(student, base)
    return RedirectResponse(f"/learn/{student.id}/tasks/{task.id}?tab=description", status_code=303)


@router.get("/learn/{student_id}/materials", response_class=HTMLResponse)
def student_materials(request: Request, student_id: int, topic: str = "", db: Session = Depends(get_db),
                      settings: Settings = Depends(get_settings), provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    ctx = _student_ctx(db, TukeyService(db, provider, settings), student, "materials")
    lessons = [m for m in LESSONS if not topic or m.topic == topic]
    return _render(request, "tk_materials.html", {**ctx, "lessons": lessons, "topic": topic, "topics": TOPICS}, settings)


@router.get("/learn/{student_id}/materials/{material_id}", response_class=HTMLResponse)
def student_material(request: Request, student_id: int, material_id: str, db: Session = Depends(get_db),
                     settings: Settings = Depends(get_settings), provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    lesson = material_by_id(material_id)
    if lesson is None:
        raise HTTPException(404, "material not found")
    service = TukeyService(db, provider, settings)
    if material_id not in service.progress(student.id).materials_read:
        st.record(db, student.id, st.MATERIAL, material=lesson.id, title=lesson.title)
    ctx = _student_ctx(db, service, student, "materials")
    related = [t for t in COURSE if lesson.id in t.material_ids]
    return _render(request, "tk_material.html", {**ctx, "lesson": lesson, "related": related}, settings)


@router.get("/learn/{student_id}/profile", response_class=HTMLResponse)
def student_profile(request: Request, student_id: int, db: Session = Depends(get_db),
                    settings: Settings = Depends(get_settings), provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    ctx = _student_ctx(db, TukeyService(db, provider, settings), student, "profile")
    return _render(request, "tk_profile.html", ctx, settings)


@router.get("/learn/{student_id}/profile/insight", response_class=HTMLResponse)
def student_insight(request: Request, student_id: int, db: Session = Depends(get_db),
                    settings: Settings = Depends(get_settings), provider: LLMProvider = Depends(tutor_provider)):
    student = _student(db, student_id)
    service = TukeyService(db, provider, settings)
    insight, mode = service.insight(student, service.progress(student.id))
    return templates.TemplateResponse(request, "partials/tk_insight.html", {"insight": insight, "mode": mode})


def _teacher_ctx(db: Session, active: str) -> dict:
    view = ClassView(db)
    open_q = sum(1 for q in st.questions(db) if not q["reply"])
    return {"role": "teacher", "teacher": st.teacher(db), "view": view, "active": active, "open_questions": open_q}


@router.get("/teach", response_class=HTMLResponse)
def teacher_home(request: Request, status: str = "", db: Session = Depends(get_db),
                 settings: Settings = Depends(get_settings)):
    ctx = _teacher_ctx(db, "home")
    rows = [r for r in ctx["view"].rows if not status or r.status == status]
    return _render(request, "tk_teacher_home.html", {
        **ctx, "rows": rows, "status": status, "announcements": st.announcements(db, 3),
    }, settings)


@router.get("/teach/export.csv")
def teacher_export(db: Session = Depends(get_db)):
    return PlainTextResponse(
        ClassView(db).csv(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="tukey-class.csv"'},
    )


@router.post("/teach/announce")
def teacher_announce(body: str = Form(...), db: Session = Depends(get_db)):
    teacher = st.teacher(db)
    if body.strip():
        st.record(db, teacher.id if teacher else 0, st.ANNOUNCE, body=body.strip()[:1000])
    return RedirectResponse("/teach", status_code=303)


@router.get("/teach/students", response_class=HTMLResponse)
def teacher_students(request: Request, q: str = "", db: Session = Depends(get_db),
                     settings: Settings = Depends(get_settings)):
    ctx = _teacher_ctx(db, "students")
    needle = q.strip().lower()
    rows = [r for r in ctx["view"].rows if not needle or needle in r.student.name.lower()]
    return _render(request, "tk_teacher_students.html", {**ctx, "rows": rows, "q": q}, settings)


@router.get("/teach/students/{student_id}", response_class=HTMLResponse)
def teacher_student_drawer(request: Request, student_id: int, db: Session = Depends(get_db)):
    _student(db, student_id)
    row = ClassView(db).row(student_id)
    return templates.TemplateResponse(request, "partials/tk_drawer.html", {"row": row, "course": all_tasks()})


@router.get("/teach/tasks", response_class=HTMLResponse)
def teacher_tasks(request: Request, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    ctx = _teacher_ctx(db, "tasks")
    return _render(request, "tk_teacher_tasks.html", {**ctx, "stats": ctx["view"].task_stats()}, settings)


@router.post("/teach/tasks/{task_id}/deadline")
def teacher_deadline(task_id: str, due: str = Form(""), db: Session = Depends(get_db)):
    if task_id not in {t.id for t in COURSE}:
        raise HTTPException(404, "task not found")
    if due:
        try:
            datetime.strptime(due, "%Y-%m-%d")
        except ValueError as exc:
            raise HTTPException(422, "due must be YYYY-MM-DD") from exc
    teacher = st.teacher(db)
    st.record(db, teacher.id if teacher else 0, st.DEADLINE, task=task_id, due=due or None)
    return RedirectResponse("/teach/tasks", status_code=303)


@router.get("/teach/materials", response_class=HTMLResponse)
def teacher_materials(request: Request, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    ctx = _teacher_ctx(db, "materials")
    reads = {m.id: sum(1 for r in ctx["view"].rows if m.id in r.progress.materials_read) for m in LESSONS}
    return _render(request, "tk_teacher_materials.html", {**ctx, "lessons": LESSONS, "reads": reads}, settings)


@router.get("/teach/analytics", response_class=HTMLResponse)
def teacher_analytics(request: Request, task: str = "", db: Session = Depends(get_db),
                      settings: Settings = Depends(get_settings)):
    ctx = _teacher_ctx(db, "analytics")
    view = ctx["view"]
    failure_counts = view.failed_tests()
    fails = [
        (f"{tid} · {name}", c) for (tid, name), c in failure_counts.most_common()
        if not task or tid == task
    ][:12]
    all_kinds = view.mistake_kinds()
    kinds = all_kinds.most_common(8)
    stuck = view.stuck()
    total_mistakes = sum(all_kinds.values())
    return _render(request, "tk_teacher_analytics.html", {
        **ctx,
        "task_filter": task,
        "fails": fails,
        "kinds": kinds,
        "stuck": stuck,
        "kpis": view.kpis(),
        "failures_total": sum(count for (tid, _), count in failure_counts.items() if not task or tid == task),
        "total_mistakes": total_mistakes,
        "top_mistake_pct": round(100 * kinds[0][1] / total_mistakes) if total_mistakes else 0,
        "series": view.success_series(),
        "questions": st.questions(db),
        "course": COURSE,
    }, settings)


@router.get("/teach/summary", response_class=HTMLResponse)
def teacher_summary(request: Request, db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
                    provider: LLMProvider = Depends(tutor_provider)):
    summary, mode = TukeyService(db, provider, settings).teacher_summary(ClassView(db).summary_data())
    return templates.TemplateResponse(request, "partials/tk_summary.html", {"summary": summary, "mode": mode})


@router.post("/teach/questions/{question_id}/reply")
def teacher_reply(question_id: int, body: str = Form(...), db: Session = Depends(get_db)):
    if not any(q["id"] == question_id for q in st.questions(db)):
        raise HTTPException(404, "question not found")
    teacher = st.teacher(db)
    if body.strip():
        st.record(db, teacher.id if teacher else 0, st.REPLY, question_id=question_id, body=body.strip()[:1000])
    return RedirectResponse("/teach/analytics#questions", status_code=303)
