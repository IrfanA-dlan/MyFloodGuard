"""Historical backtest endpoints backed by the data teammate's files."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from ..dependencies import EngineDep
from ..services.backtest import (
    BacktestDataError,
    get_event_series,
    list_events,
)

router = APIRouter(prefix="/backtest", tags=["backtest"])


@router.get("/events")
def backtest_events() -> dict[str, Any]:
    """Available historical events (empty list when no data exists yet)."""

    try:
        events = list_events()
    except BacktestDataError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"events": events}


@router.get("/events/{event_id}")
def backtest_event(event_id: str, engine: EngineDep) -> dict[str, Any]:
    """Scored time series for one event."""

    try:
        payload = get_event_series(event_id, engine)
    except BacktestDataError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if payload is None:
        raise HTTPException(
            status_code=404,
            detail=f"Backtest event '{event_id}' was not found.",
        )
    return payload
