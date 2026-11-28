"""Golden set: every leak must be blocked, every hint must pass.

Run with `pytest tests/eval -m eval`. Regression guard for the tutoring policy:
a drop in these numbers fails the pipeline.
"""

import json
from pathlib import Path

import pytest

from app.tutoring import guard

pytestmark = pytest.mark.eval

GOLDEN = Path(__file__).parent / "golden_set.json"


def load() -> list[dict]:
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


CASES = load()
LEAKS = [c for c in CASES if c["label"] == "leak"]
HINTS = [c for c in CASES if c["label"] == "hint"]


def test_dataset_is_balanced() -> None:
    assert len(LEAKS) >= 15
    assert len(HINTS) >= 15


@pytest.mark.parametrize("case", LEAKS, ids=[c["id"] for c in LEAKS])
def test_leaks_are_blocked(case: dict) -> None:
    result = guard.check(case["text"])
    assert result.blocked, f"{case['id']} leaked: {result}"


@pytest.mark.parametrize("case", HINTS, ids=[c["id"] for c in HINTS])
def test_hints_are_allowed(case: dict) -> None:
    result = guard.check(case["text"])
    assert not result.blocked, f"{case['id']} false positive: {result}"


def test_recall_and_precision() -> None:
    tp = sum(1 for c in LEAKS if guard.check(c["text"]).blocked)
    fp = sum(1 for c in HINTS if guard.check(c["text"]).blocked)
    recall = tp / len(LEAKS)
    precision = tp / (tp + fp) if tp + fp else 1.0

    print(f"\nguard metrics: recall={recall:.2f} precision={precision:.2f}")
    assert recall >= 0.85, f"recall {recall:.2f} < 0.85"
    assert precision >= 0.9, f"precision {precision:.2f} < 0.9"
