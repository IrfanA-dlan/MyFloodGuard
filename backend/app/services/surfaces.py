"""Precomputed slices of the three-input flood-risk control surface.

A full-resolution surface is slow to compute on every request (each grid
point costs one fuzzy evaluation), so ``scripts/precompute_surface.py``
writes the slices to ``backend/app/data/surfaces.json`` and the API serves
that cache.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

import numpy as np

from ..core import AdvisorEngine
from .variables import VARIABLE_INFO

from src.fuzzy_advisor import VARIABLE_RANGES  # noqa: E402

SURFACE_POINTS = 21
SURFACE_CACHE_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "surfaces.json"
)

SURFACE_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "rainfall-water",
        "title": "Rainfall intensity vs water level",
        "x": "rainfall_intensity",
        "y": "water_level",
        "fixed": {"cumulative_rain": 60.0},
    },
    {
        "id": "rainfall-cumulative",
        "title": "Rainfall intensity vs 3-hour rainfall",
        "x": "rainfall_intensity",
        "y": "cumulative_rain",
        "fixed": {"water_level": 60.0},
    },
    {
        "id": "cumulative-water",
        "title": "3-hour rainfall vs water level",
        "x": "cumulative_rain",
        "y": "water_level",
        "fixed": {"rainfall_intensity": 20.0},
    },
)


def _axis_values(key: str) -> list[float]:
    lower, upper = VARIABLE_RANGES[key]
    return [
        round(float(value), 4)
        for value in np.linspace(lower, upper, SURFACE_POINTS)
    ]


def compute_surfaces(engine: AdvisorEngine) -> dict[str, Any]:
    """Evaluate every grid point of every surface slice through the core."""

    surfaces = []
    for spec in SURFACE_SPECS:
        x_key, y_key = spec["x"], spec["y"]
        x_values = _axis_values(x_key)
        y_values = _axis_values(y_key)
        z_rows: list[list[float]] = []
        for y_value in y_values:
            row: list[float] = []
            for x_value in x_values:
                inputs = dict(spec["fixed"])
                inputs[x_key] = x_value
                inputs[y_key] = y_value
                result = engine.evaluate(
                    inputs["rainfall_intensity"],
                    inputs["cumulative_rain"],
                    inputs["water_level"],
                )
                row.append(round(float(result.score), 4))
            z_rows.append(row)
        surfaces.append(
            {
                "id": spec["id"],
                "title": spec["title"],
                "x": {
                    "key": x_key,
                    **VARIABLE_INFO[x_key],
                    "values": x_values,
                },
                "y": {
                    "key": y_key,
                    **VARIABLE_INFO[y_key],
                    "values": y_values,
                },
                "fixed": [
                    {"key": key, **VARIABLE_INFO[key], "value": value}
                    for key, value in spec["fixed"].items()
                ],
                "z": z_rows,
            }
        )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "points_per_axis": SURFACE_POINTS,
        "resolution": engine.advisor.resolution,
        "surfaces": surfaces,
    }


def load_surfaces() -> dict[str, Any] | None:
    """Return the cached surfaces, or ``None`` when not generated yet."""

    if not SURFACE_CACHE_PATH.exists():
        return None
    return json.loads(SURFACE_CACHE_PATH.read_text(encoding="utf-8"))
