"""Single and batch fuzzy evaluation endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from ..dependencies import EngineDep
from ..errors import ApiFieldError
from ..schemas import (
    BatchEvaluateRequest,
    BatchEvaluateResponse,
    EvaluateRequest,
    EvaluateResponse,
    parse_batch_rows,
)

router = APIRouter(tags=["evaluation"])


@router.post("/evaluate", response_model=EvaluateResponse)
def evaluate(payload: EvaluateRequest, engine: EngineDep) -> EvaluateResponse:
    """Run the frozen fuzzy core for one input triplet."""

    try:
        result = engine.evaluate(
            payload.rainfall_intensity,
            payload.cumulative_rain,
            payload.water_level,
        )
    except ValueError as exc:  # Defensive: Pydantic mirrors the core contract.
        raise ApiFieldError([{"field": "input", "message": str(exc)}]) from exc
    return EvaluateResponse.from_result(result)


@router.post("/evaluate/batch", response_model=BatchEvaluateResponse)
def evaluate_batch(
    payload: BatchEvaluateRequest,
    engine: EngineDep,
) -> BatchEvaluateResponse:
    """Run the core for up to ``MAX_BATCH_ROWS`` rows in order."""

    triples = parse_batch_rows(payload.rows)
    if not triples:
        return BatchEvaluateResponse(results=[])
    try:
        results = engine.evaluate_many(triples)
    except ValueError as exc:
        raise ApiFieldError([{"field": "rows", "message": str(exc)}]) from exc
    return BatchEvaluateResponse(
        results=[EvaluateResponse.from_result(result) for result in results]
    )
