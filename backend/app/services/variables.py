"""Display metadata for the four FIS variables."""

from __future__ import annotations

VARIABLE_INFO: dict[str, dict[str, str]] = {
    "rainfall_intensity": {
        "label": "Rainfall intensity",
        "unit": "mm/h",
        "role": "input",
        "description": "Rain falling during the current hour.",
    },
    "cumulative_rain": {
        "label": "3-hour rainfall",
        "unit": "mm",
        "role": "input",
        "description": "Total rain over the past 3 hours, including the current hour.",
    },
    "water_level": {
        "label": "Water level",
        "unit": "%",
        "role": "input",
        "description": (
            "River or drain level as a percentage of the normal-to-danger range."
        ),
    },
    "flood_risk": {
        "label": "Flood risk score",
        "unit": "score",
        "role": "output",
        "description": "Crisp centroid score on a 0-100 scale.",
    },
}

INPUT_KEYS: tuple[str, str, str] = (
    "rainfall_intensity",
    "cumulative_rain",
    "water_level",
)
