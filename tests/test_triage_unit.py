from __future__ import annotations

import pytest

from app.config import ConfigurationError, Settings
from app.triage import decide_priority


def test_threshold_decision_boundaries() -> None:
    # Score 0.60 with threshold 0.70 -> normal
    assert decide_priority(score=0.60, threshold=0.70) == "normal"
    # Same score 0.60 with threshold 0.50 -> high
    assert decide_priority(score=0.60, threshold=0.50) == "high"
    # Score equal to threshold (0.70) -> high
    assert decide_priority(score=0.70, threshold=0.70) == "high"


@pytest.mark.parametrize("bad_threshold", ["1.20", "-0.10", "abc", "NaN", "inf"])
def test_invalid_threshold_rejected_with_clear_error(
    monkeypatch: pytest.MonkeyPatch, bad_threshold: str
) -> None:
    monkeypatch.setenv("PRIORITY_THRESHOLD", bad_threshold)
    with pytest.raises(ConfigurationError, match="PRIORITY_THRESHOLD"):
        Settings.from_env()


def test_default_threshold_is_0_70(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PRIORITY_THRESHOLD", raising=False)
    settings = Settings.from_env()
    assert settings.priority_threshold == 0.70
