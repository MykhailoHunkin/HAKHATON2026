import logging

import pytest

from app.core.config import Settings
from app.core.log import warn_if_llm_misconfigured

pytestmark = pytest.mark.unit


def make_settings(**overrides) -> Settings:
    base = {
        "app_env": "test",
        "database_url": "sqlite+pysqlite:///:memory:",
        "llm_provider": "openai-compatible",
        "llm_api_key": "secret",
        "llm_base_url": "https://api.test/v1",
        "llm_model": "m",
    }
    base.update(overrides)
    return Settings(**base)


def test_mock_provider_is_not_reported_as_problem() -> None:
    assert warn_if_llm_misconfigured(make_settings(llm_provider="mock")) == []


def test_fully_configured_provider_is_quiet() -> None:
    assert warn_if_llm_misconfigured(make_settings()) == []


def test_missing_key_is_reported() -> None:
    problems = warn_if_llm_misconfigured(make_settings(llm_api_key=""))
    assert len(problems) == 1
    assert "LLM_API_KEY" in problems[0]
    assert "отказом" in problems[0]


def test_bad_base_url_and_model_are_reported() -> None:
    problems = warn_if_llm_misconfigured(
        make_settings(llm_base_url="api.test/v1", llm_model="")
    )
    joined = " ".join(problems)
    assert "LLM_BASE_URL" in joined
    assert "LLM_MODEL" in joined


def test_warning_goes_to_the_ai_tutor_logger(caplog) -> None:
    with caplog.at_level(logging.WARNING, logger="ai_tutor"):
        warn_if_llm_misconfigured(make_settings(llm_api_key=""))
    assert any("LLM_API_KEY" in record.message for record in caplog.records)
