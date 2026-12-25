# Core Fuzzy System — Handoff and Verification Guide

**Status:** Core v1 implemented and self-verified; peer usability pilot pending  
**Owner:** Fuzzy logic core developer  
**Last updated:** 18 December 2026  

This document is the contract for using the core. The core is a pure Python
library: it does not fetch data, normalise river levels, plot figures, or
provide a frontend.

---

## 1. Files

| Path | Purpose |
|---|---|
| `src/fuzzy_advisor.py` | Complete FIS, inference engine, validation, tiering, and public API |
| `src/__init__.py` | Convenience exports |
| `tests/test_fuzzy_advisor.py` | Automated unit, scenario, coverage, and monotonicity tests |
| `examples/core_usage.py` | Executable smoke check: scenarios, advisories, batch timing |
| `requirements.txt` | Runtime dependencies |
| `requirements-dev.txt` | Runtime dependencies plus `pytest` |
| `pyproject.toml` | Pytest configuration |
| `progress.md` | Progress tracker and remaining pilot steps |

The project was set up in a local `.venv` (not intended for sharing). Teammates
should create their own environment from `requirements-dev.txt`.

---

## 2. Quick start

From the project root (`MyFloodGuard/`):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe examples\core_usage.py
```

Tested environment on 18 December 2026:

- Python 3.13.0 (Windows)
- `numpy` 2.5.5
- `scikit-fuzzy` 0.5.0
- `scipy` 1.18.1
- `networkx` 3.7
- `pytest` 9.2.0

`requirements.txt` lists compatible version ranges. `scipy` and `networkx` are
listed explicitly because `scikit-fuzzy` 0.5.0 did not install them
automatically in this environment.

---

## 3. Using the core

```python
from src.fuzzy_advisor import FloodRiskAdvisor, classify_score

advisor = FloodRiskAdvisor()

result = advisor.evaluate(
    rainfall_intensity=20.0,   # mm/h, [0, 100]
    cumulative_rain=60.0,      # mm,   [0, 150]
    water_level=95.0,          # %,    [0, 120], already normalised and clipped
)

print(result.score)            # full-precision centroid in [0, 100]
print(result.tier)             # SAFE | WATCH | ALERT | WARNING | SEVERE
print(result.advisory)         # deterministic advisory message
print(result.as_dict())        # {'score': ..., 'tier': ..., 'advisory': ...}
```

Batch usage:

```python
rows = [
    (0.0, 0.0, 10.0),
    (85.0, 60.0, 20.0),
]
results = advisor.evaluate_many(rows)
```

`evaluate_many` also accepts generators. Each row must contain exactly three
values in the order `(rainfall_intensity, cumulative_rain, water_level)`.
No pandas dependency is required.

### Input contract

| Input | Meaning | Unit and inclusive range | Owner of preparation |
|---|---|---|---|
| `rainfall_intensity` | One-hour rainfall intensity | mm/h, `[0, 100]` | Data layer |
| `cumulative_rain` | Trailing three-hour rainfall total, **including the current hour** | mm, `[0, 150]` | Data layer |
| `water_level` | Water level as `%` of normal-to-danger range, normalised and clipped | `%`, `[0, 120]` | Data layer |

- The core never clips inputs.
- Non-numeric, boolean, non-finite, or out-of-range values raise `ValueError`.
- Error messages identify the offending field and accepted bounds.
- `evaluate_many` prefixes errors with the failing row index, e.g. `rows[3]: ...`.

### Output contract

- `score` is a full-precision float; the core does not round it. Display layers
  should format it (for example, two decimal places).
- Classification uses the unrounded score.
- Tier boundaries are `SAFE <25`, `WATCH <45`, `ALERT <65`, `WARNING <85`,
  and `SEVERE` for `85 <= score <= 100`.
- `RiskResult` is immutable; `as_dict()` returns a plain dictionary.

### Attributes available for plotting/validation

All are exposed for **read-only inspection**; do not mutate them:

| Attribute | Type |
|---|---|
| `advisor.rainfall_intensity` | `skfuzzy.control.Antecedent` |
| `advisor.cumulative_rain` | `skfuzzy.control.Antecedent` |
| `advisor.water_level` | `skfuzzy.control.Antecedent` |
| `advisor.flood_risk` | `skfuzzy.control.Consequent` |
| `advisor.rules` | tuple of 36 `skfuzzy.control.Rule` objects |
| `advisor.control_system` | `skfuzzy.control.ControlSystem` |
| `advisor.simulation` | reusable `ControlSystemSimulation` |
| `advisor.resolution` | universe step size (`0.1` by default) |

Each variable exposes `.universe` and `.terms`; for example,
`advisor.rainfall_intensity["Heavy"].mf` is the membership array.
Module constants such as `MEMBERSHIP_FUNCTIONS`, `RULE_TABLE`,
`TIER_DEFINITIONS`, and `TIER_ADVISORIES` are also importable.

One advisor instance owns one simulation and is **not thread-safe**. Use one
instance per thread, or evaluate sequentially.

---

## 4. Frozen v1 design

### Inference

- Mamdani inference with AND = minimum and OR = maximum; v1 has no OR rules.
- Implication = minimum via `scikit-fuzzy` rule activation.
- Aggregation = maximum via the consequent's `accumulation_max`.
- Defuzzification = centroid over `[0, 100]` on a `0.1` grid.
- Rules are generated deterministically from one `RULE_TABLE`; each is
  labelled `R01` through `R36` with its linguistic meaning.

### Membership functions

All input terms use trapezoids with overlapping **fully-true cores** that tile
each universe. This is the one calibration change made during implementation;
see Section 6 for why.

| Variable | Term | Function and breakpoints |
|---|---|---|
| Rainfall `[0,100]` | `Light` | `trapmf [0, 0, 10, 22]` |
|  | `Moderate` | `trapmf [2, 10, 30, 42]` |
|  | `Heavy` | `trapmf [18, 30, 60, 72]` |
|  | `Very_Heavy` | `trapmf [50, 60, 100, 100]` |
| Cumulative rain `[0,150]` | `Low` | `trapmf [0, 0, 30, 50]` |
|  | `Medium` | `trapmf [10, 30, 80, 100]` |
|  | `High` | `trapmf [60, 80, 150, 150]` |
| Water level `[0,120]` | `Normal` | `trapmf [0, 0, 45, 65]` |
|  | `Elevated` | `trapmf [25, 45, 90, 100]` |
|  | `Critical` | `trapmf [75, 90, 120, 120]` |
| Risk `[0,100]` | `Very_Low` | `trapmf [0, 0, 10, 30]` |
|  | `Low` | `trimf [10, 30, 50]` |
|  | `Moderate` | `trimf [30, 50, 70]` |
|  | `High` | `trimf [50, 70, 90]` |
|  | `Severe` | `trapmf [70, 90, 100, 100]` |

Fully-true input cores:

- Rainfall: `[0,10]`, `[10,30]`, `[30,60]`, `[60,100]`
- Cumulative rain: `[0,30]`, `[30,80]`, `[80,150]`
- Water level: `[0,45]`, `[45,90]`, `[90,120]`

At every crisp input value, at least one term has membership exactly `1`.
The output sets sum to `1` at every score, and their individual centroids are
approximately `10.8`, `30`, `50`, `70`, and `89.2`.

### Rule base

Legend: **VL** = Very_Low, **L** = Low, **M** = Moderate, **H** = High,
**S** = Severe.

| Rainfall | 3-hour cumulative | Normal water | Elevated water | Critical water |
|---|---|---:|---:|---:|
| Light | Low | VL | L | H |
| Light | Medium | L | M | H |
| Light | High | M | H | H |
| Moderate | Low | L | M | H |
| Moderate | Medium | M | H | H |
| Moderate | High | M | H | S |
| Heavy | Low | M | H | S |
| Heavy | Medium | H | H | S |
| Heavy | High | H | S | S |
| Very_Heavy | Low | H | S | S |
| Very_Heavy | Medium | S | S | S |
| Very_Heavy | High | S | S | S |

There are 12 rows × 3 water-level columns = 36 rules. The report and code
should use this same table.

---

## 5. Self-verification results (18 December 2026)

### Automated tests

`pytest -q`: **87 passed**.

Coverage includes:

- exact 36-rule completeness and deterministic labels;
- variables, universes, steps, term names, and MF arrays matching the spec;
- at least one membership-1 term at every input grid point;
- balanced output partition and single-term centroids;
- Mamdani/centroid configuration;
- tier boundaries at 0, 25, 45, 65, 85, and 100;
- 22+ invalid-input cases across all three fields;
- 9 calibrated scenarios covering all five tiers;
- batch equivalence, row error reporting, empty batch, repeated calls, and
  out-of-order state isolation;
- coarse 3D grid coverage (1,170 points), dense axis slices, and transition
  points;
- resolution stability (`0.1` vs `0.05`, observed difference below `0.001`);
- invalid resolution handling.

### Calibrated scenarios

| Scenario | Rain | Cum. | Water | Score | Tier |
|---|---:|---:|---:|---:|---|
| Dry day, normal drains | 0 | 0 | 10 | 10.83 | SAFE |
| Light rain, normal drains | 5 | 15 | 25 | 23.88 | SAFE |
| Watch boundary | 10 | 30 | 45 | 40.26 | WATCH |
| Light rain, high water below danger | 5 | 15 | 90 | 50.00 | ALERT |
| Light rain, critical drains | 5 | 15 | 100 | 70.00 | WARNING |
| Moderate rain, critical drains | 20 | 60 | 95 | 68.12 | WARNING |
| Prolonged moderate, elevated | 25 | 90 | 70 | 76.85 | WARNING |
| Cloudburst, normal drains | 85 | 60 | 20 | 89.17 | SEVERE |
| All inputs at maximum | 100 | 150 | 120 | 89.17 | SEVERE |

### Performance (this Windows machine)

- First single evaluation: roughly 8–10 ms.
- `evaluate_many` on 1,000 varied rows: **9.24 s** (about 9.2 ms/row), including
  both scenario and batch checks in `examples/core_usage.py`.
- Changing from `0.1` to `0.05` resolution has negligible effect on scenario
  scores (observed maximum difference about `0.00005`).

---

## 6. Calibration note and known behaviours

### 6.1 Calibration change to input membership overlaps

The earlier proposed input design used triangles for interior terms. During
calibration, tests found that the combined rainfall membership dipped in the
transition valleys and produced **centroid score drops of up to about 2.4
points** when an input increased while other inputs were in transition. For
example, increasing rainfall from 20 to 30 mm/h at cumulative rain 100 mm and
critical water could lower the score from about 84.3 to 81.9 within the same
WARNING tier.

To correct this, input terms were changed to trapezoids whose fully-true cores
tile each universe, as listed above. This keeps a membership-1 term active
everywhere and ties the cores directly to the established intervals:

- rainfall at 0–10, 10–30, 30–60, 60–100 mm/h;
- cumulative rain at 0–30, 30–80, 80–150 mm;
- water level at 0–45, 45–90, 90–120%.

### 6.2 JPS water-level calibration

The Light hourly rain, Low three-hour rain, and Critical water rule now returns
High fuzzy risk. The Elevated water membership falls to zero at 100% of the
station's Normal-to-Danger range. With these settings, the model rated all 49
JPS Danger readings in the calibration run and all eight in the 30-row holdout
as WARNING or higher. All 16 held-out below-Alert readings stayed below
WARNING. These checks measure agreement with JPS gauge status.

### 6.3 Monotonicity is exact for tiers and approximate for raw scores

With the calibrated MFs, **risk tiers never decrease** when any input increases
in the tested grids and slices. Raw centroid scores can still show tiny local
reversals (observed maximum under 0.15 points) at some simultaneous
overlap-transition points because min–max aggregation retains clipped lower
output terms while higher terms change. The test suite therefore requires
scores not to fall by more than **0.2 points** while requiring tiers to be
non-decreasing. Do not describe raw centroid scores as strictly monotonic at
every real-valued point; describe tiers as monotonic and score reversals as
numerically small.

### 6.3 Effective centroid range

Because `Very_Low` and `Severe` are shoulder trapezoids, centroid outputs fall
between approximately **10.83 and 89.17**, even though the score universe and
tiers span `0–100`. All five tiers are reachable. Display formatting should not
assume scores near 0 or 100.

### 6.4 Wording and versions

- Advisory messages are in `TIER_ADVISORIES`; the team may approve revised
  wording without changing the inference engine.
- `scikit-fuzzy` 0.5.0 emits a harmless NumPy deprecation warning internally;
  the pytest configuration filters that specific upstream warning.
- Keep the environment reproducible; if using another Python version, verify
  `requirements-dev.txt` installs and the full suite passes before relying on it.

---

## 7. Peer usability pilot checklist

The core is self-verified. Before full downstream development begins, the team
should complete this short pilot using only this document.

### Data / validation teammate
- [ ] Create a fresh environment from `requirements-dev.txt`
- [ ] Run `pytest -q` and `python examples/core_usage.py`
- [ ] Evaluate 8–12 scenario rows through `evaluate_many` without editing core
- [ ] Confirm trailing 3-hour rain and water-level normalisation match Section 3
- [ ] Record any mismatch with exact input triplet and result

### Visualisation / demo owner
- [ ] Access MF arrays through the exposed variable attributes
- [ ] Produce one basic MF plot and one basic control-surface or activation check
- [ ] Confirm no private internals or core edits are required
- [ ] Note which handles were used and any missing handle

### Lead / documentation teammate
- [ ] Follow Section 3 with fresh eyes
- [ ] Check scenario results and advisory wording are understandable and sensible
- [ ] Confirm the rule table in Section 4 matches the report table

### Pilot sign-off
- [ ] No core edits were needed to call the API
- [ ] All nine scenario tiers match the agreed expectations
- [ ] Invalid inputs produce clear field-specific errors
- [ ] Required plotting data is accessible
- [ ] Performance is acceptable for the planned backtest and surface work

Record pilot date, testers, any fixes, and rerun results here after the pilot.
