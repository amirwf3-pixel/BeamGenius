"""FastAPI application for the BeamGenius V1 Web API."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.encoders import jsonable_encoder

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from beamgenius.report import SCHEMA_VERSION  # noqa: E402

from .adapter import run_design_request  # noqa: E402
from .schemas import (  # noqa: E402
    DesignRequest,
    DesignResponse,
    HealthResponse,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="BeamGenius V1 Web API",
    description=(
        "Deterministic Mabhas 9 beam-design API exposing the frozen "
        "BeamGenius V1 engineering engine. Engineering outcomes are returned "
        "as canonical report data; they are not HTTP errors."
    ),
    version="1.0.0",
)


def _json_safe(value: Any) -> Any:
    """Keep 422 payloads strict-JSON when the rejected input is non-finite.

    A raw ``NaN`` / ``Infinity`` / ``-Infinity`` literal in the request body
    is accepted by Python's JSON parser and reaches the schema as a non-finite
    float. Pydantic rejects it correctly, but the default 422 handler echoes
    the rejected ``input`` value back, and Starlette renders the payload with
    ``json.dumps(allow_nan=False)`` — which crashes on the echoed non-finite
    value and turns a clean 422 into an unhandled 500. Replacing the
    non-finite numbers with their literal names keeps the payload both
    JSON-compliant and informative.
    """
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


@app.exception_handler(RequestValidationError)
async def _request_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """FastAPI's default 422 handler, with non-finite echoed inputs sanitized."""
    return JSONResponse(
        status_code=422,
        content={"detail": jsonable_encoder(_json_safe(exc.errors()))},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Return a generic 500 payload without exposing internal tracebacks."""
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/", include_in_schema=False)
def landing_page() -> FileResponse:
    """Serve the product landing page shell."""
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html")


@app.get("/app", include_in_schema=False)
def web_application() -> FileResponse:
    """Serve the BeamGenius web application shell."""
    return FileResponse(STATIC_DIR / "app.html", media_type="text/html")


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Return a simple service-health response."""
    return HealthResponse(report_schema_version=SCHEMA_VERSION)


@app.post("/api/design", response_model=DesignResponse)
def design(request: DesignRequest) -> DesignResponse:
    """Validate inputs, run the frozen engine, and return canonical reports.

    Engineering outcomes such as PASS, FAIL, UNVERIFIED_RULE_BLOCKED,
    PROVISIONAL, and NOT_FINALIZABLE are normal 200 report data.
    """
    return run_design_request(request)


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
