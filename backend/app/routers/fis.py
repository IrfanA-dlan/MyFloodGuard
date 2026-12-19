"""Read-only FIS data for the explanation and visualisation pages."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from ..dependencies import EngineDep
from ..errors import ApiFieldError
from ..schemas import EvaluateRequest
from ..services.fis_data import (
    build_activation,
    build_memberships,
    build_rules,
)
from ..services.surfaces import load_surfaces

router = APIRouter(prefix="/fis", tags=["fis"])


@router.get("/memberships")
def memberships(
    engine: EngineDep,
    points: int = Query(default=201, ge=21, le=1001),
) -> dict[str, Any]:
    """Downsampled membership-function curves from the exposed FIS objects."""

    return build_memberships(engine, points=points)


@router.get("/rules")
def rules(engine: EngineDep) -> dict[str, Any]:
    """The 36-rule knowledge base in deterministic order."""

    return build_rules(engine)


@router.post("/activation")
def activation(
    payload: EvaluateRequest,
    engine: EngineDep,
    points: int = Query(default=201, ge=21, le=1001),
) -> dict[str, Any]:
    """Memberships, rule firing strengths and aggregated output set."""

    try:
        return build_activation(
            engine,
            payload.rainfall_intensity,
            payload.cumulative_rain,
            payload.water_level,
            points=points,
        )
    except ValueError as exc:  # Defensive: Pydantic mirrors the core contract.
        raise ApiFieldError([{"field": "input", "message": str(exc)}]) from exc


@router.get("/surface")
def surface() -> dict[str, Any]:
    """Cached two-input slices of the control surface."""

    payload = load_surfaces()
    if payload is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Control-surface cache has not been generated. "
                "Run backend/scripts/precompute_surface.py."
            ),
        )
    return payload
