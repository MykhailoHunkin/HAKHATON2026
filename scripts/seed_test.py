"""Minimal deterministic fixtures for integration tests and smoke runs."""

from sqlalchemy import select

from app.core.auth import hash_password
from app.core.config import get_settings
from app.core.db import get_session_factory, init_db
from app.models import Assignment, Course, User


def main() -> None:
    init_db()
    settings = get_settings()
    demo_hash = hash_password(settings.demo_password)
    with get_session_factory()() as db:
        if db.scalar(select(User).where(User.email == "smoke@student.demo")) is None:
            db.add(User(email="smoke@student.demo", name="Smoke Student", role="student",
                        password_hash=demo_hash))
            db.add(User(email="smoke@teacher.demo", name="Smoke Teacher", role="teacher",
                        password_hash=demo_hash))
        if db.scalar(select(Course)) is None:
            course = Course(title="Smoke Course")
            db.add(course)
            db.flush()
            db.add(
                Assignment(
                    course_id=course.id,
                    title="Smoke Assignment",
                    statement="Placeholder assignment used by the smoke test.",
                )
            )
        db.commit()
    print("seed_test: ok")


if __name__ == "__main__":
    main()
