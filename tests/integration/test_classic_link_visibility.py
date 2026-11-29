import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.main import app

pytestmark = pytest.mark.integration


def _client(db, app_env: str) -> TestClient:
    settings = Settings(
        app_env=app_env,
        llm_provider="mock",
        auto_create_tables=False,
        auth_enabled=False,
    )
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


def test_classic_link_is_hidden_on_a_public_stand(db, student) -> None:
    client = _client(db, "prod")
    try:
        assert "/classic" not in client.get("/").text
    finally:
        app.dependency_overrides.clear()


def test_classic_link_is_shown_locally(db, student) -> None:
    client = _client(db, "local")
    try:
        assert "/classic" in client.get("/").text
    finally:
        app.dependency_overrides.clear()
