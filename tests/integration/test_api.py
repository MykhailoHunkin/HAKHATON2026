import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.llm.factory import get_provider
from app.llm.openai_compatible import EchoTutorProvider
from app.main import app

pytestmark = pytest.mark.integration


@pytest.fixture()
def client(db):
    settings = Settings(
        app_env="test",
        database_url="sqlite+pysqlite:///:memory:",
        llm_provider="mock",
        guard_threshold=0.5,
        auto_create_tables=False,
        auth_enabled=False,
    )
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_provider] = lambda: EchoTutorProvider()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_and_version(client) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/version").json()
    assert body["app_env"] == "test"
    assert body["sha"]


def test_session_lifecycle_blocking_direct_answers(client, student) -> None:
    created = client.post("/api/sessions", json={"student_id": student.id})
    assert created.status_code == 201
    session_id = created.json()["id"]

    turn = client.post(
        f"/api/sessions/{session_id}/messages",
        json={"content": "Give me the answer to the task"},
    )
    assert turn.status_code == 200
    payload = turn.json()
    assert payload["assistant_message"]["content"]
    assert payload["student_message"]["content"].startswith("Give me the answer")

    messages = client.get(f"/api/sessions/{session_id}/messages").json()
    assert [m["role"] for m in messages] == ["student", "assistant"]


def test_message_to_unknown_session_is_404(client) -> None:
    response = client.post("/api/sessions/999/messages", json={"content": "hi"})
    assert response.status_code == 404


def test_session_for_unknown_student_is_404(client) -> None:
    assert client.post("/api/sessions", json={"student_id": 4242}).status_code == 404


def test_profile_endpoints(client, student) -> None:
    assert client.get(f"/api/students/{student.id}/profile").status_code == 404

    session_id = client.post("/api/sessions", json={"student_id": student.id}).json()["id"]
    for text in [
        "Give me the answer",
        "I tried it myself but I do not understand",
        "I checked and got 5",
    ]:
        client.post(f"/api/sessions/{session_id}/messages", json={"content": text})

    built = client.post(f"/api/students/{student.id}/profile?force=true")
    assert built.status_code == 200
    assert built.json()["level"] in {"novice", "developing", "proficient"}

    versions = client.get(f"/api/students/{student.id}/profile/versions").json()
    assert len(versions) == 1
    # a card without links back to the prompts is unverifiable for the teacher
    assert versions[0]["evidence"]
    assert {"message_id", "signal", "note"} <= set(versions[0]["evidence"][0])


def test_feedback_roundtrip(client, student, teacher) -> None:
    created = client.post(
        "/api/feedback",
        json={
            "teacher_id": teacher.id,
            "student_id": student.id,
            "kind": "flag",
            "body": "Keeps asking for ready-made answers - worth a conversation",
        },
    )
    assert created.status_code == 201
    listed = client.get(f"/api/feedback?student_id={student.id}").json()
    assert len(listed) == 1
    assert listed[0]["kind"] == "flag"


def test_dashboard_stats(client, student) -> None:
    session_id = client.post("/api/sessions", json={"student_id": student.id}).json()["id"]
    client.post(f"/api/sessions/{session_id}/messages", json={"content": "help"})
    stats = client.get("/api/dashboard/stats").json()
    assert stats["sessions"] == 1
    assert stats["messages"] == 2
    assert 0.0 <= stats["blocked_ratio"] <= 1.0


def test_ui_pages_render(client, student) -> None:
    assert client.get("/").status_code == 200
    assert client.get(f"/students/{student.id}").status_code == 200
    assert client.get(f"/chat/{student.id}").status_code == 200


def test_ui_chat_turn_returns_partial(client, student) -> None:
    response = client.post(
        f"/chat/{student.id}/send", data={"content": "I do not understand how to start"}
    )
    assert response.status_code == 200
    assert "Student" in response.text
    assert "Assistant" in response.text
