"""Login wall, credential checks and self-registration rules."""

import pytest
from fastapi.testclient import TestClient

from app.core.auth import hash_password
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.llm.openai_compatible import EchoTutorProvider
from app.main import app
from app.models import User
from app.routers.tukey import tutor_provider

pytestmark = pytest.mark.integration

PASSWORD = "correct-horse"


@pytest.fixture()
def settings() -> Settings:
    return Settings(app_env="test", llm_provider="mock", auth_enabled=True, auto_create_tables=False)


@pytest.fixture()
def client(db, settings, monkeypatch):
    # The login wall reads get_settings() directly (not through DI), so the flag
    # has to reach it as well — and that helper is lru_cached, hence the reset.
    monkeypatch.setenv("AUTH_ENABLED", "true")
    get_settings.cache_clear()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[tutor_provider] = lambda: EchoTutorProvider()
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        monkeypatch.undo()
        get_settings.cache_clear()


@pytest.fixture()
def activated_student(db):
    user = User(
        email="student@test",
        name="Student",
        role="student",
        password_hash=hash_password(PASSWORD),
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture()
def activated_teacher(db):
    user = User(
        email="teacher@test",
        name="Teacher",
        role="teacher",
        password_hash=hash_password(PASSWORD),
    )
    db.add(user)
    db.commit()
    return user


def _login(client, role: str, email: str, password: str = PASSWORD):
    return client.post(
        "/auth/login",
        data={"role": role, "email": email, "password": password},
        follow_redirects=False,
    )


def test_login_wall_hides_student_and_teacher_pages(client, activated_student) -> None:
    assert client.get("/", follow_redirects=False).status_code == 200
    for path in ("/teach", f"/learn/{activated_student.id}", "/classic"):
        response = client.get(path, follow_redirects=False)
        if path == "/classic":
            assert response.status_code == 200
        else:
            assert response.status_code == 303
            assert response.headers["location"] == "/"


def test_student_login_redirects_to_own_dashboard(client, activated_student) -> None:
    response = _login(client, "student", "student@test")
    assert response.status_code == 303
    assert response.headers["location"] == f"/learn/{activated_student.id}"
    assert client.get(response.headers["location"]).status_code == 200


def test_teacher_login_redirects_to_class_overview(client, activated_teacher) -> None:
    response = _login(client, "teacher", "teacher@test")
    assert response.status_code == 303
    assert response.headers["location"] == "/teach"
    assert client.get("/teach").status_code == 200


def test_wrong_password_is_rejected(client, activated_student) -> None:
    response = _login(client, "student", "student@test", "wrong-password")
    assert response.status_code == 200
    assert "Неверная почта или пароль" in response.text
    assert client.get(f"/learn/{activated_student.id}", follow_redirects=False).status_code == 303


def test_role_must_match_the_account(client, activated_student) -> None:
    response = _login(client, "teacher", "student@test")
    assert response.status_code == 200
    assert client.get("/teach", follow_redirects=False).status_code == 303


def test_account_without_password_cannot_be_adopted(client, db, student) -> None:
    """Regression: any password used to be written onto a hash-less account."""
    assert student.password_hash is None

    response = _login(client, "student", student.email, "attacker-password")

    assert response.status_code == 200
    assert "Аккаунт ещё не активирован" in response.text
    db.refresh(student)
    assert student.password_hash is None, "login must never set a password hash"
    assert client.get(f"/learn/{student.id}", follow_redirects=False).status_code == 303


def test_session_is_not_shared_between_roles(client, activated_student, activated_teacher) -> None:
    _login(client, "student", "student@test")
    assert client.get(f"/learn/{activated_student.id}").status_code == 200
    assert client.get("/teach", follow_redirects=False).status_code == 303
    assert client.post("/auth/logout", follow_redirects=False).status_code == 303

    _login(client, "teacher", "teacher@test")
    assert client.get("/teach").status_code == 200
    assert client.get(f"/learn/{activated_student.id}", follow_redirects=False).status_code == 303


def test_logout_clears_the_session(client, activated_teacher) -> None:
    _login(client, "teacher", "teacher@test")
    assert client.post("/auth/logout", follow_redirects=False).status_code == 303
    assert client.get("/teach", follow_redirects=False).status_code == 303


def test_student_registration_creates_a_usable_account(client, db) -> None:
    response = client.post(
        "/auth/register",
        data={
            "role": "student",
            "name": "New Student",
            "email": "new@student.test",
            "password": PASSWORD,
            "password_confirmation": PASSWORD,
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    created = db.query(User).filter(User.email == "new@student.test").one()
    assert created.role == "student"
    assert created.password_hash
    assert response.headers["location"] == f"/learn/{created.id}"


def test_teacher_registration_needs_an_invite_code_when_configured(client, db, settings) -> None:
    settings.teacher_invite_code = "school-2026"
    form = {
        "role": "teacher",
        "name": "Fake Teacher",
        "email": "fake@teacher.test",
        "password": PASSWORD,
        "password_confirmation": PASSWORD,
    }

    assert client.post("/auth/register", data=form, follow_redirects=False).status_code == 200
    assert db.query(User).filter(User.email == "fake@teacher.test").first() is None

    form["invite_code"] = "school-2026"
    response = client.post("/auth/register", data=form, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/teach"


def test_registration_rejects_duplicate_email_and_mismatched_passwords(client, db) -> None:
    form = {
        "role": "student",
        "name": "Duplicate",
        "email": "dupe@student.test",
        "password": PASSWORD,
        "password_confirmation": PASSWORD,
    }
    assert client.post("/auth/register", data=form, follow_redirects=False).status_code == 303

    assert client.post("/auth/register", data=form, follow_redirects=False).status_code == 200
    assert db.query(User).filter(User.email == "dupe@student.test").count() == 1
    form["email"] = "mismatch@student.test"
    form["password_confirmation"] = "different-password"
    response = client.post("/auth/register", data=form, follow_redirects=False)
    assert response.status_code == 200
    assert db.query(User).filter(User.email == "mismatch@student.test").first() is None
