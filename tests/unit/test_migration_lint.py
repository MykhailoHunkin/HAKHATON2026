import textwrap

import pytest

from scripts.ci.migration_lint import DESTRUCTIVE, MARKER, NAME_RE

pytestmark = pytest.mark.unit


def test_destructive_without_marker_is_flagged() -> None:
    sql = "op.execute('DROP TABLE users')"
    assert DESTRUCTIVE.search(sql)
    assert not MARKER.search(sql)


def test_destructive_with_marker_passes() -> None:
    line = "op.execute('DROP TABLE users')  # -- allow-destructive: T-0012 legacy cleanup"
    assert DESTRUCTIVE.search(line)
    assert MARKER.search(line)


@pytest.mark.parametrize(
    "name,valid",
    [
        ("202601011200_create_users.py", True),
        ("202601011200_add_profile.py", True),
        ("create_users.py", False),
        ("2026_create_users.py", False),
    ],
)
def test_migration_name_convention(name: str, valid: bool) -> None:
    assert bool(NAME_RE.match(name)) is valid


def test_marker_requires_task_id() -> None:
    assert not MARKER.search("# allow-destructive: because I said so")
    assert MARKER.search(textwrap.dedent("# allow-destructive: T-0003 cleanup"))
