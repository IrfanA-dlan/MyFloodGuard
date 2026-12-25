"""Core Mamdani fuzzy inference system for the Urban Flash Flood Risk Advisor.

This module owns the fuzzy knowledge base, Mamdani inference engine, centroid
defuzzification, and crisp risk-tier post-processing. It performs no data
fetching, river-level normalisation, plotting, file I/O, or UI work.

Input contract
--------------
rainfall_intensity : float
    One-hour rainfall intensity in mm/h, inclusive range ``[0, 100]``.
cumulative_rain : float
    Trailing three-hour cumulative rainfall in mm, including the current hour,
    inclusive range ``[0, 150]``.
water_level : float
    River/drain water level as a percentage of the normal-to-danger range.
    The data layer must normalise and clip this value upstream; this core
    expects an inclusive range of ``[0, 120]``.

Invalid, non-finite, boolean, or out-of-range values raise ``ValueError``.
The core never clips inputs.

Output
------
``evaluate`` returns an immutable :class:`RiskResult` with the centroid risk
score in ``[0, 100]``, a crisp tier code, and an advisory message.
``evaluate_many`` applies the same evaluation to an iterable of input triples.

Inference
---------
Mamdani inference:
* AND = minimum (``numpy.fmin``)
* OR = maximum (``numpy.fmax``); the v1 rule base contains no OR rules
* implication = minimum, via ``scikit-fuzzy`` Mamdani rule activation
* aggregation = maximum, via the consequent's maximum accumulation method
* defuzzification = centroid of area

Thread safety
-------------
A ``FloodRiskAdvisor`` owns one reusable ``ControlSystemSimulation``. It is
not thread-safe; create a separate advisor instance per thread. The exposed
FIS objects are intended for read-only inspection (for example, plotting) and
must not be mutated by callers.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import math
from numbers import Real
from typing import Any, TypeAlias

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# ---------------------------------------------------------------------------
# Public specification constants
# ---------------------------------------------------------------------------

INPUT_NAMES: tuple[str, str, str] = (
    "rainfall_intensity",
    "cumulative_rain",
    "water_level",
)
OUTPUT_NAME = "flood_risk"

DEFAULT_RESOLUTION = 0.1
MIN_RESOLUTION = 0.01

#: Inclusive universe bounds for every variable.
VARIABLE_RANGES: dict[str, tuple[float, float]] = {
    "rainfall_intensity": (0.0, 100.0),
    "cumulative_rain": (0.0, 150.0),
    "water_level": (0.0, 120.0),
    "flood_risk": (0.0, 100.0),
}

RAINFALL_TERMS: tuple[str, ...] = ("Light", "Moderate", "Heavy", "Very_Heavy")
CUMULATIVE_TERMS: tuple[str, ...] = ("Low", "Medium", "High")
WATER_LEVEL_TERMS: tuple[str, ...] = ("Normal", "Elevated", "Critical")
RISK_TERMS: tuple[str, ...] = ("Very_Low", "Low", "Moderate", "High", "Severe")

MFKind: TypeAlias = str
MFParameters: TypeAlias = tuple[float, ...]
MFSpec: TypeAlias = tuple[MFKind, MFParameters]

#: Frozen v1 membership-function specification: variable -> term -> (kind, params).
#:
#: Input terms use trapezoids whose fully-true cores tile each universe
#: (rainfall cores: 0-10, 10-30, 30-60, 60-100; cumulative-rain cores:
#: 0-30, 30-80, 80-150; water-level cores: 0-45, 45-90, 90-120). This keeps
#: at least one term at membership 1 for every crisp input and avoids the
#: transition valleys that produced non-trivial non-monotonic centroid
#: reversals when interior input terms were triangles. The five output terms
#: form a balanced partition whose adjacent memberships sum to one.
MEMBERSHIP_FUNCTIONS: dict[str, dict[str, MFSpec]] = {
    "rainfall_intensity": {
        "Light": ("trapmf", (0.0, 0.0, 10.0, 22.0)),
        "Moderate": ("trapmf", (2.0, 10.0, 30.0, 42.0)),
        "Heavy": ("trapmf", (18.0, 30.0, 60.0, 72.0)),
        "Very_Heavy": ("trapmf", (50.0, 60.0, 100.0, 100.0)),
    },
    "cumulative_rain": {
        "Low": ("trapmf", (0.0, 0.0, 30.0, 50.0)),
        "Medium": ("trapmf", (10.0, 30.0, 80.0, 100.0)),
        "High": ("trapmf", (60.0, 80.0, 150.0, 150.0)),
    },
    "water_level": {
        "Normal": ("trapmf", (0.0, 0.0, 45.0, 65.0)),
        # A normalized level of 100% is the station's JPS Danger threshold.
        "Elevated": ("trapmf", (25.0, 45.0, 90.0, 100.0)),
        "Critical": ("trapmf", (75.0, 90.0, 120.0, 120.0)),
    },
    "flood_risk": {
        "Very_Low": ("trapmf", (0.0, 0.0, 10.0, 30.0)),
        "Low": ("trimf", (10.0, 30.0, 50.0)),
        "Moderate": ("trimf", (30.0, 50.0, 70.0)),
        "High": ("trimf", (50.0, 70.0, 90.0)),
        "Severe": ("trapmf", (70.0, 90.0, 100.0, 100.0)),
    },
}

# Approved starting knowledge base. Each row lists the risk consequences for
# Normal, Elevated, and Critical water level, in that order.
_RULE_CONCLUSIONS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("Light", "Low"): ("Very_Low", "Low", "High"),
    ("Light", "Medium"): ("Low", "Moderate", "High"),
    ("Light", "High"): ("Moderate", "High", "High"),
    ("Moderate", "Low"): ("Low", "Moderate", "High"),
    ("Moderate", "Medium"): ("Moderate", "High", "High"),
    ("Moderate", "High"): ("Moderate", "High", "Severe"),
    ("Heavy", "Low"): ("Moderate", "High", "Severe"),
    ("Heavy", "Medium"): ("High", "High", "Severe"),
    ("Heavy", "High"): ("High", "Severe", "Severe"),
    ("Very_Heavy", "Low"): ("High", "Severe", "Severe"),
    ("Very_Heavy", "Medium"): ("Severe", "Severe", "Severe"),
    ("Very_Heavy", "High"): ("Severe", "Severe", "Severe"),
}

#: Complete 36-rule table keyed by (rainfall, cumulative, water_level) terms.
RULE_TABLE: dict[tuple[str, str, str], str] = {
    (rainfall_term, cumulative_term, water_term): risk_term
    for (rainfall_term, cumulative_term), outcomes in _RULE_CONCLUSIONS.items()
    for water_term, risk_term in zip(WATER_LEVEL_TERMS, outcomes, strict=True)
}


@dataclass(frozen=True, slots=True)
class TierDefinition:
    """A crisp risk tier and its deterministic advisory message."""

    code: str
    upper_bound: float
    advisory: str


# Tier upper bounds are exclusive except for the final tier, which includes 100.
TIER_DEFINITIONS: tuple[TierDefinition, ...] = (
    TierDefinition(
        "SAFE",
        25.0,
        "Normal drainage conditions. Routine monitoring.",
    ),
    TierDefinition(
        "WATCH",
        45.0,
        "Localized ponding is possible in poor-drainage zones. Stay updated.",
    ),
    TierDefinition(
        "ALERT",
        65.0,
        "High runoff accumulation. Avoid low-lying roads and underpasses.",
    ),
    TierDefinition(
        "WARNING",
        85.0,
        (
            "Flash flooding is likely. Move vehicles to higher ground and "
            "prepare drainage or barrier response."
        ),
    ),
    TierDefinition(
        "SEVERE",
        100.0,
        (
            "Imminent or active flash flooding. Issue emergency alerts, "
            "evacuate if instructed, and restrict access."
        ),
    ),
)

TIER_CODES: tuple[str, ...] = tuple(tier.code for tier in TIER_DEFINITIONS)
TIER_ADVISORIES: dict[str, str] = {
    tier.code: tier.advisory for tier in TIER_DEFINITIONS
}


@dataclass(frozen=True, slots=True)
class RiskResult:
    """Immutable output of one flood-risk evaluation."""

    score: float
    tier: str
    advisory: str

    def as_dict(self) -> dict[str, float | str]:
        """Return a plain, JSON/DataFrame-friendly representation."""

        return {
            "score": self.score,
            "tier": self.tier,
            "advisory": self.advisory,
        }


# ---------------------------------------------------------------------------
# Validation and configuration helpers
# ---------------------------------------------------------------------------


def _coerce_bounded(value: Any, name: str, lower: float, upper: float) -> float:
    """Validate and convert one real, finite, in-range value to float."""

    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
        raise ValueError(
            f"{name} must be a real number in [{lower:g}, {upper:g}]; "
            f"got {value!r}"
        )

    number = float(value)
    if not math.isfinite(number):
        raise ValueError(
            f"{name} must be finite and in [{lower:g}, {upper:g}]; "
            f"got {value!r}"
        )
    if not lower <= number <= upper:
        raise ValueError(
            f"{name} must be in [{lower:g}, {upper:g}] inclusive; got {number:g}"
        )
    return number


def _validate_specification() -> None:
    """Fail fast if the hard-coded fuzzy specification is internally inconsistent."""

    expected_terms: Mapping[str, tuple[str, ...]] = {
        "rainfall_intensity": RAINFALL_TERMS,
        "cumulative_rain": CUMULATIVE_TERMS,
        "water_level": WATER_LEVEL_TERMS,
        "flood_risk": RISK_TERMS,
    }

    for variable, expected in expected_terms.items():
        specs = MEMBERSHIP_FUNCTIONS.get(variable)
        if specs is None or tuple(specs) != expected:
            raise RuntimeError(
                f"Membership-function terms for {variable!r} do not match "
                "the declared linguistic terms."
            )
        lower, upper = VARIABLE_RANGES[variable]
        for term, (kind, params) in specs.items():
            expected_points = 3 if kind == "trimf" else 4 if kind == "trapmf" else None
            if expected_points is None or len(params) != expected_points:
                raise RuntimeError(
                    f"Invalid membership function for {variable}.{term}: "
                    f"kind={kind!r}, params={params!r}"
                )
            if any(not math.isfinite(p) for p in params):
                raise RuntimeError(f"Non-finite MF parameter in {variable}.{term}")
            if any(left > right for left, right in zip(params, params[1:])):
                raise RuntimeError(
                    f"MF parameters must be non-decreasing in {variable}.{term}"
                )
            if params[0] < lower or params[-1] > upper:
                raise RuntimeError(
                    f"MF parameters for {variable}.{term} fall outside its universe"
                )

    expected_combinations = {
        (rainfall_term, cumulative_term, water_term)
        for rainfall_term in RAINFALL_TERMS
        for cumulative_term in CUMULATIVE_TERMS
        for water_term in WATER_LEVEL_TERMS
    }
    if len(RULE_TABLE) != 36 or set(RULE_TABLE) != expected_combinations:
        raise RuntimeError(
            "The rule table must contain exactly one rule for each of the 36 "
            "rainfall/accumulation/water-level combinations."
        )
    invalid_conclusions = {
        combination: consequence
        for combination, consequence in RULE_TABLE.items()
        if consequence not in RISK_TERMS
    }
    if invalid_conclusions:
        raise RuntimeError(
            f"Rule table uses unknown risk terms: {invalid_conclusions!r}"
        )


def _build_universes(resolution: float) -> dict[str, np.ndarray]:
    """Validate resolution and create evenly spaced universes with endpoints."""

    if isinstance(resolution, (bool, np.bool_)) or not isinstance(resolution, Real):
        raise ValueError(f"resolution must be a real number; got {resolution!r}")
    resolution = float(resolution)
    if not math.isfinite(resolution):
        raise ValueError(f"resolution must be finite; got {resolution!r}")
    if resolution < MIN_RESOLUTION:
        raise ValueError(
            f"resolution must be at least {MIN_RESOLUTION:g}; got {resolution:g}"
        )

    universes: dict[str, np.ndarray] = {}
    for name, (lower, upper) in VARIABLE_RANGES.items():
        raw_steps = (upper - lower) / resolution
        steps = int(round(raw_steps))
        if not math.isclose(raw_steps, steps, rel_tol=0.0, abs_tol=1e-9):
            raise ValueError(
                f"resolution {resolution:g} must evenly divide the "
                f"{name} range [{lower:g}, {upper:g}]"
            )
        # linspace includes both endpoints exactly and avoids arange drift.
        universes[name] = np.linspace(lower, upper, steps + 1, dtype=float)
    return universes


def _populate_membership_functions(
    variable: ctrl.Antecedent | ctrl.Consequent,
    specs: Mapping[str, MFSpec],
) -> None:
    """Attach explicit triangular/trapezoidal terms to a fuzzy variable."""

    universe = variable.universe
    for term, (kind, params) in specs.items():
        if kind == "trimf":
            variable[term] = fuzz.trimf(universe, params)
        elif kind == "trapmf":
            variable[term] = fuzz.trapmf(universe, params)
        else:  # Guarded by _validate_specification; kept for local clarity.
            raise RuntimeError(f"Unsupported membership function kind: {kind!r}")


def _build_rules(
    rainfall_intensity: ctrl.Antecedent,
    cumulative_rain: ctrl.Antecedent,
    water_level: ctrl.Antecedent,
    flood_risk: ctrl.Consequent,
) -> tuple[ctrl.Rule, ...]:
    """Generate deterministic Mamdani rules from the approved 36-entry table."""

    rules: list[ctrl.Rule] = []
    for number, (
        (rainfall_term, cumulative_term, water_term),
        risk_term,
    ) in enumerate(RULE_TABLE.items(), start=1):
        antecedent = (
            rainfall_intensity[rainfall_term]
            & cumulative_rain[cumulative_term]
            & water_level[water_term]
        )
        label = (
            f"R{number:02d}: {rainfall_term} + {cumulative_term} + "
            f"{water_term} -> {risk_term}"
        )
        rules.append(
            ctrl.Rule(
                antecedent=antecedent,
                consequent=flood_risk[risk_term],
                label=label,
                and_func=np.fmin,  # Mamdani AND = minimum
                or_func=np.fmax,  # Mamdani OR = maximum (unused in v1)
            )
        )
    return tuple(rules)


def classify_score(score: float) -> str:
    """Map a crisp risk score in ``[0, 100]`` to its advisory tier code.

    Tier upper bounds are exclusive (for example, 25.0 is WATCH, not SAFE),
    except for the final tier, which includes 100.0. The returned score from
    the inference engine is classified without pre-rounding.
    """

    value = _coerce_bounded(score, "score", *VARIABLE_RANGES["flood_risk"])
    for tier in TIER_DEFINITIONS:
        if value < tier.upper_bound:
            return tier.code
    return TIER_DEFINITIONS[-1].code  # Only score == 100 reaches this point.


# ---------------------------------------------------------------------------
# Public inference engine
# ---------------------------------------------------------------------------


class FloodRiskAdvisor:
    """Mamdani fuzzy inference system for urban flash-flood risk.

    Parameters
    ----------
    resolution : float, default=0.1
        Step size for all variable universes. It must be at least 0.01 and
        evenly divide every variable range.

    Notes
    -----
    One instance owns one reusable ``ControlSystemSimulation`` and is not
    thread-safe. Create one instance per thread. The exposed FIS objects are
    available for read-only inspection (for example, plotting); do not mutate
    them.
    """

    def __init__(self, resolution: float = DEFAULT_RESOLUTION) -> None:
        _validate_specification()
        self._universes = _build_universes(resolution)
        self._resolution = float(resolution)

        self._rainfall_intensity = ctrl.Antecedent(
            self._universes["rainfall_intensity"],
            "rainfall_intensity",
        )
        self._cumulative_rain = ctrl.Antecedent(
            self._universes["cumulative_rain"],
            "cumulative_rain",
        )
        self._water_level = ctrl.Antecedent(
            self._universes["water_level"],
            "water_level",
        )
        self._flood_risk = ctrl.Consequent(
            self._universes["flood_risk"],
            "flood_risk",
            defuzzify_method="centroid",
        )

        _populate_membership_functions(
            self._rainfall_intensity,
            MEMBERSHIP_FUNCTIONS["rainfall_intensity"],
        )
        _populate_membership_functions(
            self._cumulative_rain,
            MEMBERSHIP_FUNCTIONS["cumulative_rain"],
        )
        _populate_membership_functions(
            self._water_level,
            MEMBERSHIP_FUNCTIONS["water_level"],
        )
        _populate_membership_functions(
            self._flood_risk,
            MEMBERSHIP_FUNCTIONS["flood_risk"],
        )

        self._rules = _build_rules(
            self._rainfall_intensity,
            self._cumulative_rain,
            self._water_level,
            self._flood_risk,
        )
        if len(self._rules) != 36:
            raise RuntimeError(f"Expected 36 rules, built {len(self._rules)}")

        # scikit-fuzzy implements Mamdani min implication and max accumulation;
        # the consequent explicitly uses centroid defuzzification above.
        if self._flood_risk.defuzzify_method != "centroid":
            raise RuntimeError("The flood-risk consequent must use centroid defuzzification.")
        if self._flood_risk.accumulation_method.__name__ != "accumulation_max":
            raise RuntimeError("The flood-risk consequent must use maximum aggregation.")

        self._control_system = ctrl.ControlSystem(self._rules)
        self._simulation = ctrl.ControlSystemSimulation(self._control_system)

    # -- Public read-only accessors for core configuration and plotting -----

    @property
    def resolution(self) -> float:
        """Universe step size used by this advisor."""

        return self._resolution

    @property
    def rainfall_intensity(self) -> ctrl.Antecedent:
        """Rainfall-intensity antecedent variable (inspect, do not mutate)."""

        return self._rainfall_intensity

    @property
    def cumulative_rain(self) -> ctrl.Antecedent:
        """Cumulative-rain antecedent variable (inspect, do not mutate)."""

        return self._cumulative_rain

    @property
    def water_level(self) -> ctrl.Antecedent:
        """Normalised-water-level antecedent variable (inspect, do not mutate)."""

        return self._water_level

    @property
    def flood_risk(self) -> ctrl.Consequent:
        """Centroid-defuzzified risk consequent (inspect, do not mutate)."""

        return self._flood_risk

    @property
    def rules(self) -> tuple[ctrl.Rule, ...]:
        """The 36 generated Mamdani rules in deterministic order."""

        return self._rules

    @property
    def control_system(self) -> ctrl.ControlSystem:
        """Underlying ``skfuzzy`` control system (inspect, do not mutate)."""

        return self._control_system

    @property
    def simulation(self) -> ctrl.ControlSystemSimulation:
        """Reusable simulation object (not thread-safe; do not mutate)."""

        return self._simulation

    # -- Evaluation API ------------------------------------------------------

    def evaluate(
        self,
        rainfall_intensity: float,
        cumulative_rain: float,
        water_level: float,
    ) -> RiskResult:
        """Evaluate one crisp input triplet and return its risk result.

        Parameters are validated before any simulation state is changed.
        ``ValueError`` is raised for non-numeric, boolean, non-finite, or
        out-of-range inputs.
        """

        r = _coerce_bounded(
            rainfall_intensity,
            "rainfall_intensity",
            *VARIABLE_RANGES["rainfall_intensity"],
        )
        c = _coerce_bounded(
            cumulative_rain,
            "cumulative_rain",
            *VARIABLE_RANGES["cumulative_rain"],
        )
        w = _coerce_bounded(
            water_level,
            "water_level",
            *VARIABLE_RANGES["water_level"],
        )

        simulation = self._simulation
        simulation.input["rainfall_intensity"] = r
        simulation.input["cumulative_rain"] = c
        simulation.input["water_level"] = w
        simulation.compute()

        try:
            score = float(simulation.output["flood_risk"])
        except KeyError as exc:
            raise RuntimeError(
                "Fuzzy inference produced no flood-risk output for a valid input."
            ) from exc

        lower, upper = VARIABLE_RANGES["flood_risk"]
        if not math.isfinite(score) or not lower <= score <= upper:
            raise RuntimeError(
                f"Fuzzy inference returned an invalid risk score: {score!r}"
            )

        tier = classify_score(score)
        return RiskResult(
            score=score,
            tier=tier,
            advisory=TIER_ADVISORIES[tier],
        )

    def evaluate_many(
        self,
        rows: Iterable[tuple[float, float, float]],
    ) -> list[RiskResult]:
        """Evaluate input triples in order and return a list of results.

        ``rows`` must be an iterable of exactly three-value iterables in the
        order ``(rainfall_intensity, cumulative_rain, water_level)``. Results
        are appended as rows are consumed; no pandas dependency is required.
        """

        results: list[RiskResult] = []
        for index, row in enumerate(rows):
            try:
                rainfall_intensity, cumulative_rain, water_level = row
                if isinstance(row, (str, bytes)):
                    raise ValueError("a row must contain three numeric values")
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"rows[{index}] must be an iterable of exactly three values "
                    "(rainfall_intensity, cumulative_rain, water_level)"
                ) from exc

            try:
                result = self.evaluate(
                    rainfall_intensity,
                    cumulative_rain,
                    water_level,
                )
            except ValueError as exc:
                raise ValueError(f"rows[{index}]: {exc}") from exc
            results.append(result)
        return results
