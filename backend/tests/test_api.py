"""API tests for the FastAPI wrapper.

Run from the project root:

    .\\.venv\\Scripts\\python.exe -m pytest backend/tests -q
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import pytest

from backend.app.core import AdvisorEngine
from backend.app.scenarios import SCENARIOS
from src.fuzzy_advisor import (
    MEMBERSHIP_FUNCTIONS,
    RULE_TABLE,
    TIER_CODES,
    TIER_DEFINITIONS,
    VARIABLE_RANGES,
)

EXPECTED_SCORES = {
    "dry-day": 10.8333,
    "light-rain-normal": 23.8782,
    "watch-boundary": 40.2564,
    "light-rain-below-danger": 50.0,
    "light-rain-critical": 70.0,
    "moderate-rain-critical": 68.1197,
    "prolonged-moderate-elevated": 76.8483,
    "cloudburst-normal": 89.1667,
    "all-max": 89.1667,
}

SAMPLE_VALUES = {
    "rainfall_intensity": 20.0,
    "cumulative_rain": 60.0,
    "water_level": 95.0,
}


def _payload(scenario: dict) -> dict[str, float]:
    return {
        key: float(scenario[key])
        for key in ("rainfall_intensity", "cumulative_rain", "water_level")
    }


# ---------------------------------------------------------------------------
# System endpoints
# ---------------------------------------------------------------------------


def test_health_and_root(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "rules": 36, "resolution": 0.1}

    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["health"] == "/api/health"

    assert client.get("/openapi.json").status_code == 200


def test_meta_exposes_the_core_contract(client):
    response = client.get("/api/meta")
    assert response.status_code == 200
    meta = response.json()

    assert meta["rule_count"] == 36
    assert meta["resolution"] == 0.1
    assert [item["key"] for item in meta["inputs"]] == [
        "rainfall_intensity",
        "cumulative_rain",
        "water_level",
    ]
    for item in meta["inputs"]:
        lower, upper = VARIABLE_RANGES[item["key"]]
        assert (item["min"], item["max"]) == (lower, upper)
        assert item["unit"] and item["label"] and item["description"]

    tiers = meta["tiers"]
    assert [tier["code"] for tier in tiers] == list(TIER_CODES)
    assert [tier["upper_bound"] for tier in tiers] == [
        definition.upper_bound for definition in TIER_DEFINITIONS
    ]
    assert tiers[0]["lower_bound"] == 0.0
    for previous, current in zip(tiers, tiers[1:]):
        assert current["lower_bound"] == previous["upper_bound"]
    for tier in tiers:
        assert tier["advisory"]

    assert meta["effective_score_range"]["min"] == pytest.approx(10.83, abs=0.01)
    assert meta["effective_score_range"]["max"] == pytest.approx(89.17, abs=0.01)

    assert [scenario["id"] for scenario in meta["scenarios"]] == [
        scenario["id"] for scenario in SCENARIOS
    ]
    assert meta["disclaimer"]


@pytest.mark.parametrize(
    "origin",
    ["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:5173"],
)
def test_cors_preflight_allows_local_dev_origins(client, origin):
    response = client.options(
        "/api/evaluate",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == origin


def test_cors_rejects_non_local_origin(client):
    response = client.options(
        "/api/evaluate",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers.get("access-control-allow-origin") is None


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda item: item["id"])
def test_evaluate_matches_calibrated_scenarios(client, scenario):
    response = client.post("/api/evaluate", json=_payload(scenario))
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"score", "tier", "advisory"}
    assert body["score"] == pytest.approx(EXPECTED_SCORES[scenario["id"]], abs=1e-3)
    assert body["tier"] == scenario["expected_tier"]
    assert body["advisory"]


def test_evaluate_matches_the_core_exactly(client):
    engine = AdvisorEngine()
    for values in (
        (0.0, 0.0, 0.0),
        (12.5, 47.25, 33.3),
        (63.0, 111.0, 88.0),
        (100.0, 150.0, 120.0),
    ):
        body = dict(zip(
            ("rainfall_intensity", "cumulative_rain", "water_level"),
            values,
            strict=True,
        ))
        api = client.post("/api/evaluate", json=body).json()
        direct = engine.evaluate(*values)
        assert api["score"] == direct.score
        assert api["tier"] == direct.tier
        assert api["advisory"] == direct.advisory


@pytest.mark.parametrize(
    ("payload", "field", "fragment"),
    [
        (
            {"rainfall_intensity": 100.01, "cumulative_rain": 10, "water_level": 10},
            "rainfall_intensity",
            "in [0, 100] inclusive",
        ),
        (
            {"rainfall_intensity": 10, "cumulative_rain": -1, "water_level": 10},
            "cumulative_rain",
            "in [0, 150] inclusive",
        ),
        (
            {"rainfall_intensity": 10, "cumulative_rain": 10, "water_level": 121},
            "water_level",
            "in [0, 120] inclusive",
        ),
        (
            {"rainfall_intensity": 10, "cumulative_rain": 10, "water_level": True},
            "water_level",
            "must be a real number",
        ),
        (
            {"rainfall_intensity": "20", "cumulative_rain": 10, "water_level": 10},
            "rainfall_intensity",
            "must be a real number",
        ),
        (
            {"rainfall_intensity": 10, "cumulative_rain": None, "water_level": 10},
            "cumulative_rain",
            "must be a real number",
        ),
        (
            {"rainfall_intensity": 10, "water_level": 10},
            "cumulative_rain",
            "field required",
        ),
        (
            {
                "rainfall_intensity": 10,
                "cumulative_rain": 10,
                "water_level": 10,
                "extra": 1,
            },
            "extra",
            "Extra inputs",
        ),
    ],
)
def test_evaluate_rejects_invalid_inputs_with_field_detail(
    client, payload, field, fragment
):
    response = client.post("/api/evaluate", json=payload)
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert isinstance(detail, list)
    matched = [item for item in detail if item["field"] == field]
    assert matched, detail
    assert fragment.lower() in matched[0]["message"].lower()


def test_evaluate_rejects_non_finite_numbers_and_bad_json(client):
    response = client.post(
        "/api/evaluate",
        content=(
            '{"rainfall_intensity": NaN, "cumulative_rain": 10, "water_level": 10}'
        ),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422
    item = response.json()["detail"][0]
    assert item["field"] == "rainfall_intensity"
    assert "finite" in item["message"]

    malformed = client.post(
        "/api/evaluate",
        content="{not json",
        headers={"content-type": "application/json"},
    )
    assert malformed.status_code == 422
    item = malformed.json()["detail"][0]
    assert item["field"] == "body"
    assert "valid JSON" in item["message"]


def test_invalid_call_does_not_corrupt_later_evaluation(client):
    bad = client.post(
        "/api/evaluate",
        json={"rainfall_intensity": 200, "cumulative_rain": 0, "water_level": 0},
    )
    assert bad.status_code == 422
    good = client.post("/api/evaluate", json=_payload(SCENARIOS[4]))
    assert good.status_code == 200
    assert good.json()["tier"] == "WARNING"


# ---------------------------------------------------------------------------
# Batch evaluation
# ---------------------------------------------------------------------------


def test_batch_matches_individual_evaluations(client):
    rows = [
        [scenario["rainfall_intensity"], scenario["cumulative_rain"], scenario["water_level"]]
        for scenario in SCENARIOS
    ]
    response = client.post("/api/evaluate/batch", json={"rows": rows})
    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == len(rows)
    for row, result in zip(rows, results, strict=True):
        single = client.post(
            "/api/evaluate",
            json=dict(
                zip(
                    ("rainfall_intensity", "cumulative_rain", "water_level"),
                    row,
                    strict=True,
                )
            ),
        ).json()
        assert result == single

    empty = client.post("/api/evaluate/batch", json={"rows": []})
    assert empty.status_code == 200
    assert empty.json() == {"results": []}


def test_batch_rejects_too_many_rows(client):
    response = client.post(
        "/api/evaluate/batch", json={"rows": [[0, 0, 10]] * 101}
    )
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail[0]["field"] == "rows"
    assert "100" in detail[0]["message"]


def test_batch_reports_row_indexed_errors(client):
    bad_value = client.post(
        "/api/evaluate/batch", json={"rows": [[0, 0, 10], [5, "x", 10]]}
    )
    assert bad_value.status_code == 422
    detail = bad_value.json()["detail"]
    assert detail[0]["field"] == "rows[1].cumulative_rain"
    assert detail[0]["message"].startswith("rows[1]: ")

    bad_shape = client.post(
        "/api/evaluate/batch", json={"rows": [[0, 0, 10, 20]]}
    )
    assert bad_shape.status_code == 422
    assert bad_shape.json()["detail"][0]["field"] == "rows[0]"


# ---------------------------------------------------------------------------
# FIS data endpoints
# ---------------------------------------------------------------------------


def test_memberships_endpoint_matches_core_handles(client):
    response = client.get("/api/fis/memberships", params={"points": 101})
    assert response.status_code == 200
    payload = response.json()

    variables = payload["variables"]
    assert list(variables) == [
        "rainfall_intensity",
        "cumulative_rain",
        "water_level",
        "flood_risk",
    ]
    for key, variable in variables.items():
        assert tuple(variable["range"]) == VARIABLE_RANGES[key]
        assert len(variable["x"]) == 101
        assert len(variable["terms"]) == len(MEMBERSHIP_FUNCTIONS[key])
        assert [term["name"] for term in variable["terms"]] == list(
            MEMBERSHIP_FUNCTIONS[key]
        )
        for term in variable["terms"]:
            kind, params = MEMBERSHIP_FUNCTIONS[key][term["name"]]
            assert term["kind"] == kind
            assert term["params"] == [float(param) for param in params]
            assert len(term["y"]) == len(variable["x"])
            assert all(0.0 <= value <= 1.0 for value in term["y"])
        if variable["role"] == "input":
            # Input cores tile each universe: one term is fully true everywhere.
            peaks = [
                max(term["y"][index] for term in variable["terms"])
                for index in range(len(variable["x"]))
            ]
            assert min(peaks) == pytest.approx(1.0, abs=1e-6)

    assert client.get("/api/fis/memberships", params={"points": 5}).status_code == 422


def test_rules_endpoint_matches_rule_table(client):
    response = client.get("/api/fis/rules")
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 36
    rules = payload["rules"]
    assert [rule["id"] for rule in rules] == [f"R{i:02d}" for i in range(1, 37)]
    for rule, ((rain, cum, water), risk) in zip(
        rules, RULE_TABLE.items(), strict=True
    ):
        assert (rule["rainfall"], rule["cumulative"], rule["water"]) == (
            rain,
            cum,
            water,
        )
        assert rule["risk"] == risk
        assert rule["label"] == f"{rule['id']}: {rain} + {cum} + {water} -> {risk}"


def test_activation_endpoint_exposes_firings_and_output_set(client):
    response = client.post("/api/fis/activation", json=SAMPLE_VALUES)
    assert response.status_code == 200
    payload = response.json()

    single = client.post("/api/evaluate", json=SAMPLE_VALUES).json()
    assert payload["result"] == single
    assert payload["inputs"] == {
        "rainfall_intensity": 20.0,
        "cumulative_rain": 60.0,
        "water_level": 95.0,
    }

    degrees = {
        key: {item["term"]: item["degree"] for item in items}
        for key, items in payload["memberships"].items()
    }
    assert list(degrees) == ["rainfall_intensity", "cumulative_rain", "water_level"]
    assert all(0.0 <= value <= 1.0 for values in degrees.values() for value in values.values())
    # Fully-true cores: at 20 mm/h Moderate is 1; at 60 mm Medium is 1; at 95% Critical is 1.
    assert degrees["rainfall_intensity"]["Moderate"] == 1.0
    assert degrees["cumulative_rain"]["Medium"] == 1.0
    assert degrees["water_level"]["Critical"] == 1.0

    rules = payload["rules"]
    assert len(rules) == 36
    active = [rule for rule in rules if rule["firing_strength"] > 0]
    assert active
    for rule in rules:
        expected = min(
            degrees["rainfall_intensity"][rule["rainfall"]],
            degrees["cumulative_rain"][rule["cumulative"]],
            degrees["water_level"][rule["water"]],
        )
        assert rule["firing_strength"] == pytest.approx(expected, abs=1e-5)

    output = payload["output"]
    assert len(output["x"]) == len(output["aggregate"]) == 201
    assert max(output["aggregate"]) > 0
    assert [term["term"] for term in output["terms"]] == list(
        MEMBERSHIP_FUNCTIONS["flood_risk"]
    )
    for term in output["terms"]:
        assert len(term["y"]) == len(output["x"])
        assert all(0.0 <= value <= 1.0 for value in term["y"])

    bad = client.post(
        "/api/fis/activation",
        json={**SAMPLE_VALUES, "water_level": 500},
    )
    assert bad.status_code == 422


def test_surface_endpoint_matches_live_evaluations(client):
    response = client.get("/api/fis/surface")
    assert response.status_code == 200
    payload = response.json()
    surfaces = payload["surfaces"]
    assert [surface["id"] for surface in surfaces] == [
        "rainfall-water",
        "rainfall-cumulative",
        "cumulative-water",
    ]
    for surface in surfaces:
        assert len(surface["z"]) == len(surface["y"]["values"])
        assert all(len(row) == len(surface["x"]["values"]) for row in surface["z"])
        assert all(0.0 <= value <= 100.0 for row in surface["z"] for value in row)

        fixed = {item["key"]: item["value"] for item in surface["fixed"]}
        for y_index, x_index in ((0, 0), (7, 13), (20, 20)):
            body = {
                **fixed,
                surface["x"]["key"]: surface["x"]["values"][x_index],
                surface["y"]["key"]: surface["y"]["values"][y_index],
            }
            live = client.post("/api/evaluate", json=body)
            assert live.status_code == 200
            assert surface["z"][y_index][x_index] == pytest.approx(
                live.json()["score"], abs=1e-4
            )


# ---------------------------------------------------------------------------
# Backtest
# ---------------------------------------------------------------------------


def test_backtest_empty_state_when_no_data(client, tmp_path, monkeypatch):
    monkeypatch.setenv("FLOODGUARD_DATA_DIR", str(tmp_path))
    events = client.get("/api/backtest/events")
    assert events.status_code == 200
    assert events.json() == {"events": []}

    missing = client.get("/api/backtest/events/demo")
    assert missing.status_code == 404


def _write_backtest_data(root: Path) -> list[tuple[str, float, float, float]]:
    events_dir = root / "events"
    events_dir.mkdir()
    (root / "events.json").write_text(
        json.dumps(
            [
                {
                    "id": "storm-demo",
                    "title": "Storm demo",
                    "location": "Kuala Lumpur",
                    "kind": "storm",
                },
                {"id": "broken-demo", "title": "Broken CSV demo"},
            ]
        ),
        encoding="utf-8",
    )
    samples = [
        ("2026-12-01T00:00:00+08:00", 0.0, 0.0, 10.0),
        ("2026-12-01T01:00:00+08:00", 20.0, 20.0, 60.0),
        ("2026-12-01T02:00:00+08:00", 85.0, 105.0, 95.0),
    ]
    lines = ["timestamp,rainfall_intensity,cumulative_rain,water_level"]
    lines += [
        f"{timestamp},{rain},{cum},{water}"
        for timestamp, rain, cum, water in samples
    ]
    (events_dir / "storm-demo.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (events_dir / "broken-demo.csv").write_text(
        "timestamp,rainfall_intensity,water_level\n2026-12-01T00:00:00,1,2\n",
        encoding="utf-8",
    )
    return samples


def test_backtest_scores_events_with_the_core(client, tmp_path, monkeypatch):
    monkeypatch.setenv("FLOODGUARD_DATA_DIR", str(tmp_path))
    samples = _write_backtest_data(tmp_path)

    events = client.get("/api/backtest/events")
    assert events.status_code == 200
    assert [item["id"] for item in events.json()["events"]] == [
        "storm-demo",
        "broken-demo",
    ]

    response = client.get("/api/backtest/events/storm-demo")
    assert response.status_code == 200
    payload = response.json()
    assert payload["event"]["title"] == "Storm demo"
    points = payload["points"]
    assert len(points) == len(samples)
    for point, (timestamp, rain, cum, water) in zip(points, samples, strict=True):
        single = client.post(
            "/api/evaluate",
            json={
                "rainfall_intensity": rain,
                "cumulative_rain": cum,
                "water_level": water,
            },
        ).json()
        assert point["timestamp"] == timestamp
        assert (point["rainfall_intensity"], point["cumulative_rain"], point["water_level"]) == (rain, cum, water)
        assert point["score"] == pytest.approx(single["score"], abs=1e-4)
        assert point["tier"] == single["tier"]

    summary = payload["summary"]
    assert summary["rows"] == 3
    assert summary["first_timestamp"] == samples[0][0]
    assert summary["last_timestamp"] == samples[-1][0]
    assert summary["tier_counts"] == {code: summary["tier_counts"][code] for code in TIER_CODES}
    assert sum(summary["tier_counts"].values()) == 3
    peak = max(points, key=lambda item: item["score"])
    assert summary["max_score"] == peak["score"]
    assert summary["max_tier"] == peak["tier"]
    assert summary["max_score_timestamp"] == peak["timestamp"]

    broken = client.get("/api/backtest/events/broken-demo")
    assert broken.status_code == 503
    assert "missing required columns" in broken.json()["detail"]

    unknown = client.get("/api/backtest/events/not-there")
    assert unknown.status_code == 404


# ---------------------------------------------------------------------------
# Thread safety
# ---------------------------------------------------------------------------


def test_engine_serialises_concurrent_evaluations():
    engine = AdvisorEngine()
    expected = {
        scenario["id"]: (
            EXPECTED_SCORES[scenario["id"]],
            scenario["expected_tier"],
        )
        for scenario in SCENARIOS
    }

    def run(index: int):
        scenario = SCENARIOS[index % len(SCENARIOS)]
        result = engine.evaluate(
            scenario["rainfall_intensity"],
            scenario["cumulative_rain"],
            scenario["water_level"],
        )
        return scenario["id"], round(result.score, 4), result.tier

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(run, range(64)))

    for scenario_id, score, tier in outcomes:
        expected_score, expected_tier = expected[scenario_id]
        assert score == pytest.approx(expected_score, abs=1e-4)
        assert tier == expected_tier
