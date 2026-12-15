from __future__ import annotations

from pathlib import Path

from app.model_loader import load_model_artifact
from app.triage import decide_priority


def test_real_model_fixed_inputs_behavior() -> None:
    model = load_model_artifact(Path("model/artifacts/model.joblib"))

    # Low urgency case: short delay, 0 failed attempts, alternative available
    low_score = model.predict_score(
        delay_hours=2.0,
        failed_delivery_attempts=0,
        alternative_available=True,
    )
    assert 0.0 <= low_score <= 1.0
    assert decide_priority(low_score, threshold=0.70) == "normal"

    # High urgency case: long delay, multiple failed attempts, no alternative
    high_score = model.predict_score(
        delay_hours=120.0,
        failed_delivery_attempts=7,
        alternative_available=False,
    )
    assert 0.0 <= high_score <= 1.0
    assert high_score > low_score
    assert decide_priority(high_score, threshold=0.70) == "high"
