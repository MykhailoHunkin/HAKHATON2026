import subprocess
import sys

import pytest

from scripts.db.guard import check

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "url,env,expected",
    [
        ("mysql+pymysql://app:app@localhost:3306/ai_tutor_local", "local", True),
        ("mysql+pymysql://app:app@127.0.1.16:3306/ai_tutor_local", "local", True),
        ("mysql+pymysql://app:app@127.0.1.15:3306/ai_tutor_local", "local", True),
        ("mysql+pymysql://app:app@127.0.0.1:3306/ai_tutor_ci", "ci", True),
        ("mysql+pymysql://app:app@db:3306/ai_tutor_local", "local", False),
        ("mysql+pymysql://app:app@localhost:3306/production", "local", False),
        ("mysql+pymysql://app:app@localhost:3306/ai_tutor_local", "prod", False),
        ("sqlite+pysqlite:///./ai_tutor_local.sqlite3", "local", True),
        ("postgresql://app@stage.internal:5432/app_local", "local", False),
    ],
)
def test_guard_matrix(url: str, env: str, expected: bool) -> None:
    ok, _ = check(url, env)
    assert ok is expected


def test_guard_cli_refuses_remote_host() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/db/guard.py", "reset"],
        env={"DATABASE_URL": "mysql+pymysql://u:p@remote.example.com:3306/app_local", "APP_ENV": "local"},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "REFUSED" in result.stderr


def test_guard_cli_accepts_local() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/db/guard.py", "check"],
        env={"DATABASE_URL": "mysql+pymysql://u:p@127.0.0.1:3306/ai_tutor_local", "APP_ENV": "local"},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "OK" in result.stdout
