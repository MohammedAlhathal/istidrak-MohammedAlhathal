from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

DEFAULT_FEATURES = ["delay_hours", "failed_delivery_attempts", "alternative_available"]


@dataclass
class LoadedModel:
    pipeline: Any
    model_version: str
    features: list[str]

    def predict_score(
        self,
        delay_hours: float,
        failed_delivery_attempts: int,
        alternative_available: bool,
    ) -> float:
        row = pd.DataFrame(
            [
                {
                    "delay_hours": float(delay_hours),
                    "failed_delivery_attempts": int(failed_delivery_attempts),
                    "alternative_available": int(bool(alternative_available)),
                }
            ],
            columns=self.features,
        )
        probabilities = self.pipeline.predict_proba(row)
        score = float(probabilities[0][1])
        return max(0.0, min(1.0, score))


def load_model_artifact(model_path: Path, fallback_version: str = "synthetic-lr-v1") -> LoadedModel:
    if not model_path.exists() or not model_path.is_file():
        raise FileNotFoundError(f"Model artifact not found at '{model_path}'.")

    payload = joblib.load(model_path)
    if isinstance(payload, dict) and "pipeline" in payload:
        pipeline = payload["pipeline"]
        version = str(payload.get("model_version", fallback_version))
        features = list(payload.get("features", DEFAULT_FEATURES))
    else:
        pipeline = payload
        version = fallback_version
        features = list(DEFAULT_FEATURES)

    return LoadedModel(pipeline=pipeline, model_version=version, features=features)
