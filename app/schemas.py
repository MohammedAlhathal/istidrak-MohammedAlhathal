from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt


class TriageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delay_hours: float = Field(..., ge=0.0, le=168.0)
    failed_delivery_attempts: StrictInt = Field(..., ge=0, le=10)
    alternative_available: StrictBool


class TriageResponse(BaseModel):
    priority: Literal["normal", "high"]
    score: float = Field(..., ge=0.0, le=1.0)
    model_version: str
    threshold_used: float = Field(..., ge=0.0, le=1.0)


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ReadyResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    model_loaded: bool
    model_version: str
