from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.config import ConfigurationError, Settings
from app.model_loader import LoadedModel, load_model_artifact
from app.schemas import HealthResponse, ReadyResponse, TriageRequest, TriageResponse
from app.triage import decide_priority


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        settings = Settings.from_env()
    except ConfigurationError as exc:
        app.state.config_error = str(exc)
        app.state.settings = None
        app.state.model = None
        yield
        return

    app.state.config_error = None
    app.state.settings = settings
    try:
        app.state.model = load_model_artifact(
            model_path=settings.model_path,
            fallback_version=settings.model_version,
        )
    except Exception as exc:
        app.state.model = None
        app.state.model_error = str(exc)
    else:
        app.state.model_error = None

    yield


app = FastAPI(title="Istidrak Triage API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(ConfigurationError)
async def configuration_error_handler(request: Request, exc: ConfigurationError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": f"Configuration error: {exc}"},
    )


@app.get("/health", response_model=HealthResponse, status_code=status.HTTP_200_OK)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/ready", response_model=ReadyResponse)
def ready(request: Request) -> ReadyResponse | JSONResponse:
    config_error = getattr(request.app.state, "config_error", None)
    if config_error:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "model_loaded": False,
                "model_version": "unavailable",
                "detail": f"Configuration error: {config_error}",
            },
        )

    settings: Settings | None = getattr(request.app.state, "settings", None)
    model: LoadedModel | None = getattr(request.app.state, "model", None)
    model_version = settings.model_version if settings else "synthetic-lr-v1"

    if model is None:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "model_loaded": False,
                "model_version": model_version,
                "detail": "Model is not loaded.",
            },
        )

    return ReadyResponse(
        status="ready",
        model_loaded=True,
        model_version=model.model_version,
    )


@app.post("/v1/predict", response_model=TriageResponse, status_code=status.HTTP_200_OK)
def predict(payload: TriageRequest, request: Request) -> TriageResponse:
    config_error = getattr(request.app.state, "config_error", None)
    if config_error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Configuration error: {config_error}",
        )

    settings: Settings | None = getattr(request.app.state, "settings", None)
    model: LoadedModel | None = getattr(request.app.state, "model", None)

    if settings is None or model is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service is not ready: model is unavailable.",
        )

    score = model.predict_score(
        delay_hours=payload.delay_hours,
        failed_delivery_attempts=payload.failed_delivery_attempts,
        alternative_available=payload.alternative_available,
    )
    priority = decide_priority(score=score, threshold=settings.priority_threshold)

    return TriageResponse(
        priority=priority,
        score=round(score, 6),
        model_version=model.model_version,
        threshold_used=settings.priority_threshold,
    )
