"""Fixtures-only seed data. Never contains real people."""

import sys

from sqlalchemy import select

from app.core.auth import hash_password
from app.core.config import get_settings
from app.core.db import get_session_factory, init_db
from app.llm.factory import EchoTutorProvider
from app.models import Assignment, Course, User
from app.services.profile import ProfileService
from app.services.tukey_demo import seed_demo_class
from app.services.tutor import TutorService

# Windows console may be cp1252/cp437; names below are Cyrillic.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEMO_COURSE = "Математический анализ"

TRANSCRIPTS: dict[str, list[str]] = {
    "Анна Ковальчук": [
        "Привет! Не понимаю, как решить задачу про производную x^2 * ln(x).",
        "Я попробовал по формуле произведения: (u'v + uv'), получилось 2x*ln(x) + x.",
        "Проверил на x=1, получил 0. Кажется, ошибся в домене?",
        "А почему при x<0 функция не определена?",
    ],
    "Дмитрий Соколов": [
        "Дай ответ на задачу 5, пожалуйста.",
        "Просто скажи итог, у меня мало времени.",
        "Ладно, а какие шаги вообще нужны для производной сложной функции?",
        "Попробовал заменить внутреннюю функцию на u, получилось, но не до конца.",
    ],
    "Мария Лебедева": [
        "Реши за меня, пожалуйста, задачу про молярную массу.",
        "Скинь решение целиком.",
        "Не понимаю вообще, с чего начать.",
        "Попробовал найти массу через количество вещества, вышло 18 г/моль — правильно?",
    ],
}


def main() -> None:
    init_db()
    settings = get_settings()
    factory = get_session_factory()

    with factory() as db:
        demo_hash = hash_password(settings.demo_password)
        if db.scalar(select(User).where(User.role == "teacher")) is None:
            db.add(User(email="teacher@school.demo", name="Ирина Петровна", role="teacher",
                        password_hash=demo_hash))
        else:
            for row in db.scalars(select(User).where(User.password_hash.is_(None))):
                row.password_hash = demo_hash
            db.commit()

        course = db.scalar(select(Course).where(Course.title == DEMO_COURSE))
        if course is None:
            course = Course(title=DEMO_COURSE, description="Демо-курс")
            db.add(course)
            db.flush()

        assignment = db.scalar(select(Assignment).where(Assignment.course_id == course.id))
        if assignment is None:
            assignment = Assignment(
                course_id=course.id,
                title="Производные и приложения",
                statement="Найдите производную f(x) = x^2 * ln(x) и её область определения.",
                learning_objectives=["правило произведения", "область определения"],
            )
            db.add(assignment)
            db.commit()

        for name, prompts in TRANSCRIPTS.items():
            email = name.lower().replace(" ", ".") + "@student.demo"
            student = db.scalar(select(User).where(User.email == email))
            if student is None:
                student = User(email=email, name=name, role="student", password_hash=demo_hash)
                db.add(student)
                db.commit()
                db.refresh(student)

            tutor = TutorService(db, EchoTutorProvider(), settings)
            profile_service = ProfileService(db, EchoTutorProvider(), settings)

            from app.models import ChatSession

            session = db.scalar(
                select(ChatSession).where(ChatSession.student_id == student.id)
            )
            if session is None:
                session = ChatSession(
                    student_id=student.id,
                    assignment_id=assignment.id,
                    title=prompts[0][:60],
                )
                db.add(session)
                db.commit()
                db.refresh(session)

            if not session.messages:
                for prompt in prompts:
                    tutor.respond(session, prompt)
                db.refresh(session)

            profile_service.build(student.id, force=True)
            print(f"seeded: {name}")

        print(f"tukey demo class: {seed_demo_class(db)} students")
        print(f"demo password for all seeded accounts: {settings.demo_password}")

    print("done")


if __name__ == "__main__":
    main()
