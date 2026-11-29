import pytest

from app.core.config import Settings
from app.llm.openai_compatible import ScriptedProvider
from app.models import ChatSession, Message
from app.services.profile import ProfileService, collect_signals

pytestmark = pytest.mark.integration


def make_settings(**overrides) -> Settings:
    base = {
        "app_env": "test",
        "database_url": "sqlite+pysqlite:///:memory:",
        "llm_provider": "mock",
        "profile_min_messages": 2,
    }
    base.update(overrides)
    return Settings(**base)


def seed_messages(db, student, texts: list[tuple[str, str]]) -> ChatSession:
    session = ChatSession(student_id=student.id, title="t")
    db.add(session)
    db.commit()
    for role, content in texts:
        db.add(Message(session_id=session.id, role=role, content=content))
    db.commit()
    return session


def test_collect_signals_classifies_prompts(db, student) -> None:
    seed_messages(
        db,
        student,
        [
            ("student", "Give me the answer, just say the number"),
            ("student", "I tried the formula and got 12"),
            ("assistant", "Why do you think so?"),
            ("student", "I don't understand, it doesn't work"),
        ],
    )
    messages = db.query(Message).order_by(Message.id).all()
    signals = collect_signals(messages)

    assert len(signals.guessing) == 1
    assert len(signals.reasoning) == 1
    assert len(signals.struggle) == 1
    assert 0 < signals.autonomy < 1


def test_profile_builds_with_evidence(db, student) -> None:
    seed_messages(
        db,
        student,
        [
            ("student", "I tried it myself but I don't understand the second step"),
            ("student", "I checked by substitution and got 5"),
            ("student", "Just give me the answer please"),
        ],
    )
    service = ProfileService(db, ScriptedProvider([]), make_settings())
    result = service.build(student.id)

    assert result is not None
    assert result.profile.level in {"novice", "developing", "proficient"}
    assert result.version.version == 1
    assert result.evidence_count >= 1


def test_profile_versions_increment(db, student) -> None:
    seed_messages(db, student, [("student", "I tried but I'm stuck")])
    service = ProfileService(db, ScriptedProvider([]), make_settings())
    first = service.build(student.id, force=True)
    second = service.build(student.id, force=True)

    assert first.version.version == 1
    assert second.version.version == 2


def test_profile_skips_when_too_few_messages(db, student) -> None:
    seed_messages(db, student, [("student", "hi")])
    service = ProfileService(db, ScriptedProvider([]), make_settings(profile_min_messages=5))
    assert service.build(student.id) is None


def test_llm_json_is_used_when_available(db, student) -> None:
    seed_messages(
        db,
        student,
        [("student", "I tried it myself"), ("student", "I don't understand the error")],
    )
    answer = (
        '{"level": "proficient", "summary": "Picks things up quickly.", '
        '"strengths": ["tries on their own"], "misconceptions": ["flips the sign"], '
        '"help_style": "step-by-step walkthrough", "evidence": []}'
    )
    settings = make_settings(llm_provider="openai-compatible")
    service = ProfileService(db, ScriptedProvider([answer]), settings)
    result = service.build(student.id, force=True)

    assert result.profile.level == "proficient"
    assert result.profile.summary == "Picks things up quickly."
    assert result.profile.autonomy > 0


def test_broken_json_falls_back_to_heuristics(db, student) -> None:
    seed_messages(db, student, [("student", "I tried it myself")])
    settings = make_settings(llm_provider="openai-compatible")
    service = ProfileService(db, ScriptedProvider(["not json at all"]), settings)
    result = service.build(student.id, force=True)

    assert result.profile.summary


def test_long_help_style_fits_column(db, student) -> None:
    """MySQL raised 1406 for a phrase longer than String(64); SQLite hid the bug."""
    seed_messages(db, student, [("student", "I tried it myself")])
    long_style = "asks for an explanation and a step-by-step walkthrough; " * 6
    answer = (
        '{"level": "developing", "summary": "Works it out.", '
        f'"help_style": "{long_style}", "evidence": []}}'
    )
    settings = make_settings(llm_provider="openai-compatible")
    service = ProfileService(db, ScriptedProvider([answer]), settings)

    result = service.build(student.id, force=True)

    assert result.profile.help_style
    assert len(result.profile.help_style) <= 255
