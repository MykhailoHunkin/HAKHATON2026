"""Fixtures-only seed data. Never contains real people."""

import sys

from sqlalchemy import select

from app.core.auth import hash_password
from app.core.config import get_settings
from app.core.db import get_session_factory, init_db
from app.llm.factory import EchoTutorProvider
from app.models import Assignment, Course, User
from app.services.profile import ProfileService
from app.services.tukey_demo import (
    TEACHER_EMAIL,
    TEACHER_NAME,
    rename_legacy_users,
    seed_demo_class,
)
from app.services.tutor import TutorService

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEMO_COURSE = "Calculus"
LEGACY_DEMO_COURSES = ("Математический анализ",)

TRANSCRIPTS: dict[str, list[str]] = {
    "Ana Kovalenko": [
        "Hi! I can't work out how to find the derivative of x^2 * ln(x).",
          "I tried the product rule (u'v + uv') and got 2x*ln(x) + x.",
        "I checked at x=1 and got 0. I think I got the domain wrong?",
        "And why is the function undefined for x<0?",
    ],
    "Dmytro Sokolov": [
        "Give me the answer to task 5, please.",
        "Just tell me the final result, I don't have much time.",
        "Fine, but what steps are needed for the derivative of a composite function?",
        "I tried substituting the inner function with u, it worked but I got stuck.",
    ],
    "Maria Lebedeva": [
        "Solve the molar mass task for me, please.",
        "Send me the whole solution.",
        "I don't understand at all where to start.",
        "I tried finding the mass through the amount of substance and got 18 g/mol - is that right?",
    ],
}


def main() -> None:
    init_db()
    settings = get_settings()
    factory = get_session_factory()

    with factory() as db:
        demo_hash = hash_password(settings.demo_password)
        rename_legacy_users(db)
        teacher = db.scalar(select(User).where(User.role == "teacher"))
        if teacher is None:
            db.add(User(email=TEACHER_EMAIL, name=TEACHER_NAME, role="teacher",
                        password_hash=demo_hash))
        else:
            for row in db.scalars(select(User).where(User.password_hash.is_(None))):
                row.password_hash = demo_hash
            db.commit()

        course = db.scalar(select(Course).where(Course.title == DEMO_COURSE))
        if course is None:
            # Adopt the pre-rename course instead of duplicating it and orphaning its assignments.
            course = db.scalar(select(Course).where(Course.title.in_(LEGACY_DEMO_COURSES)))
            if course is not None:
                course.title = DEMO_COURSE
                db.flush()
        if course is None:
            course = Course(title=DEMO_COURSE, description="Demo course")
            db.add(course)
            db.flush()

        assignment = db.scalar(select(Assignment).where(Assignment.course_id == course.id))
        if assignment is None:
            assignment = Assignment(
                course_id=course.id,
                title="Derivatives and applications",
                statement="Find the derivative of f(x) = x^2 * ln(x) and its domain.",
                learning_objectives=["product rule", "domain"],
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
