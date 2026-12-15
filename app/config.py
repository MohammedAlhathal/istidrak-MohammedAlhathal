from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path


class ConfigurationError(ValueError):
    """Raised when runtime configuration values are invalid."""


def _parse_threshold(raw_value: str | None) -> float:
    if raw_value is None or raw_value.strip() == "":
        return 0.70

    cleaned = raw_value.strip()
    try:
        threshold = float(cleaned)
    except ValueError as exc:
        raise ConfigurationError(
            f"Invalid PRIORITY_THRESHOLD '{raw_value}': expected a numeric value between 0 and 1."
        ) from exc

    if math.isnan(threshold) or math.isinf(threshold) or not (0.0 <= threshold <= 1.0):
        raise ConfigurationError(
            f"Invalid PRIORITY_THRESHOLD '{raw_value}': value must be within the range [0, 1]."
        )

    return threshold


@dataclass(frozen=True)
class Settings:
    app_env: str
    model_version: str
    model_path: Path
    priority_threshold: float

    @classmethod
    def from_env(cls) -> Settings:
        app_env = os.getenv("APP_ENV", "development").strip() or "development"
        model_version = os.getenv("MODEL_VERSION", "synthetic-lr-v1").strip() or "synthetic-lr-v1"
        raw_model_path = os.getenv("MODEL_PATH", "model/artifacts/model.joblib").strip()
        if not raw_model_path:
            raise ConfigurationError("Invalid MODEL_PATH: path must not be empty.")

        priority_threshold = _parse_threshold(os.getenv("PRIORITY_THRESHOLD"))
        return cls(
            app_env=app_env,
            model_version=model_version,
            model_path=Path(raw_model_path),
            priority_threshold=priority_threshold,
        )
