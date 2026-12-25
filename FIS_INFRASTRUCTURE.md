# FIS Infrastructure — Urban Flash Flood Risk Advisor

**Project:** WID3007 Fuzzy Logic — Group Assignment  
**Core version:** v1 (self-verified; peer usability pilot and freeze pending)  
**Implementation:** Python 3.13.0, `numpy` 2.5.5, `scikit-fuzzy` 0.5.0  
**Primary source:** `src/fuzzy_advisor.py`  
**Last documented:** 18 December 2026  

This document describes the fuzzy inference system (FIS) infrastructure that is
currently built. It explains the architecture, knowledge base, inference
pipeline, public interface, verification evidence, and limits of the core.

---

## 1. Purpose and scope

### 1.1 What the FIS infrastructure does

The core is a reusable Python library that:

1. Accepts three numerical flood-risk indicators:
   - current one-hour rainfall intensity;
   - rainfall accumulated over the trailing three hours;
   - river/drain water level expressed as a percentage of the
     normal-to-danger range.
2. Converts those crisp numbers into fuzzy membership degrees.
3. Evaluates a complete 36-rule Mamdani knowledge base.
4. Combines the fired rules and computes a crisp risk score from 0 to 100
   using centroid defuzzification.
5. Classifies that score into one of five risk tiers and returns a fixed
   advisory message.
6. Validates inputs and reports clear errors for invalid or out-of-range data.
7. Exposes its internal fuzzy variables so other team members can create
   plots and validation visualisations without reimplementing the FIS.

The core is implemented as a **single reusable module** plus a small package
export file. It is intended to be imported by validation scripts, notebooks,
plotting code, or a future frontend.

### 1.2 What the FIS infrastructure does not do

The following are deliberately outside the core:

- downloading Open-Meteo or JPS data;
- cleaning CSV files or joining time series;
- calculating the trailing three-hour rainfall total;
- converting river levels from metres to a normalised percentage;
- clipping out-of-range inputs;
- drawing membership, activation, surface, or time-series plots;
- fetching or storing historical observations;
- providing a command-line or Streamlit frontend;
- writing the report, presentation, or video.

Those tasks consume the core through its public interface but do not modify
the FIS implementation.

### 1.3 Current maturity

| Aspect | Status |
|---|---|
| Core implementation | Complete |
| Automated tests | 87 passed |
| Scenario calibration | Complete for 8 representative scenarios |
| Self-verification script | Complete and passing |
| Peer usability pilot | Pending |
| Freeze/sign-off | Pending pilot |
| Use with real Malaysian historical data | Not yet done by the core team |
| Frontend, plots, report, video | Not part of core; still team work |

The system is therefore **built and internally verified**, but it has not yet
been proven against real flood events. Its outputs should be described as
risk-advisor outputs, not guaranteed flood predictions.

---

## 2. High-level architecture

```text
 Caller: validation script / notebook / future frontend
                │
                ▼
      FloodRiskAdvisor.evaluate(r, c, w)
                │
                ▼
       Input validation (_coerce_bounded)
       - real number?
       - finite?
       - inside inclusive range?
                │
                ▼
    Load values into ControlSystemSimulation
                │
                ▼
          Fuzzification
   ┌────────────┬──────────────┬─────────────┐
   │ Rainfall   │ 3-hour rain  │ Water level │
   │ 4 terms    │ 3 terms      │ 3 terms     │
   └────────────┴──────────────┴─────────────┘
                │
                ▼
      36 Mamdani rules: IF ... AND ... THEN risk
      AND firing strength = minimum membership
                │
                ▼
   Consequent flood_risk (5 membership sets)
   Each rule clips its output set at firing strength
   Overlapping rule outputs are combined by maximum
                │
                ▼
     Centroid defuzzification over [0, 100]
                │
                ▼
     Numeric sanity check: finite and inside [0, 100]
                │
                ▼
       classify_score(score) → tier code
                │
                ▼
   RiskResult(score, tier, advisory) and .as_dict()
```

### 2.1 Pipeline stages and implementation objects

| Stage | What happens | Main code element |
|---|---|---|
| 1. Validate inputs | Convert to `float`, reject booleans/non-real/non-finite/out-of-range values | `_coerce_bounded()` |
| 2. Populate simulation | Put validated values into the reusable `scikit-fuzzy` simulation | `FloodRiskAdvisor.evaluate()` |
| 3. Fuzzify | Evaluate each membership function on its discrete universe | `Antecedent` objects built in `FloodRiskAdvisor.__init__()` |
| 4. Rule evaluation | For each of 36 rules, compute minimum of three antecedent membership degrees | `ctrl.Rule` with `and_func=np.fmin` |
| 5. Consequent activation | Clip each rule's output membership set at the firing strength | `scikit-fuzzy` Mamdani rule activation |
| 6. Aggregation | Combine rule contributions to each risk term by maximum | `Consequent` accumulation method `accumulation_max` |
| 7. Defuzzify | Compute the centroid of the aggregated risk set | `flood_risk` consequent with `defuzzify_method="centroid"` |
| 8. Classify | Compare crisp score with tier upper bounds | `classify_score()` |
| 9. Package result | Return immutable result object | `RiskResult` |

---

## 3. Code and file map

### 3.1 Files relevant to the core

| File | Role |
|---|---|
| `src/fuzzy_advisor.py` | Full core implementation: constants, MF specs, rule table, tier definitions, validation helpers, inference class |
| `src/__init__.py` | Re-exports the main public core objects |
| `tests/test_fuzzy_advisor.py` | Automated tests for structure, MFs, validation, tiers, scenarios, grids, resolution |
| `examples/core_usage.py` | Executable smoke check for nine scenarios and a 1,000-row batch |
| `pyproject.toml` | Pytest path, test directory, and warning filter configuration |
| `requirements.txt` | Runtime dependency ranges |
| `requirements-dev.txt` | Runtime dependencies plus `pytest` |
| `FIS_INFRASTRUCTURE.md` | This architecture/design reference |
| `CORE_HANDOFF.md` | User-facing handoff guide, calibration note, and pilot checklist |
| `README.md` | Plain-language project overview and remaining team work |
| `progress.md` | Current task tracker |

### 3.2 Structure inside `src/fuzzy_advisor.py`

The module is arranged from specification constants to helpers to the public
class:

1. Module docstring (input contract, output, inference, thread-safety note).
2. Public specification constants and membership-function table.
3. Rule conclusions and expanded 36-entry `RULE_TABLE`.
4. `TierDefinition` dataclass and tier/advisory constants.
5. `RiskResult` dataclass.
6. Internal validation and construction helpers.
7. `classify_score()` public helper.
8. `FloodRiskAdvisor` public class.

---

## 4. Runtime environment and dependencies

### 4.1 Tested versions

- Python 3.13.0 on Windows
- `numpy` 2.5.5
- `scikit-fuzzy` 0.5.0
- `scipy` 1.18.1
- `networkx` 3.7
- `pytest` 9.2.0

`requirements.txt` uses compatible ranges rather than exact pins:

```text
numpy>=2.0,<3
scikit-fuzzy>=0.5,<0.6
scipy>=1.14,<2
networkx>=3.0,<4
```

`scipy` and `networkx` are listed explicitly because `scikit-fuzzy` 0.5.0 did
not install them automatically in the test environment, and `scikit-fuzzy`
fails to import without them.

### 4.2 Notes on scikit-fuzzy

- `scikit-fuzzy` provides the `Antecedent`, `Consequent`, `Rule`,
  `ControlSystem`, and `ControlSystemSimulation` classes used by the core.
- Its Mamdani path applies minimum implication when clipping rule outputs and
  maximum accumulation across rules. The code verifies the configured output
  aggregation and centroid setting after construction.
- On NumPy 2.5+, an internal `scikit-fuzzy` call emits a harmless
  `DeprecationWarning` about passing more than two positional arguments to
  `np.maximum`/`np.minimum`. Pytest is configured to ignore only that specific
  warning. The warning does not affect outputs.

---

## 5. Input and output specification

### 5.1 Input contract

| Input | Meaning | Unit | Universe | Accepted values |
|---|---|---|---|---|
| `rainfall_intensity` | Rainfall during the current hour | mm/h | `[0, 100]` | finite real number, inclusive |
| `cumulative_rain` | Trailing 3-hour rainfall total, including the current hour | mm | `[0, 150]` | finite real number, inclusive |
| `water_level` | River/drain level as `%` of normal-to-danger range | % | `[0, 120]` | finite real number, inclusive |

### 5.2 Upstream preparation required

The core assumes the data layer has already done the following:

1. **Rainfall intensity:** provide an hourly rainfall amount expressed as mm/h.
2. **Cumulative rain:** compute the trailing 3-hour total:

   ```text
   cumulative_rain(t) = rain(t) + rain(t-1) + rain(t-2)
   ```

   The current hour is included.
3. **Water-level normalisation:** convert a station's metered level to a common
   percentage using its normal and danger thresholds:

   ```text
   water_level(%) =
       ((current_level - normal_level)
        / (danger_level - normal_level)) × 100
   ```

   Clamp the result to `[0, 120]` before passing it to the core.

The core does no fetching, no unit conversion, and no clipping. It validates
and rejects values outside the agreed ranges.

### 5.3 Output contract

`evaluate()` returns an immutable `RiskResult`:

| Field | Type | Meaning |
|---|---|---|
| `score` | `float` | Full-precision centroid score in `[0, 100]` |
| `tier` | `str` | Crisp advisory code: `SAFE`, `WATCH`, `ALERT`, `WARNING`, `SEVERE` |
| `advisory` | `str` | Draft action/advice text for that tier |

`RiskResult.as_dict()` returns:

```python
{"score": float, "tier": str, "advisory": str}
```

The core does not round `score`. Formatting is left to the presentation layer.

---

## 6. Knowledge base: membership functions

### 6.1 Linguistic variables and terms

| Variable | Role | Universe | Terms |
|---|---|---|---|
| `rainfall_intensity` | Antecedent | `[0, 100]` | `Light`, `Moderate`, `Heavy`, `Very_Heavy` |
| `cumulative_rain` | Antecedent | `[0, 150]` | `Low`, `Medium`, `High` |
| `water_level` | Antecedent | `[0, 120]` | `Normal`, `Elevated`, `Critical` |
| `flood_risk` | Consequent | `[0, 100]` | `Very_Low`, `Low`, `Moderate`, `High`, `Severe` |

The terms are stored in insertion order. The variable structures are normal
`scikit-fuzzy` `Antecedent` and `Consequent` objects.

### 6.2 Membership-function definition format

Each term is defined as a pair `(kind, breakpoints)`:

- **Triangular membership function (`trimf`):** three parameters `[a, b, c]`;
  membership rises from `a` to `1` at `b`, then falls to `0` at `c`.
- **Trapezoidal membership function (`trapmf`):** four parameters
  `[a, b, c, d]`; membership rises from `a` to `1` at `b`, stays at `1`
  between `b` and `c`, then falls to `0` at `d`.
- Edge trapezoids use repeated endpoints (`a=b` or `c=d`) to create a shoulder
  that remains at membership `1` out to the edge of the universe.

The formulas are the standard piecewise-linear expressions:

```text
trimf(x; a, b, c) = max(min((x-a)/(b-a), (c-x)/(c-b)), 0)

trapmf(x; a, b, c, d) =
    max(min((x-a)/(b-a), 1, (d-x)/(d-c)), 0)
```

### 6.3 Final v1 membership functions

#### Rainfall intensity — `[0, 100]` mm/h

| Term | Kind | Breakpoints |
|---|---|---|
| `Light` | `trapmf` | `[0, 0, 10, 22]` |
| `Moderate` | `trapmf` | `[2, 10, 30, 42]` |
| `Heavy` | `trapmf` | `[18, 30, 60, 72]` |
| `Very_Heavy` | `trapmf` | `[50, 60, 100, 100]` |

#### Cumulative rain — `[0, 150]` mm

| Term | Kind | Breakpoints |
|---|---|---|
| `Low` | `trapmf` | `[0, 0, 30, 50]` |
| `Medium` | `trapmf` | `[10, 30, 80, 100]` |
| `High` | `trapmf` | `[60, 80, 150, 150]` |

#### Water level — `[0, 120]`%

| Term | Kind | Breakpoints |
|---|---|---|
| `Normal` | `trapmf` | `[0, 0, 45, 65]` |
| `Elevated` | `trapmf` | `[25, 45, 90, 100]` |
| `Critical` | `trapmf` | `[75, 90, 120, 120]` |

#### Flood-risk output — `[0, 100]`

| Term | Kind | Breakpoints | Single-term centroid* |
|---|---|---|---|
| `Very_Low` | `trapmf` | `[0, 0, 10, 30]` | ≈ 10.8 |
| `Low` | `trimf` | `[10, 30, 50]` | 30.0 |
| `Moderate` | `trimf` | `[30, 50, 70]` | 50.0 |
| `High` | `trimf` | `[50, 70, 90]` | 70.0 |
| `Severe` | `trapmf` | `[70, 90, 100, 100]` | ≈ 89.2 |

\*Centroid of that output set evaluated on the `0.1` output grid.

### 6.4 Design properties of the input functions

The input terms are **trapezoids whose fully-true cores tile the universe**.
This is a deliberate design choice:

| Input | Fully-true cores |
|---|---|
| Rainfall | `[0,10]`, `[10,30]`, `[30,60]`, `[60,100]` |
| Cumulative rain | `[0,30]`, `[30,80]`, `[80,150]` |
| Water level | `[0,45]`, `[45,90]`, `[90,120]` |

For every crisp value inside a universe, at least one term has membership
exactly `1`. Adjacent terms also overlap on the ramps before/after their cores.
For example, at 10 mm/h both `Light` and `Moderate` have membership `1`; at
30 mm/h both `Moderate` and `Heavy` have membership `1`.

This gives continuous handling of boundary values and avoids the membership
valleys that existed when interior input terms were triangular.

### 6.5 Design properties of the output functions

The five output sets form a symmetric, balanced partition on `[0, 100]`:

- Adjacent memberships cross at `0.5` at scores 20, 40, 60, and 80.
- At every score, the five memberships sum to `1`.
- The set centres are evenly spaced at approximately 10.8, 30, 50, 70, and
  89.2.
- Each single-term centre falls naturally inside its intended advisory band:
  `VERY_LOW → SAFE`, `LOW → WATCH`, `MODERATE → ALERT`, `HIGH → WARNING`,
  `SEVERE → SEVERE`.

### 6.6 Calibration history and rationale

The first proposed input design used triangles for interior terms. During
calibration, grid checks found local score drops of up to about **2.4 points**
when an input increased while other inputs were in transition. For example,
with cumulative rain at 100 mm and water at 100%, increasing rainfall from
20 to 30 mm/h moved the score from about 84.3 down to 81.9, even though the
tier remained `WARNING`.

The cause was a membership valley between adjacent terms combined with
max-min rule aggregation. Input terms were therefore changed to the
overlapping-core trapezoids listed above. The 36 rule conclusions and the five
output membership functions were not changed.

After this calibration:

- every input value has at least one membership-1 term;
- risk tiers never decrease with increasing inputs in tested grids/slices;
- residual raw-score reversals were observed below 0.15 points;
- the test suite enforces a maximum permitted score reversal of `0.2` points
  while requiring tiers to be non-decreasing.

---

## 7. Knowledge base: the 36-rule base

### 7.1 Rule format and count

Each rule has the form:

```text
IF rainfall_intensity is <rain_term>
AND cumulative_rain is <cum_term>
AND water_level is <water_term>
THEN flood_risk is <risk_term>
```

The full rule base is the Cartesian product of the linguistic input terms:

```text
4 rainfall terms × 3 cumulative-rain terms × 3 water-level terms = 36 rules
```

Each antecedent combination produces exactly one risk consequence. There are
no OR clauses, no NOT clauses, and no rule weights in v1; every rule has
implicit weight 1. The guiding principle was that increasing an input should
never lower risk. Some extreme combinations still produce a high risk even
when the remaining inputs are low, which is intentional.

### 7.2 Storage and generation

The source stores 12 short rows in `_RULE_CONCLUSIONS`, each containing the
three consequences for `Normal`, `Elevated`, and `Critical` water levels. The
module expands these into `RULE_TABLE`, a dictionary keyed by the triplet:

```python
RULE_TABLE[(rainfall_term, cumulative_term, water_term)] = risk_term
```

`_build_rules()` then creates one `ctrl.Rule` per dictionary entry with:

- antecedent terms combined using `&` (AND);
- consequent `flood_risk[risk_term]`;
- `and_func=np.fmin`, `or_func=np.fmax`;
- a deterministic label `R01` through `R36`, e.g.
  `R36: Very_Heavy + High + Critical -> Severe`.

This single-table generation ensures rule creation is complete and avoids
hand-typing 36 separate rule statements. At construction time,
`_validate_specification()` verifies:

- the rule table contains exactly 36 entries;
- its key set equals the full Cartesian product of input terms;
- every consequence is one of the five valid risk terms;
- all membership functions have valid kinds, finite ordered parameters within
  their variable's universe;
- all variable term lists match the declared constants.

### 7.3 Complete v1 rule table

Legend: **VL** = `Very_Low`, **L** = `Low`, **M** = `Moderate`,
**H** = `High`, **S** = `Severe`.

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

---

## 8. Inference engine and defuzzification

### 8.1 Input validation

Before changing simulation state, `evaluate()` validates all three arguments
with `_coerce_bounded(value, name, lower, upper)`:

1. Reject `bool` and `numpy.bool_`.
2. Require the value to be a real number (`numbers.Real`, which covers Python
   `int`/`float` and NumPy real scalars).
3. Convert to `float`.
4. Reject `NaN`, positive infinity, and negative infinity.
5. Require the inclusive range `lower <= value <= upper`.

If validation fails, `ValueError` is raised before the simulation is touched.
The error includes the field name, the allowed interval, and the supplied
value where appropriate. Examples:

```text
rainfall_intensity must be in [0, 100] inclusive; got 100.01
cumulative_rain must be a real number in [0, 150]; got '60'
water_level must be finite and in [0, 120]; got nan
```

Booleans are rejected even though `bool` is a subclass of `int`.

### 8.2 Fuzzification

For each antecedent variable and each of its terms, `scikit-fuzzy` evaluates
the stored membership array at the crisp input. This produces a membership
degree between 0 and 1 for each term. Because the input membership functions
have core coverage, each crisp input activates at least one term fully.

The membership arrays are built once during `FloodRiskAdvisor.__init__()` by
`_populate_membership_functions()` using `skfuzzy.trimf` and
`skfuzzy.trapmf` on the variable's universe array.

### 8.3 Rule firing

For rule \(i\):

```text
w_i = min(μ_rainfall_term(r), μ_cumulative_term(c), μ_water_term(w))
```

This is the Mamdani **min** AND operation. `scikit-fuzzy` computes it through
the rule's antecedent aggregation. No OR is used in the current rule base.

### 8.4 Rule output clipping and aggregation

For a rule with firing strength \(w_i\) and consequent membership function
\(\mu_{O_i}(z)\):

```text
clipped rule output = min(w_i, μ_O_i(z))
```

All clipped contributions to each output term are combined by maximum.
The output consequent uses accumulation method `accumulation_max`; the
`FloodRiskAdvisor` constructor checks this property after construction. The
crisp result is not produced by adding rule weights or taking a weighted
average of labels—the complete clipped, aggregated fuzzy set is defuzzified.

### 8.5 Centroid defuzzification

The combined output fuzzy set is \(\mu_{\text{agg}}(z)\) over the risk
universe `z ∈ [0, 100]`. The crisp risk score is:

```text
score = Σ(z_j × μ_agg(z_j)) / Σ μ_agg(z_j)
```

where the sum is evaluated on the discrete grid. The default grid step is
`0.1` for all variables, so the flood-risk output universe has 1,001 points.
The `flood_risk` consequent is created with `defuzzify_method="centroid"` and
verified at runtime.

### 8.6 Numerical checks

After inference, `evaluate()` checks that:

- the `flood_risk` output key exists;
- the returned score is a finite float;
- the score lies in `[0, 100]`.

A missing output or invalid score raises `RuntimeError` rather than silently
returning a bad number. With the complete rule base and covered membership
functions, valid inputs do not hit those paths in tests.

### 8.7 Tier classification and advice

`classify_score(score)` first validates the score as a finite real number in
`[0, 100]`. It then compares the score against ordered upper bounds. Upper
bounds are exclusive except the last tier:

| Tier code | Upper bound | Meaning |
|---|---:|---|
| `SAFE` | 25 | `score < 25` |
| `WATCH` | 45 | `25 <= score < 45` |
| `ALERT` | 65 | `45 <= score < 65` |
| `WARNING` | 85 | `65 <= score < 85` |
| `SEVERE` | 100 | `85 <= score <= 100` |

Boundary behaviour:

- `24.999` → `SAFE`; `25.0` → `WATCH`;
- `44.999` → `WATCH`; `45.0` → `ALERT`;
- `64.999` → `ALERT`; `65.0` → `WARNING`;
- `84.999` → `WARNING`; `85.0` → `SEVERE`;
- `100.0` → `SEVERE`.

The class uses the **unrounded** centroid score, so rounding in a display layer
cannot alter the tier.

### 8.8 Advisory messages

Tier definitions hold draft advisory text:

| Tier | Advisory text currently in the code |
|---|---|
| `SAFE` | Normal drainage conditions. Routine monitoring. |
| `WATCH` | Localized ponding is possible in poor-drainage zones. Stay updated. |
| `ALERT` | High runoff accumulation. Avoid low-lying roads and underpasses. |
| `WARNING` | Flash flooding is likely. Move vehicles to higher ground and prepare drainage or barrier response. |
| `SEVERE` | Imminent or active flash flooding. Issue emergency alerts, evacuate if instructed, and restrict access. |

The wording lives in one constant (`TIER_DEFINITIONS` / `TIER_ADVISORIES`) and
can be revised without changing inference logic, subject to team approval.

### 8.9 Effective score span

Because `Very_Low` and `Severe` are flat-topped shoulder sets, centroid outputs
range from about **10.83** (all-lowest conditions) to **89.17** (all-highest
conditions). All five tiers are reachable, and thresholds up to 100 are still
defined. A display layer should not assume scores will approach 0 or 100.

---

## 9. Public Python interface

### 9.1 `RiskResult`

`RiskResult` is a frozen, slotted dataclass:

| Member | Description |
|---|---|
| `score: float` | Crisp centroid score in `[0, 100]` |
| `tier: str` | One of the five tier codes |
| `advisory: str` | Advisory message from `TIER_ADVISORIES` |
| `as_dict()` | Returns a dictionary with keys `score`, `tier`, `advisory` |

Immutability prevents callers from accidentally changing a result after the
core has returned it.

### 9.2 `FloodRiskAdvisor`

```python
class FloodRiskAdvisor:
    def __init__(self, resolution: float = 0.1) -> None: ...
    def evaluate(
        self,
        rainfall_intensity: float,
        cumulative_rain: float,
        water_level: float,
    ) -> RiskResult: ...
    def evaluate_many(
        self,
        rows: Iterable[tuple[float, float, float]],
    ) -> list[RiskResult]: ...
```

#### Construction and resolution

- Default resolution is `0.1`.
- Allowed resolution must be a finite real number of at least `0.01` and must
  evenly divide each variable range (`100`, `150`, `120`, and output `100`).
- Valid examples: `0.1`, `0.05`, `0.2`, `0.5`, `1.0`.
- Invalid examples: `0`, negative values, booleans, strings, `None`, `NaN`,
  infinity, `0.001`, or values such as `0.3` that do not evenly divide the
  ranges.
- Universes are built with `numpy.linspace`, so the upper endpoint is always
  included exactly.

#### Read-only inspection handles

| Property | Returns |
|---|---|
| `resolution` | The effective float step |
| `rainfall_intensity` | Rainfall `Antecedent` |
| `cumulative_rain` | Cumulative-rain `Antecedent` |
| `water_level` | Water-level `Antecedent` |
| `flood_risk` | Risk `Consequent` |
| `rules` | Tuple of 36 `ctrl.Rule` objects |
| `control_system` | `ctrl.ControlSystem` managing the rules |
| `simulation` | Reusable `ctrl.ControlSystemSimulation` |

These are exposed for plotting and validation. By convention callers must not
mutate them. There is no hard immutability around the underlying
`scikit-fuzzy` objects.

Each variable exposes `.universe`, `.terms`, and term membership arrays, e.g.:

```python
advisor.rainfall_intensity["Heavy"].mf   # length 1001 at resolution 0.1
```

### 9.3 `evaluate()` flow

1. Call `_coerce_bounded()` for all three inputs.
2. Write the three values into `simulation.input` under the field labels.
3. Call `simulation.compute()`.
4. Read `simulation.output["flood_risk"]` and cast to `float`.
5. Raise `RuntimeError` if missing or outside `[0, 100]` / non-finite.
6. Call `classify_score(score)`.
7. Return `RiskResult(score, tier, TIER_ADVISORIES[tier])`.

### 9.4 `evaluate_many()` flow

- Accepts any iterable of rows; each row must unpack to exactly three values
  in the order rainfall, cumulative, water.
- Strings and bytes are explicitly rejected as rows.
- Runs each row through `evaluate()` in input order, reusing the same
  simulation.
- Returns a list of `RiskResult` objects in the same order.
- Accepts an empty iterable and returns `[]`.
- Row-shape errors raise `ValueError` mentioning the failing index, e.g.
  `rows[1] must be an iterable of exactly three values ...`.
- Field errors are wrapped with the row index, e.g. `rows[2]: water_level ...`.
- It does not return partial results while continuing after an error; an
  exception stops evaluation.

### 9.5 Exported module symbols

The package `src/__init__.py` exports:

- `FloodRiskAdvisor`
- `RiskResult`
- `classify_score`
- `TIER_DEFINITIONS`
- `TIER_CODES`
- `TIER_ADVISORIES`

The implementation module also exposes constants including `INPUT_NAMES`,
`OUTPUT_NAME`, `VARIABLE_RANGES`, `RAINFALL_TERMS`, `CUMULATIVE_TERMS`,
`WATER_LEVEL_TERMS`, `RISK_TERMS`, `MEMBERSHIP_FUNCTIONS`, `RULE_TABLE`, and
`DEFAULT_RESOLUTION`.

### 9.6 Minimal usage example

```python
from src.fuzzy_advisor import FloodRiskAdvisor

advisor = FloodRiskAdvisor()

result = advisor.evaluate(
    rainfall_intensity=20.0,
    cumulative_rain=60.0,
    water_level=95.0,
)

print(result.score)        # 68.119666...
print(result.tier)         # WARNING
print(result.advisory)     # advisory text
print(result.as_dict())    # dictionary representation

batch = advisor.evaluate_many([
    (0.0, 0.0, 10.0),
    (85.0, 60.0, 20.0),
])
```

---

## 10. Internal implementation details

### 10.1 Helper reference

| Helper | Responsibility | Raises |
|---|---|---|
| `_coerce_bounded(value, name, lower, upper)` | Reject booleans/non-real values, convert to float, reject non-finite or out-of-range numbers | `ValueError` |
| `_validate_specification()` | Verify MF term lists, parameter counts/ordering/bounds, exactly 36 rule combinations, valid consequences | `RuntimeError` |
| `_build_universes(resolution)` | Validate resolution and build evenly spaced endpoint-inclusive arrays via `linspace` | `ValueError` |
| `_populate_membership_functions(variable, specs)` | Attach `trimf` / `trapmf` arrays to a fuzzy variable | `RuntimeError` for unknown kind |
| `_build_rules(rain, cum, water, risk)` | Generate deterministic `ctrl.Rule` tuple from `RULE_TABLE` | None expected after validation |
| `classify_score(score)` | Validate score and map it to a tier code using exclusive upper bounds | `ValueError` |

### 10.2 Construction sequence (`FloodRiskAdvisor.__init__`)

1. Validate the hard-coded specification with `_validate_specification()`.
2. Build universes for all four variables from `resolution`.
3. Create three `Antecedent` objects and one `Consequent` object with label
   names matching the input/output contract.
4. Populate each variable's terms with membership arrays.
5. Build the 36 rules from `RULE_TABLE`.
6. Verify rule count equals 36.
7. Verify the output consequent uses `centroid` defuzzification and
   `accumulation_max` aggregation.
8. Create `ControlSystem` from the rules.
9. Create one reusable `ControlSystemSimulation` for this advisor instance.

Static specifications are validated at instance construction rather than at
module import, so importing the module has no side effects beyond definitions.

### 10.3 State, reuse, and thread safety

- A single `ControlSystemSimulation` is reused across calls and batch rows for
  performance.
- `scikit-fuzzy` caches recent calculations and flushes state periodically; the
  test suite verifies repeated and out-of-order calls return stable results.
- One advisor instance is not safe for concurrent threads because they would
  share the simulation and its input/output state.
- Recommendation: create one `FloodRiskAdvisor` per thread or run evaluations
  sequentially.
- Sharing an `advisor` between processes is not designed or tested; construct
  the advisor in the process that uses it.

### 10.4 Dependencies on `scikit-fuzzy` internals

- Rule firing storage, consequence cuts, accumulation, cached simulation state,
  and centroid calculation are owned by `scikit-fuzzy`.
- The core verifies the public settings it relies on (`defuzzify_method`,
  `accumulation_method`, `and_func`, `or_func`) but does not replace the
  library's inference algorithm.
- If dependencies are upgraded, rerun the full test suite—especially the
  scenario-score tests and resolution-stability test.

---

## 11. Verification and test infrastructure

### 11.1 Test command and current result

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Current result: **87 passed**.

Test configuration in `pyproject.toml` adds project root to `python.path`,
sets `testpaths = ["tests"]`, enables a short summary, and filters only the
specific upstream `scikit-fuzzy` NumPy deprecation warning.

### 11.2 Test categories and protected properties

| Area | What is checked |
|---|---|
| Rule table completeness | Exactly 36 combinations, each once, all consequences valid |
| FIS structure | 36 built rules with unique deterministic labels, expected terms, universes and labels |
| Inference settings | Centroid on output; `accumulation_max`; `fmin` AND / `fmax` OR for every rule |
| MF fidelity | Every stored MF array equals `trimf`/`trapmf` applied to its spec; values in `[0,1]`; reaches `1` |
| Input core coverage | At every input grid point, max membership across terms equals `1` |
| Output partition | Membership sum equals `1`; five single-term centroids match expected values |
| Tier boundaries | `0`, `24.999`, `25`, `44.999`, `45`, `64.999`, `65`, `84.999`, `85`, `99.999`, `100` |
| Tier metadata | Ordered five codes, complete non-empty advisory map, final bound 100 |
| Immutability/result shape | `RiskResult` frozen; `as_dict()` matches fields; tier matches `classify_score`; advisory matches map |
| NumPy scalar acceptance | `np.float32`, `np.int64`, `np.float64` accepted and equal to Python-float baseline |
| Invalid inputs | 22 cases across all three fields: out of range, `nan`, `inf`, booleans, strings, `None`, complex |
| Error safety | Invalid call does not corrupt a later valid call's result |
| Calibrated scenarios | Nine scenarios, all five tiers represented, expected tier and score within `0.05` |
| Batch API | Generator input works, results equal individual calls in order, empty batch returns `[]`, bad row index reported |
| State isolation | Repeated calls and out-of-order calls match a fresh advisor |
| Grid coverage/monotonicity | 13 × 10 × 9 = 1,170-point grid; all scores finite in `[0,100]`; tiers non-decreasing; no score drop beyond `-0.2` along any axis |
| Transition points | Four pinned overlap-transition pairs do not materially reverse score or tier |
| Dense slices | 101-point sweeps along each input from representative baselines; same tolerance/tier checks |
| Resolution stability | `0.1` vs `0.05` scenario scores within `0.001`; tiers unchanged |
| Invalid resolution | `0`, negative, bool, string, `None`, `nan`, `inf`, `0.001`, `0.3` rejected |

### 11.3 Why score monotonicity has a tolerance

Strict raw-score monotonicity is not guaranteed by max-min centroid
aggregation at every real-valued point. In overlap transitions, clipped
lower-risk output sets can remain while higher-risk output clips decrease,
causing small centroid dips. After calibration these dips are below `0.15`
points. The system therefore treats **non-decreasing tiers** as the strict
requirement and `0.2` as the allowed numerical tolerance for raw score
direction. This is documented rather than hidden so future changes do not
mistake a regression for harmless noise.

### 11.4 Executable smoke check

```powershell
.\.venv\Scripts\python.exe examples\core_usage.py
```

The script:

1. Instantiates `FloodRiskAdvisor()`.
2. Runs nine named scenarios and compares each tier to a hard-coded expected
   tier.
3. Prints a table of rain, cumulative rain, water, score, tier, evaluation
   time, and `OK`/`UNEXPECTED`.
4. Prints one `as_dict()` example.
5. Builds 1,000 varied valid rows:
   `(i*37 % 101, i*53 % 151, i*29 % 121)`.
6. Evaluates them with `evaluate_many()`, checks count and score bounds, and
   prints total/per-row timing.
7. Exits with code 1 if any scenario tier failed; otherwise exits 0.

### 11.5 Calibrated scenario results

| Scenario | Rain | Cum. | Water | Score | Tier |
|---|---:|---:|---:|---:|---|
| Dry day, normal drains | 0 | 0 | 10 | 10.8333 | SAFE |
| Light rain, normal drains | 5 | 15 | 25 | 23.8782 | SAFE |
| Watch boundary | 10 | 30 | 45 | 40.2564 | WATCH |
| Light rain, high water below danger | 5 | 15 | 90 | 50.0000 | ALERT |
| Light rain, critical drains | 5 | 15 | 100 | 70.0000 | WARNING |
| Moderate rain, critical drains | 20 | 60 | 95 | 68.1197 | WARNING |
| Prolonged moderate, elevated | 25 | 90 | 70 | 76.8483 | WARNING |
| Cloudburst, normal drains | 85 | 60 | 20 | 89.1667 | SEVERE |
| All inputs at maximum | 100 | 150 | 120 | 89.1667 | SEVERE |

### 11.6 Measured performance

| Operation | Observed timing |
|---|---|
| First/single evaluation | roughly 8–10 ms |
| 1,000 varied rows via `evaluate_many()` | 9.24 s (about 9.2 ms per row) |
| `0.05` vs `0.1` resolution scenario comparison | score difference about `0.00005` maximum |

These are measurements on the development Windows machine, not guaranteed
performance bounds for every environment.

---

## 12. Integration points for the rest of the team

### 12.1 Data layer

The data layer should produce rows with exactly:

```text
(rainfall_intensity in mm/h [0,100],
 cumulative_rain in mm [0,150],
 water_level in % [0,120])
```

Responsibilities:

- fetch Open-Meteo rainfall and compute the trailing 3-hour sum;
- fetch/record JPS station thresholds and water levels;
- normalise water level to `%` using normal/danger thresholds;
- clamp normalised water level to `[0,120]` before calling;
- check cumulative rain totals against the `150` maximum and escalate if the
  universe needs revisiting;
- convert failures into user-facing error messages if needed.

### 12.2 Visualisation

Use exposed FIS objects rather than duplicating MFs/rules:

```python
advisor = FloodRiskAdvisor()

for term in advisor.rainfall_intensity.terms:
    y = advisor.rainfall_intensity[term].mf
    x = advisor.rainfall_intensity.universe
    # plot x versus y

for rule in advisor.rules:
    # rule.label and rule.consequent are available for activation displays
```

`advisor.simulation` can be used by the visualisation owner for rule
activation views if needed, but it must be treated as shared state and left
unchanged between standard `evaluate()` calls. The core opens no figure windows
and returns no rendered plots.

### 12.3 Frontend

A future Streamlit/CLI frontend should:

1. collect the three numbers in the correct units and order;
2. call `advisor.evaluate(...)`;
3. display `score`, `tier`, and `advisory`, formatting the score itself;
4. optionally display default values, warnings for invalid inputs, or charts;
5. never copy or reimplement membership functions or rules.

`RiskResult.as_dict()` is suitable for building a row for a pandas DataFrame.

### 12.4 Change control

Before freeze:

- any MF, rule, API, or output-format change must be made in
  `src/fuzzy_advisor.py`;
- rerun `pytest -q` and `examples/core_usage.py`;
- update scenario expectations only with a documented domain or calibration
  reason;
- update `CORE_HANDOFF.md`, `README.md`, and this document if architecture or
  numbers change.

After freeze:

- changes require core-owner review and notification to all consumers;
- validation, plots, and frontend work should pin or record the frozen version.

---

## 13. Known limitations and open assumptions

1. **Not empirically validated on real floods yet.** Tests show consistency
   with the designed rules; they do not prove predictive accuracy. Historical
   data validation and comparison with real flood reports are still required.
2. **Water level is only a normalised proxy.** The core does not model local
   drainage geometry, pump operation, blockages, land use, or soil infiltration
   directly.
3. **Cumulative rain is a rainfall-load proxy, not measured soil moisture.**
   Soil moisture was considered as an alternative Input 2 but not implemented.
4. **Universe upper bounds are fixed.** The core rejects cumulative rain above
   150 mm and water level above 120%. Whether the 150 mm ceiling fits the
   downloaded Malaysian data must be checked by the data owner.
5. **Advisory text is provisional.** Tier wording needs team lead/domain
   review before being treated as an official warning message.
6. **Effective score range is narrower than 0–100.** Scores lie between about
   10.83 and 89.17 because of output shoulder centroids. This is intentional
   but should be explained to report readers and frontend users.
7. **Raw score monotonicity is approximate.** Tiers are non-decreasing in
   tests; raw centroid scores have permitted tiny dips up to `0.2` points.
8. **Not thread-safe per instance.** Reuse one simulation sequentially or use
   separate advisor instances per thread/process.
9. **No persistence or configuration file.** All specification values live in
   Python constants. Changing them requires code edits and test reruns.
10. **Dependency compatibility should be checked in fresh environments.** The
    tested combination is Python 3.13.0 with the versions listed in Section 4.

---

## 14. Glossary

| Term | Plain meaning in this project |
|---|---|
| **FIS** | Fuzzy inference system: the full pipeline that turns numeric inputs into rules and a risk output |
| **Mamdani** | A fuzzy method whose rule conclusions are linguistic categories with output membership sets, rather than formulas |
| **Crisp value** | An ordinary number such as `45.0` mm/h or `68.12` risk |
| **Universe of discourse** | The allowed numeric range for a variable, e.g. `[0, 100]` |
| **Antecedent** | An input variable used in rule "IF" conditions |
| **Consequent** | The output variable assigned in a rule "THEN" conclusion |
| **Linguistic term** | A named fuzzy category such as `Heavy` or `WARNING` |
| **Membership function (MF)** | A curve/shape giving a number between 0 and 1 for how strongly a crisp value belongs to a term |
| **Fuzzification** | Converting crisp inputs into membership degrees |
| **Rule firing strength** | For an AND rule, the minimum membership among its antecedent terms |
| **Implication** | Cutting a rule's output membership set down to its firing strength |
| **Aggregation** | Combining multiple rule output contributions at the same output term/area, here by maximum |
| **Defuzzification** | Converting the combined fuzzy output set into one crisp number |
| **Centroid / centre of area** | The balance point of the combined fuzzy output area; used as the risk score |
| **Prototype/core** | The part of an MF where membership equals 1 |
| **Tier** | One of the final action bands: SAFE, WATCH, ALERT, WARNING, SEVERE |
| **Resolution** | Step size of the discrete universe grid used by `scikit-fuzzy`; default `0.1` |

---

## 15. Related documents

- `README.md` — plain-language project overview and team work remaining.
- `CORE_HANDOFF.md` — how to install, use, verify, and pilot the core.
- `progress.md` — live checklist and current status.
- `src/fuzzy_advisor.py` — authoritative implementation; if this document and
  code ever differ, the code and tests are the source of truth.
