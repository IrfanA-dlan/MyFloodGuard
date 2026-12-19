"""Health check and public configuration metadata."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ..dependencies import EngineDep
from ..scenarios import SCENARIOS
from ..services.variables import INPUT_KEYS, VARIABLE_INFO

from src.fuzzy_advisor import TIER_DEFINITIONS, VARIABLE_RANGES  # noqa: E402

router = APIRouter(tags=["system"])

DISCLAIMER = (
    "Advisory model only. This tool is a WID3007 Fuzzy Logic course project: "
    "a high score does not guarantee a flood will occur. Always follow "
    "official JPS and MKN advisories."
)
INFERENCE_SUMMARY = "Mamdani inference (min-max) with centroid defuzzification"


@router.get("/health")
def health(engine: EngineDep) -> dict[str, Any]:
    advisor = engine.advisor
    return {
        "status": "ok",
        "rules": len(advisor.rules),
        "resolution": advisor.resolution,
    }


@router.get("/meta")
def meta(engine: EngineDep) -> dict[str, Any]:
    """Everything the frontend needs so it hardcodes no model thresholds."""

    advisor = engine.advisor

    tiers: list[dict[str, Any]] = []
    lower_bound = 0.0
    for tier in TIER_DEFINITIONS:
        tiers.append(
            {
                "code": tier.code,
                "lower_bound": lower_bound,
                "upper_bound": tier.upper_bound,
                "advisory": tier.advisory,
            }
        )
        lower_bound = tier.upper_bound

    inputs: list[dict[str, Any]] = []
    for key in INPUT_KEYS:
        lower, upper = VARIABLE_RANGES[key]
        inputs.append(
            {
                "key": key,
                "label": VARIABLE_INFO[key]["label"],
                "unit": VARIABLE_INFO[key]["unit"],
                "description": VARIABLE_INFO[key]["description"],
                "min": lower,
                "max": upper,
                "step": 1.0,
            }
        )

    # Effective centroid span (the core's shoulder sets keep scores away
    # from the 0 and 100 endpoints).
    lowest = engine.evaluate(0.0, 0.0, 0.0)
    highest = engine.evaluate(100.0, 150.0, 120.0)
    output_lower, output_upper = VARIABLE_RANGES["flood_risk"]

    return {
        "title": "Urban Flash Flood Risk Advisor",
        "subtitle": "Fuzzy-logic advisory tool for urban flash-flood risk in Malaysia",
        "inference": INFERENCE_SUMMARY,
        "resolution": advisor.resolution,
        "rule_count": len(advisor.rules),
        "inputs": inputs,
        "output": {
            "key": "flood_risk",
            "label": VARIABLE_INFO["flood_risk"]["label"],
            "min": output_lower,
            "max": output_upper,
            "unit": "score",
        },
        "effective_score_range": {
            "min": round(float(lowest.score), 2),
            "max": round(float(highest.score), 2),
        },
        "tiers": tiers,
        "scenarios": [dict(scenario) for scenario in SCENARIOS],
        "disclaimer": DISCLAIMER,
    }
