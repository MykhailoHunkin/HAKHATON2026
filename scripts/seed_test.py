"""Minimal deterministic fixtures for integration tests and smoke runs."""

from sqlalchemy import select

from app.core.db import get_session_factory, init_db
from app.models import Assignment, Course, User


def main() -> None:
    init_db()
    with get_session_factory()() as db:
        if db.scalar(select(User).where(User.email == "smoke@student.demo")) is None:
            db.add(User(email="smoke@student.demo", name="Smoke Student", role="student"))
            db.add(User(email="smoke@teacher.demo", name="Smoke Teacher", role="teacher"))
        if db.scalar(select(Course)) is None:
            course = Course(title="Smoke Course")
            db.add(course)
            db.flush()
            db.add(
                Assignment(
                    course_id=course.id,
                    title="Smoke Assignment",
                    statement="Демонстрационное задание для смоук-теста.",
                )
            )
        db.commit()
    print("seed_test: ok")


if __name__ == "__main__":
    main()
