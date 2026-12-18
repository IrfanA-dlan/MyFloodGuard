"""Urban Flash Flood Risk Advisor core package."""

from .fuzzy_advisor import (
    FloodRiskAdvisor,
    RiskResult,
    TIER_ADVISORIES,
    TIER_CODES,
    TIER_DEFINITIONS,
    classify_score,
)

__all__ = [
    "FloodRiskAdvisor",
    "RiskResult",
    "TIER_ADVISORIES",
    "TIER_CODES",
    "TIER_DEFINITIONS",
    "classify_score",
]
