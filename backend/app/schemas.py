"""Pydantic request/response models bounded by the core's own constants.

The numeric contract mirrors ``src/fuzzy_advisor.py`` so the API rejects the
same values as the core (booleans, strings, non-finite numbers, out-of-range
values) with the same field-specific wording.
"""

from __future__ import annotations

import math
from numbers import Real
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .core import PROJECT_ROOT  # noqa: F401  (ensures project root on sys.path)
from .errors import ApiFieldError

from src.fuzzy_advisor import VARIABLE_RANGES, RiskResult  # noqa: E402

INPUT_KEYS: tuple[str, str, str] = (
    "rainfall_intensity",
    "cumulative_rain",
    "water_level",
)
MAX_BATCH_ROWS = 100

_RAIN_LOWER, _RAIN_UPPER = VARIABLE_RANGES["rainfall_intensity"]
_CUM_LOWER, _CUM_UPPER = VARIABLE_RANGES["cumulative_rain"]
_WATER_LOWER, _WATER_UPPER = VARIABLE_RANGES["water_level"]


def _validated_number(field_name: str, value: object) -> float:
    """Validate one value with the same rules and wording as the core."""

    lower, upper = VARIABLE_RANGES[field_name]
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(
            f"{field_name} must be a real number in [{lower:g}, {upper:g}]; "
            f"got {value!r}"
        )
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(
            f"{field_name} must be finite and in [{lower:g}, {upper:g}]; "
            f"got {value!r}"
        )
    if not lower <= number <= upper:
        raise ValueError(
            f"{field_name} must be in [{lower:g}, {upper:g}] inclusive; "
            f"got {number:g}"
        )
    return number


class EvaluateRequest(BaseModel):
    """The three crisp inputs required by the fuzzy core."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "rainfall_intensity": 20.0,
                "cumulative_rain": 60.0,
                "water_level": 95.0,
            }
        },
    )

    rainfall_intensity: float = Field(
        ge=_RAIN_LOWER,
        le=_RAIN_UPPER,
        description=(
            "Rainfall intensity in mm/h for the current hour "
            f"({_RAIN_LOWER:g} to {_RAIN_UPPER:g})."
        ),
    )
    cumulative_rain: float = Field(
        ge=_CUM_LOWER,
        le=_CUM_UPPER,
        description=(
            "Trailing 3-hour rainfall in mm, including the current hour "
            f"({_CUM_LOWER:g} to {_CUM_UPPER:g})."
        ),
    )
    water_level: float = Field(
        ge=_WATER_LOWER,
        le=_WATER_UPPER,
        description=(
            "Normalised water level as % of the normal-to-danger range "
            f"({_WATER_LOWER:g} to {_WATER_UPPER:g})."
        ),
    )

    @field_validator("rainfall_intensity", mode="before")
    @classmethod
    def _check_rainfall(cls, value: object) -> float:
        return _validated_number("rainfall_intensity", value)

    @field_validator("cumulative_rain", mode="before")
    @classmethod
    def _check_cumulative(cls, value: object) -> float:
        return _validated_number("cumulative_rain", value)

    @field_validator("water_level", mode="before")
    @classmethod
    def _check_water(cls, value: object) -> float:
        return _validated_number("water_level", value)


class EvaluateResponse(BaseModel):
    """Result of one fuzzy evaluation (score is not rounded)."""

    score: float = Field(description="Full-precision centroid risk score in [0, 100].")
    tier: str = Field(description="One of SAFE, WATCH, ALERT, WARNING, SEVERE.")
    advisory: str = Field(description="Deterministic advisory text for the tier.")

    @classmethod
    def from_result(cls, result: RiskResult) -> "EvaluateResponse":
        return cls(**result.as_dict())


class BatchEvaluateRequest(BaseModel):
    """Up to ``MAX_BATCH_ROWS`` input rows."""

    model_config = ConfigDict(extra="forbid")

    rows: list[Any] = Field(
        default_factory=list,
        max_length=MAX_BATCH_ROWS,
        description=(
            "Rows of [rainfall_intensity, cumulative_rain, water_level]; "
            f"at most {MAX_BATCH_ROWS} rows per request."
        ),
    )


class BatchEvaluateResponse(BaseModel):
    """Results in the same order as the request rows."""

    results: list[EvaluateResponse]


def parse_batch_rows(rows: list[Any]) -> list[tuple[float, float, float]]:
    """Validate batch rows and return numeric triples."""

    parsed: list[tuple[float, float, float]] = []
    for index, row in enumerate(rows):
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise ApiFieldError(
                [
                    {
                        "field": f"rows[{index}]",
                        "message": (
                            f"rows[{index}] must be an iterable of exactly three "
                            "values (rainfall_intensity, cumulative_rain, "
                            "water_level)"
                        ),
                    }
                ]
            )

        values: list[float] = []
        errors: list[dict[str, str]] = []
        for name, raw in zip(INPUT_KEYS, row, strict=True):
            try:
                values.append(_validated_number(name, raw))
            except ValueError as exc:
                errors.append(
                    {
                        "field": f"rows[{index}].{name}",
                        "message": f"rows[{index}]: {exc}",
                    }
                )
        if errors:
            raise ApiFieldError(errors)
        parsed.append((values[0], values[1], values[2]))
    return parsed
