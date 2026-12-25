"""Tests for the core Urban Flash Flood Risk Advisor fuzzy system."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
import math

import numpy as np
import pytest
import skfuzzy as fuzz

from src.fuzzy_advisor import (
    CUMULATIVE_TERMS,
    FloodRiskAdvisor,
    MEMBERSHIP_FUNCTIONS,
    OUTPUT_NAME,
    RAINFALL_TERMS,
    RISK_TERMS,
    RULE_TABLE,
    TIER_ADVISORIES,
    TIER_CODES,
    TIER_DEFINITIONS,
    VARIABLE_RANGES,
    WATER_LEVEL_TERMS,
    RiskResult,
    classify_score,
)

SCENARIOS = (
    # name, rainfall, cumulative, water_level, expected tier, expected score
    ("dry_normal", 0.0, 0.0, 10.0, "SAFE", 10.8333),
    ("light_normal", 5.0, 15.0, 25.0, "SAFE", 23.8782),
    ("watch_boundary", 10.0, 30.0, 45.0, "WATCH", 40.2564),
    ("light_rain_below_danger", 5.0, 15.0, 90.0, "ALERT", 50.0),
    ("light_rain_critical_drains", 5.0, 15.0, 100.0, "WARNING", 70.0),
    ("moderate_rain_critical_drains", 20.0, 60.0, 95.0, "WARNING", 68.1197),
    ("prolonged_moderate_elevated", 25.0, 90.0, 70.0, "WARNING", 76.8483),
    ("cloudburst_normal_drains", 85.0, 60.0, 20.0, "SEVERE", 89.1667),
    ("max_all_inputs", 100.0, 150.0, 120.0, "SEVERE", 89.1667),
)

SCORE_TOLERANCE = 0.05
# Max-min centroid inference can produce tiny local score reversals at points
# where overlapping input terms are simultaneously active. Risk tiers must
# never decrease; raw scores may not fall by more than this tolerance.
MONOTONICITY_TOLERANCE = 0.2


@pytest.fixture(scope="module")
def advisor() -> FloodRiskAdvisor:
    return FloodRiskAdvisor()


def _variable_terms(variable) -> tuple[str, ...]:
    return tuple(variable.terms)


# ---------------------------------------------------------------------------
# Structure, specification, and membership functions
# ---------------------------------------------------------------------------


def test_rule_table_contains_each_of_the_36_combinations_once():
    expected = {
        (rainfall, cumulative, water)
        for rainfall in RAINFALL_TERMS
        for cumulative in CUMULATIVE_TERMS
        for water in WATER_LEVEL_TERMS
    }
    assert len(RULE_TABLE) == 36
    assert set(RULE_TABLE) == expected
    assert set(RULE_TABLE.values()) <= set(RISK_TERMS)


def test_advisor_builds_36_rules_with_expected_variable_terms(advisor):
    assert len(advisor.rules) == 36
    assert len({rule.label for rule in advisor.rules}) == 36
    assert _variable_terms(advisor.rainfall_intensity) == RAINFALL_TERMS
    assert _variable_terms(advisor.cumulative_rain) == CUMULATIVE_TERMS
    assert _variable_terms(advisor.water_level) == WATER_LEVEL_TERMS
    assert _variable_terms(advisor.flood_risk) == RISK_TERMS
    assert advisor.rainfall_intensity.label == "rainfall_intensity"
    assert advisor.cumulative_rain.label == "cumulative_rain"
    assert advisor.water_level.label == "water_level"
    assert advisor.flood_risk.label == OUTPUT_NAME
    assert advisor.rules[0].label == "R01: Light + Low + Normal -> Very_Low"
    assert advisor.rules[-1].label == "R36: Very_Heavy + High + Critical -> Severe"


def test_variables_have_expected_read_only_universes(advisor):
    expected = {
        "rainfall_intensity": advisor.rainfall_intensity,
        "cumulative_rain": advisor.cumulative_rain,
        "water_level": advisor.water_level,
        "flood_risk": advisor.flood_risk,
    }
    for name, variable in expected.items():
        lower, upper = VARIABLE_RANGES[name]
        universe = variable.universe
        assert universe[0] == pytest.approx(lower)
        assert universe[-1] == pytest.approx(upper)
        assert np.all(np.diff(universe) > 0)
        assert np.allclose(np.diff(universe), advisor.resolution)


def test_inference_uses_mamdani_min_max_and_centroid(advisor):
    assert advisor.flood_risk.defuzzify_method == "centroid"
    assert advisor.flood_risk.accumulation_method.__name__ == "accumulation_max"
    for rule in advisor.rules:
        assert rule.and_func is np.fmin
        assert rule.or_func is np.fmax
    assert advisor.control_system is not None
    assert advisor.simulation is not None


def test_membership_functions_match_the_frozen_specification(advisor):
    variables = {
        "rainfall_intensity": advisor.rainfall_intensity,
        "cumulative_rain": advisor.cumulative_rain,
        "water_level": advisor.water_level,
        "flood_risk": advisor.flood_risk,
    }
    for variable_name, variable in variables.items():
        for term, (kind, params) in MEMBERSHIP_FUNCTIONS[variable_name].items():
            if kind == "trimf":
                expected = fuzz.trimf(variable.universe, params)
            else:
                expected = fuzz.trapmf(variable.universe, params)
            actual = variable[term].mf
            assert np.allclose(actual, expected)
            assert actual.min() >= 0.0
            assert actual.max() <= 1.0 + 1e-12
            assert actual.max() == pytest.approx(1.0)


def test_every_input_has_at_least_one_fully_active_term(advisor):
    """Overlapping cores prevent membership valleys / weak activation zones."""

    for variable in (
        advisor.rainfall_intensity,
        advisor.cumulative_rain,
        advisor.water_level,
    ):
        memberships = np.vstack([variable[term].mf for term in variable.terms])
        assert np.allclose(memberships.max(axis=0), 1.0, atol=1e-12)


def test_output_membership_partition_and_single_term_centroids(advisor):
    z = advisor.flood_risk.universe
    memberships = np.vstack(
        [advisor.flood_risk[term].mf for term in RISK_TERMS]
    )
    # Adjacent output memberships form a balanced, overlapping partition.
    assert np.allclose(memberships.sum(axis=0), 1.0, atol=1e-12)

    expected_centroids = {
        "Very_Low": 10.8,
        "Low": 30.0,
        "Moderate": 50.0,
        "High": 70.0,
        "Severe": 89.2,
    }
    for term, expected in expected_centroids.items():
        mf = advisor.flood_risk[term].mf
        centroid = float(np.sum(z * mf) / np.sum(mf))
        assert centroid == pytest.approx(expected, abs=0.05)


# ---------------------------------------------------------------------------
# Tiers, result type, and input validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("score", "expected_tier"),
    [
        (0.0, "SAFE"),
        (10.8333, "SAFE"),
        (24.999, "SAFE"),
        (25.0, "WATCH"),
        (44.999, "WATCH"),
        (45.0, "ALERT"),
        (64.999, "ALERT"),
        (65.0, "WARNING"),
        (84.999, "WARNING"),
        (85.0, "SEVERE"),
        (99.999, "SEVERE"),
        (100.0, "SEVERE"),
    ],
)
def test_classify_score_uses_gap_free_tier_boundaries(score, expected_tier):
    assert classify_score(score) == expected_tier


def test_tier_configuration_is_ordered_and_complete():
    assert TIER_CODES == ("SAFE", "WATCH", "ALERT", "WARNING", "SEVERE")
    assert tuple(tier.code for tier in TIER_DEFINITIONS) == TIER_CODES
    assert set(TIER_ADVISORIES) == set(TIER_CODES)
    assert all(TIER_ADVISORIES[code] for code in TIER_CODES)
    assert TIER_DEFINITIONS[-1].upper_bound == 100.0


@pytest.mark.parametrize(
    "bad_score",
    [-0.01, 100.01, math.nan, math.inf, -math.inf, True, False, "50", None, 1 + 2j],
)
def test_classify_score_rejects_invalid_scores(bad_score):
    with pytest.raises(ValueError, match="score"):
        classify_score(bad_score)


def test_result_is_immutable_and_as_dict_matches_fields(advisor):
    result = advisor.evaluate(20.0, 60.0, 95.0)
    assert isinstance(result, RiskResult)
    assert result.tier == classify_score(result.score)
    assert result.advisory == TIER_ADVISORIES[result.tier]
    assert result.as_dict() == {
        "score": result.score,
        "tier": result.tier,
        "advisory": result.advisory,
    }
    with pytest.raises(FrozenInstanceError):
        result.score = 0.0  # type: ignore[misc]


def test_advisor_accepts_numpy_real_scalars(advisor):
    baseline = advisor.evaluate(20.0, 60.0, 60.0)
    result = advisor.evaluate(np.float32(20.0), np.int64(60), np.float64(60.0))
    assert result == baseline
    assert isinstance(result.score, float)


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("rainfall_intensity", -0.01),
        ("rainfall_intensity", 100.01),
        ("rainfall_intensity", math.nan),
        ("rainfall_intensity", math.inf),
        ("rainfall_intensity", -math.inf),
        ("rainfall_intensity", True),
        ("rainfall_intensity", False),
        ("rainfall_intensity", "50"),
        ("rainfall_intensity", None),
        ("rainfall_intensity", 1 + 2j),
        ("cumulative_rain", -0.1),
        ("cumulative_rain", 150.01),
        ("cumulative_rain", math.nan),
        ("cumulative_rain", True),
        ("cumulative_rain", "60"),
        ("cumulative_rain", None),
        ("water_level", -0.1),
        ("water_level", 120.01),
        ("water_level", math.inf),
        ("water_level", True),
        ("water_level", "60"),
        ("water_level", None),
    ],
)
def test_evaluate_rejects_invalid_inputs_with_field_specific_error(
    advisor, field, bad_value
):
    inputs = {
        "rainfall_intensity": 20.0,
        "cumulative_rain": 60.0,
        "water_level": 60.0,
    }
    inputs[field] = bad_value
    with pytest.raises(ValueError) as excinfo:
        advisor.evaluate(**inputs)
    assert field in str(excinfo.value)


def test_invalid_call_does_not_corrupt_later_evaluation(advisor):
    baseline = advisor.evaluate(20.0, 60.0, 60.0)
    with pytest.raises(ValueError):
        advisor.evaluate(20.0, 60.0, 130.0)
    assert advisor.evaluate(20.0, 60.0, 60.0) == baseline


# ---------------------------------------------------------------------------
# Scenario calibration and batch/state behaviour
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "rainfall", "cumulative", "water", "expected_tier", "expected_score"),
    SCENARIOS,
    ids=[scenario[0] for scenario in SCENARIOS],
)
def test_calibrated_scenarios(
    advisor,
    name,
    rainfall,
    cumulative,
    water,
    expected_tier,
    expected_score,
):
    result = advisor.evaluate(rainfall, cumulative, water)
    assert result.tier == expected_tier, name
    assert result.score == pytest.approx(expected_score, abs=SCORE_TOLERANCE)
    assert result.advisory == TIER_ADVISORIES[expected_tier]


def test_all_tiers_are_exercised_by_scenarios(advisor):
    tiers = {
        advisor.evaluate(rainfall, cumulative, water).tier
        for _, rainfall, cumulative, water, _, _ in SCENARIOS
    }
    assert tiers == set(TIER_CODES)


def test_evaluate_many_matches_individual_evaluations_in_order(advisor):
    rows = [(rainfall, cumulative, water) for _, rainfall, cumulative, water, _, _ in SCENARIOS]
    expected = [advisor.evaluate(*row) for row in rows]
    actual = advisor.evaluate_many(row for row in rows)  # generator input
    assert actual == expected
    assert [result.tier for result in actual] == [
        scenario[4] for scenario in SCENARIOS
    ]


def test_evaluate_many_accepts_empty_input(advisor):
    assert advisor.evaluate_many([]) == []


@pytest.mark.parametrize(
    "bad_rows",
    [
        [(20.0, 60.0, 60.0), (20.0, 60.0)],
        [(20.0, 60.0, 60.0), (20.0, 60.0, 60.0, 1.0)],
        [(20.0, 60.0, 60.0), (999.0, 60.0, 60.0)],
        [(20.0, 60.0, 60.0), "abc"],
        [123],
        [None],
    ],
)
def test_evaluate_many_reports_bad_row_index(advisor, bad_rows):
    with pytest.raises(ValueError, match=r"rows\[1\]|rows\[0\]"):
        advisor.evaluate_many(bad_rows)


def test_repeated_and_out_of_order_calls_do_not_leak_state():
    advisor = FloodRiskAdvisor()
    fresh = FloodRiskAdvisor()
    a = (0.0, 0.0, 10.0)
    b = (85.0, 60.0, 20.0)
    c = (20.0, 60.0, 95.0)

    first_a = advisor.evaluate(*a)
    advisor.evaluate(*b)
    advisor.evaluate(*c)
    again_a = advisor.evaluate(*a)

    assert again_a == first_a
    assert advisor.evaluate(*c) == fresh.evaluate(*c)
    assert advisor.evaluate(*b) == fresh.evaluate(*b)


# ---------------------------------------------------------------------------
# Monotonicity, grid coverage, and resolution stability
# ---------------------------------------------------------------------------


def _tier_rank(tier: str) -> int:
    return TIER_CODES.index(tier)


def test_coarse_three_dimensional_grid_has_no_dead_zones_and_is_essentially_monotone():
    advisor = FloodRiskAdvisor()
    rainfall_axis = np.array(
        [0.0, 5.0, 10.0, 15.0, 20.0, 30.0, 36.0, 45.0, 55.0, 60.0, 70.0, 85.0, 100.0]
    )
    cumulative_axis = np.array(
        [0.0, 25.0, 40.0, 50.0, 65.0, 80.0, 90.0, 100.0, 110.0, 150.0]
    )
    water_axis = np.array(
        [0.0, 30.0, 40.0, 50.0, 65.0, 80.0, 90.0, 100.0, 120.0]
    )

    scores = np.empty(
        (len(rainfall_axis), len(cumulative_axis), len(water_axis)), dtype=float
    )
    tiers = np.empty(scores.shape, dtype=int)

    for i, rainfall in enumerate(rainfall_axis):
        for j, cumulative in enumerate(cumulative_axis):
            for k, water in enumerate(water_axis):
                result = advisor.evaluate(rainfall, cumulative, water)
                scores[i, j, k] = result.score
                tiers[i, j, k] = _tier_rank(result.tier)

    assert np.all(np.isfinite(scores))
    assert scores.min() >= 0.0
    assert scores.max() <= 100.0

    # Tiers never decrease when any one input increases.
    for axis in range(3):
        assert np.min(np.diff(tiers, axis=axis)) >= 0

    # Scores must not materially decrease along any axis. Tiny reversals below
    # the tolerance are possible at overlapping-term transitions; the
    # calibrated tolerance catches real regressions without asserting an
    # idealised strict monotonicity that max-min centroid inference does not
    # guarantee at every real-valued point.
    for axis in range(3):
        assert np.min(np.diff(scores, axis=axis)) >= -MONOTONICITY_TOLERANCE


def test_known_transition_points_have_no_material_score_reversal(advisor):
    """Pin calibration points where centroid aggregation can dip slightly."""

    transitions = (
        ((10.0, 40.0, 60.0), (15.0, 40.0, 60.0)),
        ((5.0, 25.0, 30.0), (5.0, 30.0, 30.0)),
        ((5.0, 40.0, 45.0), (5.0, 40.0, 50.0)),
        ((18.0, 40.0, 45.0), (18.0, 40.0, 50.0)),
    )
    for lower_input, higher_input in transitions:
        lower = advisor.evaluate(*lower_input)
        higher = advisor.evaluate(*higher_input)
        assert higher.score >= lower.score - MONOTONICITY_TOLERANCE
        assert _tier_rank(higher.tier) >= _tier_rank(lower.tier)


def test_dense_slices_along_each_input_are_essentially_monotone():
    advisor = FloodRiskAdvisor()
    dense_axis = np.linspace(0.0, 1.0, 101)
    fixed_points = (
        (None, 40.0, 60.0),
        (10.0, None, 60.0),
        (10.0, 40.0, None),
    )
    upper_bounds = (100.0, 150.0, 120.0)

    for axis, (base, upper) in enumerate(zip(fixed_points, upper_bounds)):
        goodness = []
        tiers = []
        for fraction in dense_axis:
            inputs = list(base)
            inputs[axis] = float(fraction * upper)
            result = advisor.evaluate(*inputs)
            goodness.append(result.score)
            tiers.append(_tier_rank(result.tier))
        assert np.min(np.diff(goodness)) >= -MONOTONICITY_TOLERANCE
        assert np.min(np.diff(tiers)) >= 0


def test_resolution_change_does_not_materially_change_scores_or_tiers():
    coarse = FloodRiskAdvisor(resolution=0.1)
    fine = FloodRiskAdvisor(resolution=0.05)
    for _, rainfall, cumulative, water, expected_tier, _ in SCENARIOS:
        coarse_result = coarse.evaluate(rainfall, cumulative, water)
        fine_result = fine.evaluate(rainfall, cumulative, water)
        assert fine_result.score == pytest.approx(coarse_result.score, abs=1e-3)
        assert coarse_result.tier == expected_tier
        assert fine_result.tier == expected_tier


@pytest.mark.parametrize(
    "bad_resolution",
    [0, -0.1, True, "0.1", None, math.nan, math.inf, 0.001, 0.3],
)
def test_invalid_resolution_is_rejected(bad_resolution):
    with pytest.raises(ValueError, match="resolution"):
        FloodRiskAdvisor(resolution=bad_resolution)
