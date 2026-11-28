import os

# Keep tests isolated from CI job-level application settings. The workflow sets
# APP_ENV=ci and a file-backed DATABASE_URL for smoke/migration jobs, while the
# test suite needs its own in-memory database.
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["LLM_PROVIDER"] = "mock"
# The login wall is off for page/API tests; tests/integration/test_auth.py turns
# it on explicitly via monkeypatch so the wall itself is still covered.
os.environ["AUTH_ENABLED"] = "false"

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base, User


@pytest.fixture()
def db() -> Session:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def teacher(db: Session) -> User:
    user = User(email="teacher@test", name="Teacher", role="teacher")
    db.add(user)
    db.commit()
    return user


@pytest.fixture()
def student(db: Session) -> User:
    user = User(email="student@test", name="Student", role="student")
    db.add(user)
    db.commit()
    return user
