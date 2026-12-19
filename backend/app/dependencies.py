"""Shared FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from .core import AdvisorEngine


def get_engine(request: Request) -> AdvisorEngine:
    """Return the advisor engine created during application startup."""

    return request.app.state.engine


EngineDep = Annotated[AdvisorEngine, Depends(get_engine)]
