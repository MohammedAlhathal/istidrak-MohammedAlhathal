from __future__ import annotations

import math
from typing import Literal


def decide_priority(score: float, threshold: float = 0.70) -> Literal["normal", "high"]:
    if math.isnan(score) or math.isinf(score) or not (0.0 <= score <= 1.0):
        raise ValueError(f"Invalid score '{score}': must be within [0, 1].")
    if math.isnan(threshold) or math.isinf(threshold) or not (0.0 <= threshold <= 1.0):
        raise ValueError(f"Invalid threshold '{threshold}': must be within [0, 1].")
    return "high" if score >= threshold else "normal"
