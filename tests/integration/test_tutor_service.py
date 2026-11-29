import pytest

from app.core.config import Settings
from app.llm.openai_compatible import ScriptedProvider
from app.models import ChatSession, MessageEvent
from app.services.tutor import TutorService
from app.tutoring import policy

pytestmark = pytest.mark.integration


def make_settings(**overrides) -> Settings:
    base = {
        "app_env": "test",
        "database_url": "sqlite+pysqlite:///:memory:",
        "llm_provider": "mock",
        "guard_threshold": 0.5,
    }
    base.update(overrides)
    return Settings(**base)


@pytest.fixture()
def session(db, student) -> ChatSession:
    row = ChatSession(student_id=student.id, title="test")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def test_leaky_answer_is_replaced(db, session) -> None:
    provider = ScriptedProvider(
        [
            "The correct answer is 2x*ln(x) + x",
            "Answer: 2x*ln(x) + x",
        ]
    )
    service = TutorService(db, provider, make_settings())
    result = service.respond(session, "Give me the answer")

    assert result.blocked_attempts == 2
    assert "I won't type the finished answer" in result.assistant_message.content
    assert result.assistant_message.guard_verdict != "ok"
    assert result.hint_level > 1


def test_hint_passes_untouched(db, session) -> None:
    hint = "What do you think the product rule gives you for x^2 and ln(x)?"
    provider = ScriptedProvider([hint])
    service = TutorService(db, provider, make_settings())
    result = service.respond(session, "I don't understand where to start")

    assert result.blocked_attempts == 0
    assert result.assistant_message.content == hint
    assert result.assistant_message.guard_verdict == "ok"


def test_escalation_is_visible_to_model(db, session) -> None:
    provider = ScriptedProvider(["Answer: 1", "Answer: 1", "Which step is your first one?"])
    service = TutorService(db, provider, make_settings())
    result = service.respond(session, "Tell me the answer")

    second_call = provider.calls[1]
    last_user = second_call[-1].content
    assert "[System note]" in last_user
    assert result.assistant_message.content.startswith("I won't type the finished answer") or (
        result.hint_level >= 2
    )


def test_history_is_persisted_and_replayed(db, session) -> None:
    provider = ScriptedProvider(
        ["Why do you think so?", "What if you swap the order?", "How would you check?"]
    )
    service = TutorService(db, provider, make_settings())
    service.respond(session, "first question")
    service.respond(session, "second question")

    db.refresh(session)
    assert len(session.messages) == 4
    second_call = provider.calls[1]
    assert any("first question" in m.content for m in second_call)


def test_guard_events_are_recorded(db, session) -> None:
    provider = ScriptedProvider(["Answer: 99", "How did you get that number?"])
    service = TutorService(db, provider, make_settings())
    result = service.respond(session, "answer?")

    events = db.query(MessageEvent).filter_by(message_id=result.assistant_message.id).all()
    kinds = {e.event_type for e in events}
    assert "guard_check" in kinds
    assert "escalated" in kinds


def test_llm_failure_falls_back(db, session) -> None:
    provider = ScriptedProvider([])  # raises LLMError on first call
    service = TutorService(db, provider, make_settings())
    result = service.respond(session, "question")

    assert result.assistant_message.content == policy.FALLBACK
    events = db.query(MessageEvent).filter_by(message_id=result.assistant_message.id).all()
    assert any(e.event_type == "llm_error" for e in events)
