"""Read-only FIS metadata for charts, derived from the core's exposed handles.

Nothing here re-implements the knowledge base: membership curves come from
the advisor's ``Antecedent`` / ``Consequent`` objects, rule metadata from the
public ``RULE_TABLE``, and evaluation results from ``advisor.evaluate``.
Rule firing strengths and the aggregated output curve are visualisation
helpers computed from those exposed membership arrays.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..core import AdvisorEngine, FloodRiskAdvisor
from .variables import INPUT_KEYS, VARIABLE_INFO

from src.fuzzy_advisor import (  # noqa: E402
    MEMBERSHIP_FUNCTIONS,
    RULE_TABLE,
    VARIABLE_RANGES,
)

VARIABLE_ORDER: tuple[str, ...] = (
    "rainfall_intensity",
    "cumulative_rain",
    "water_level",
    "flood_risk",
)


def _sample_indices(length: int, points: int) -> np.ndarray:
    points = max(2, min(points, length))
    return np.unique(np.linspace(0, length - 1, points).round().astype(int))


def build_memberships(engine: AdvisorEngine, points: int = 201) -> dict[str, Any]:
    """Return downsampled membership curves for all four variables."""

    advisor = engine.advisor
    variables: dict[str, Any] = {}
    for key in VARIABLE_ORDER:
        variable = getattr(advisor, key)
        universe = np.asarray(variable.universe, dtype=float)
        indices = _sample_indices(len(universe), points)
        x_values = [round(float(value), 4) for value in universe[indices]]
        specs = MEMBERSHIP_FUNCTIONS[key]
        terms = []
        for term_name, (kind, params) in specs.items():
            mf = np.asarray(variable[term_name].mf, dtype=float)
            terms.append(
                {
                    "name": term_name,
                    "kind": kind,
                    "params": [float(param) for param in params],
                    "y": [round(float(value), 4) for value in mf[indices]],
                }
            )
        lower, upper = VARIABLE_RANGES[key]
        variables[key] = {
            "key": key,
            "label": VARIABLE_INFO[key]["label"],
            "unit": VARIABLE_INFO[key]["unit"],
            "role": VARIABLE_INFO[key]["role"],
            "description": VARIABLE_INFO[key]["description"],
            "range": [lower, upper],
            "term_names": list(specs),
            "x": x_values,
            "terms": terms,
        }
    return {
        "resolution": advisor.resolution,
        "plot_points": len(next(iter(variables.values()))["x"]),
        "variables": variables,
    }


def build_rules(engine: AdvisorEngine) -> dict[str, Any]:
    """Return the 36 rules as structured records in deterministic order."""

    advisor = engine.advisor
    rules = []
    for index, ((rainfall, cumulative, water), risk) in enumerate(
        RULE_TABLE.items()
    ):
        rules.append(
            {
                "id": f"R{index + 1:02d}",
                "label": advisor.rules[index].label,
                "rainfall": rainfall,
                "cumulative": cumulative,
                "water": water,
                "risk": risk,
            }
        )
    return {"count": len(rules), "rules": rules}


def _term_degrees(variable: Any, value: float) -> dict[str, float]:
    universe = np.asarray(variable.universe, dtype=float)
    degrees: dict[str, float] = {}
    for term in variable.terms:
        mf = np.asarray(variable[term].mf, dtype=float)
        degrees[term] = float(np.interp(value, universe, mf))
    return degrees


def _compute_activation(
    advisor: FloodRiskAdvisor,
    rainfall_intensity: float,
    cumulative_rain: float,
    water_level: float,
    points: int,
) -> dict[str, Any]:
    result = advisor.evaluate(rainfall_intensity, cumulative_rain, water_level)

    degrees = {
        "rainfall_intensity": _term_degrees(
            advisor.rainfall_intensity, rainfall_intensity
        ),
        "cumulative_rain": _term_degrees(advisor.cumulative_rain, cumulative_rain),
        "water_level": _term_degrees(advisor.water_level, water_level),
    }

    output_variable = advisor.flood_risk
    output_universe = np.asarray(output_variable.universe, dtype=float)
    aggregated_terms = {
        term: np.zeros_like(output_universe) for term in output_variable.terms
    }

    rules = []
    for index, ((rainfall_term, cumulative_term, water_term), risk_term) in enumerate(
        RULE_TABLE.items()
    ):
        strength = float(
            min(
                degrees["rainfall_intensity"][rainfall_term],
                degrees["cumulative_rain"][cumulative_term],
                degrees["water_level"][water_term],
            )
        )
        rules.append(
            {
                "id": f"R{index + 1:02d}",
                "label": advisor.rules[index].label,
                "rainfall": rainfall_term,
                "cumulative": cumulative_term,
                "water": water_term,
                "risk": risk_term,
                "firing_strength": round(strength, 6),
            }
        )
        if strength > 0.0:
            mf = np.asarray(output_variable[risk_term].mf, dtype=float)
            clipped = np.minimum(strength, mf)
            np.maximum(aggregated_terms[risk_term], clipped, out=aggregated_terms[risk_term])

    aggregate = np.zeros_like(output_universe)
    for values in aggregated_terms.values():
        np.maximum(aggregate, values, out=aggregate)

    indices = _sample_indices(len(output_universe), points)
    x_values = [round(float(value), 3) for value in output_universe[indices]]

    return {
        "inputs": {
            "rainfall_intensity": rainfall_intensity,
            "cumulative_rain": cumulative_rain,
            "water_level": water_level,
        },
        "memberships": {
            key: [
                {"term": term, "degree": round(degree, 6)}
                for term, degree in degrees[key].items()
            ]
            for key in INPUT_KEYS
        },
        "rules": rules,
        "output": {
            "x": x_values,
            "aggregate": [round(float(value), 4) for value in aggregate[indices]],
            "terms": [
                {
                    "term": term,
                    "y": [
                        round(float(value), 4)
                        for value in aggregated_terms[term][indices]
                    ],
                }
                for term in output_variable.terms
            ],
        },
        "result": result.as_dict(),
    }


def build_activation(
    engine: AdvisorEngine,
    rainfall_intensity: float,
    cumulative_rain: float,
    water_level: float,
    points: int = 201,
) -> dict[str, Any]:
    """Evaluate once and expose the memberships, rule firings and output set."""

    return engine.locked(
        lambda advisor: _compute_activation(
            advisor,
            rainfall_intensity,
            cumulative_rain,
            water_level,
            points,
        )
    )
