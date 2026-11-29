"""Binas OS rename and activity wipe: the behaviour has to hold for existing rows, not just new ones."""

from sqlalchemy import func, select

from app.models import AuditLog, ChatSession, Course, LearnerProfile, Message, User
from app.routers.api import create_session
from app.schemas import SessionCreate
from app.services import tukey_store as st
from scripts.reset_demo import wipe


def test_ensure_course_adopts_the_legacy_title_instead_of_duplicating_it(db) -> None:
    legacy = Course(title="Tukey Tutor: Python", description="old")
    db.add(legacy)
    db.commit()

    assignments = st.ensure_course(db)

    assert db.scalar(select(func.count()).select_from(Course)) == 1
    assert legacy.title == st.COURSE_TITLE
    assert len(assignments) == 8


def test_ensure_course_is_still_idempotent_after_the_rename(db) -> None:
    first = st.ensure_course(db)
    second = st.ensure_course(db)

    assert db.scalar(select(func.count()).select_from(Course)) == 1
    assert {k: v.id for k, v in first.items()} == {k: v.id for k, v in second.items()}


def test_new_api_session_gets_an_english_default_title(db, student) -> None:
    session = create_session(SessionCreate(student_id=student.id), db)

    assert session.title == "New conversation"


def test_api_session_takes_its_title_from_the_first_message(db, student, monkeypatch) -> None:
    from app.routers import api

    session = create_session(SessionCreate(student_id=student.id), db)

    class FakeTurn:
        pass

    class FakeService:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def respond(self, target, content):
            target.messages.append(
                Message(session_id=target.id, role="student", content=content)
            )
            db.commit()
            return type(
                "Turn",
                (),
                {
                    "student_message": target.messages[-1],
                    "assistant_message": target.messages[-1],
                    "blocked_attempts": 0,
                    "hint_level": 1,
                },
            )()

    monkeypatch.setattr(api, "TutorService", FakeService)
    api.post_message(session.id, api.StudentMessageIn(content="How do loops work?"), db, settings=None)

    db.refresh(session)
    assert session.title == "How do loops work?"


def test_rename_legacy_users_rewrites_old_rows_in_place(db) -> None:
    from app.services.tukey_demo import rename_legacy_users

    old = User(email="анна.ковальчук@student.demo", name="Анна Ковальчук", role="student")
    teacher = User(email="teacher@school.demo", name="Ирина Петровна", role="teacher")
    db.add_all([old, teacher])
    db.commit()
    keep_id = old.id

    assert rename_legacy_users(db) == 2
    db.refresh(old)
    db.refresh(teacher)
    assert (old.name, old.email) == ("Ana Kovalenko", "ana.kovalenko@student.demo")
    assert old.id == keep_id
    assert (teacher.name, teacher.email) == ("Ms. Rivera", "teacher@binas.demo")


def test_rename_legacy_users_never_steals_a_taken_email(db) -> None:
    from app.services.tukey_demo import rename_legacy_users

    db.add_all([
        User(email="teacher@school.demo", name="Iryna Petrenko", role="teacher"),
        User(email="teacher@binas.demo", name="Ms. Rivera", role="teacher"),
    ])
    db.commit()

    assert rename_legacy_users(db) == 1
    legacy = db.scalar(select(User).where(User.email == "teacher@school.demo"))
    assert legacy.name == "Ms. Rivera"
    assert db.scalar(select(func.count()).select_from(User)) == 2


def test_rename_legacy_users_is_a_no_op_on_a_clean_database(db, student) -> None:
    from app.services.tukey_demo import rename_legacy_users

    assert rename_legacy_users(db) == 0
    assert db.get(type(student), student.id).name == "Student"


def test_wipe_clears_activity_but_keeps_accounts(db, student, teacher) -> None:
    session = ChatSession(student_id=student.id, title="plain chat")
    db.add(session)
    db.commit()
    db.add(Message(session_id=session.id, role="student", content="hi"))
    st.record(db, student.id, st.RUN, task="loops", code="x", passed=0, total=1)
    db.add(LearnerProfile(student_id=student.id, level="beginner", summary="s"))
    db.commit()

    removed = wipe(db)

    assert removed["messages"] == 1
    assert removed["audit_log"] == 1
    assert removed["chat_sessions"] == 1
    assert db.scalar(select(func.count()).select_from(AuditLog)) == 0
    assert db.scalar(select(func.count()).select_from(ChatSession)) == 0
    assert db.scalar(select(func.count()).select_from(Message)) == 0
    assert db.get(type(student), student.id) is not None
    assert db.get(type(teacher), teacher.id) is not None
