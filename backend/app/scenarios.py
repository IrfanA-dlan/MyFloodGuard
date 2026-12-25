"""Calibrated demonstration scenarios (mirrors ``examples/core_usage.py``)."""

from __future__ import annotations

from typing import Any

SCENARIOS: tuple[dict[str, Any], ...] = (
    {
        "id": "dry-day",
        "name": "Dry day, normal drains",
        "rainfall_intensity": 0.0,
        "cumulative_rain": 0.0,
        "water_level": 10.0,
        "expected_tier": "SAFE",
    },
    {
        "id": "light-rain-normal",
        "name": "Light rain, normal drains",
        "rainfall_intensity": 5.0,
        "cumulative_rain": 15.0,
        "water_level": 25.0,
        "expected_tier": "SAFE",
    },
    {
        "id": "watch-boundary",
        "name": "Watch boundary",
        "rainfall_intensity": 10.0,
        "cumulative_rain": 30.0,
        "water_level": 45.0,
        "expected_tier": "WATCH",
    },
    {
        "id": "light-rain-critical",
        "name": "Light rain, critical drains",
        "rainfall_intensity": 5.0,
        "cumulative_rain": 15.0,
        "water_level": 100.0,
        "expected_tier": "WARNING",
    },
    {
        "id": "moderate-rain-critical",
        "name": "Moderate rain, critical drains",
        "rainfall_intensity": 20.0,
        "cumulative_rain": 60.0,
        "water_level": 95.0,
        "expected_tier": "WARNING",
    },
    {
        "id": "prolonged-moderate-elevated",
        "name": "Prolonged moderate, elevated",
        "rainfall_intensity": 25.0,
        "cumulative_rain": 90.0,
        "water_level": 70.0,
        "expected_tier": "WARNING",
    },
    {
        "id": "cloudburst-normal",
        "name": "Cloudburst, normal drains",
        "rainfall_intensity": 85.0,
        "cumulative_rain": 60.0,
        "water_level": 20.0,
        "expected_tier": "SEVERE",
    },
    {
        "id": "all-max",
        "name": "All inputs at maximum",
        "rainfall_intensity": 100.0,
        "cumulative_rain": 150.0,
        "water_level": 120.0,
        "expected_tier": "SEVERE",
    },
    {
        "id": "light-rain-below-danger",
        "name": "Light rain, high water below danger",
        "rainfall_intensity": 5.0,
        "cumulative_rain": 15.0,
        "water_level": 90.0,
        "expected_tier": "ALERT",
    },
)
