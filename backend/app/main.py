"""FastAPI application entry point.

Run from the project root:

    .\\.venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --reload --port 8020
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .core import AdvisorEngine
from .errors import ApiFieldError
from .routers import backtest, evaluate, fis, meta
from .schemas import MAX_BATCH_ROWS

# With no explicit configuration, allow any local dev origin such as
# http://localhost:3000 (or the next free port when 3000 is already in use).
DEFAULT_CORS_ORIGIN_REGEX = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Build and validate the fuzzy core once for the lifetime of the server.
    app.state.engine = AdvisorEngine()
    yield


def format_validation_errors(exc: RequestValidationError) -> list[dict[str, str]]:
    """Flatten FastAPI/Pydantic errors to ``[{field, message}]``."""

    formatted: list[dict[str, str]] = []
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", [])]
        if location and location[0] in {"body", "query", "path", "header", "cookie"}:
            location = location[1:]
        field = ".".join(location) or "body"

        error_type = error.get("type", "")
        message = error.get("msg", "Invalid value")
        context = error.get("ctx") or {}
        if context.get("error") is not None:
            message = str(context["error"])
        elif context.get("reason") is not None:
            message = str(context["reason"])

        if error_type == "missing":
            message = f"{field}: field required"
        elif error_type == "json_invalid":
            field = "body"
            message = "Request body must be valid JSON"
        elif error_type == "too_long" and field == "rows":
            message = f"rows: at most {MAX_BATCH_ROWS} rows per request"

        formatted.append({"field": field, "message": message})
    return formatted


def create_app() -> FastAPI:
    app = FastAPI(
        title="MyFloodGuard API",
        version="1.0.0",
        description=(
            "FastAPI wrapper around the frozen Mamdani fuzzy core for the "
            "Urban Flash Flood Risk Advisor."
        ),
        lifespan=lifespan,
    )

    configured_origins = os.environ.get("FLOODGUARD_CORS_ORIGINS", "").strip()
    if configured_origins:
        cors_origin_options: dict[str, object] = {
            "allow_origins": [
                origin.strip()
                for origin in configured_origins.split(",")
                if origin.strip()
            ]
        }
    else:
        cors_origin_options = {"allow_origin_regex": DEFAULT_CORS_ORIGIN_REGEX}
    app.add_middleware(
        CORSMiddleware,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        **cors_origin_options,
    )

    app.include_router(meta.router, prefix="/api")
    app.include_router(evaluate.router, prefix="/api")
    app.include_router(fis.router, prefix="/api")
    app.include_router(backtest.router, prefix="/api")

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": format_validation_errors(exc)},
        )

    @app.exception_handler(ApiFieldError)
    async def api_field_error_handler(
        request: Request, exc: ApiFieldError
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": exc.detail})

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "service": "MyFloodGuard API",
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()
