from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.model_loader import load_model_artifact


def test_health_and_ready_when_model_present(monkeypatch: pytest.MonkeyPatch) -> None:
    model_file = Path("model/artifacts/model.joblib")
    assert model_file.exists(), "Train model before running integration tests."
    monkeypatch.setenv("PRIORITY_THRESHOLD", "0.70")
    monkeypatch.setenv("MODEL_PATH", str(model_file))

    with TestClient(app) as client:
        health_resp = client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json() == {"status": "ok"}

        ready_resp = client.get("/ready")
        assert ready_resp.status_code == 200
        ready_data = ready_resp.json()
        assert ready_data["status"] == "ready"
        assert ready_data["model_loaded"] is True


def test_predict_valid_and_invalid_422(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PRIORITY_THRESHOLD", "0.70")
    monkeypatch.setenv("MODEL_PATH", "model/artifacts/model.joblib")

    with TestClient(app) as client:
        valid_payload = {
            "delay_hours": 48.0,
            "failed_delivery_attempts": 3,
            "alternative_available": False,
        }
        ok_resp = client.post("/v1/predict", json=valid_payload)
        assert ok_resp.status_code == 200
        body = ok_resp.json()
        assert body["priority"] in {"normal", "high"}
        assert 0.0 <= body["score"] <= 1.0
        assert body["threshold_used"] == 0.70
        assert "model_version" in body

        # Fractional failed_delivery_attempts must return 422
        invalid_resp = client.post(
            "/v1/predict",
            json={
                "delay_hours": 12.0,
                "failed_delivery_attempts": 1.5,
                "alternative_available": False,
            },
        )
        assert invalid_resp.status_code == 422


def test_missing_model_returns_503_on_ready_and_predict(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    missing_path = tmp_path / "does_not_exist.joblib"
    monkeypatch.setenv("MODEL_PATH", str(missing_path))
    monkeypatch.setenv("PRIORITY_THRESHOLD", "0.70")

    with TestClient(app) as client:
        # /health still returns 200
        assert client.get("/health").status_code == 200

        # /ready returns 503
        ready_resp = client.get("/ready")
        assert ready_resp.status_code == 503

        # /v1/predict rejects valid request with 503 and no default classification
        pred_resp = client.post(
            "/v1/predict",
            json={
                "delay_hours": 24.0,
                "failed_delivery_attempts": 2,
                "alternative_available": False,
            },
        )
        assert pred_resp.status_code == 503
        assert "priority" not in pred_resp.json()


def test_final_challenge_threshold_behavior_via_api(monkeypatch: pytest.MonkeyPatch) -> None:
    loaded = load_model_artifact(Path("model/artifacts/model.joblib"))

    class FixedScoreModel:
        model_version = loaded.model_version

        def __init__(self, fixed_score: float) -> None:
            self._fixed_score = fixed_score

        def predict_score(
            self,
            delay_hours: float,
            failed_delivery_attempts: int,
            alternative_available: bool,
        ) -> float:
            return self._fixed_score

    payload = {
        "delay_hours": 20.0,
        "failed_delivery_attempts": 2,
        "alternative_available": False,
    }

    # Case 1: score 0.60 with threshold 0.70 -> normal
    monkeypatch.setenv("PRIORITY_THRESHOLD", "0.70")
    with TestClient(app) as client:
        app.state.model = FixedScoreModel(0.60)
        res = client.post("/v1/predict", json=payload)
        assert res.status_code == 200
        assert res.json()["priority"] == "normal"
        assert res.json()["threshold_used"] == 0.70

    # Case 2: score 0.60 with threshold 0.50 -> high
    monkeypatch.setenv("PRIORITY_THRESHOLD", "0.50")
    with TestClient(app) as client:
        app.state.model = FixedScoreModel(0.60)
        res = client.post("/v1/predict", json=payload)
        assert res.status_code == 200
        assert res.json()["priority"] == "high"
        assert res.json()["threshold_used"] == 0.50

    # Case 3: score equals threshold 0.70 -> high
    monkeypatch.setenv("PRIORITY_THRESHOLD", "0.70")
    with TestClient(app) as client:
        app.state.model = FixedScoreModel(0.70)
        res = client.post("/v1/predict", json=payload)
        assert res.status_code == 200
        assert res.json()["priority"] == "high"
        assert res.json()["threshold_used"] == 0.70

    # Case 4: threshold 1.20 -> clear configuration error (not 200 and no silent fallback)
    monkeypatch.setenv("PRIORITY_THRESHOLD", "1.20")
    with TestClient(app) as client:
        res = client.post("/v1/predict", json=payload)
        assert res.status_code >= 400
        assert "priority" not in res.json()
