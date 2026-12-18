# WID3007 Core Fuzzy System — Progress Tracker

**Project:** Urban Flash Flood Risk Advisor  
**Core project folder:** `MyFloodGuard/`  
**Owner of this plan:** Fuzzy logic core developer  
**Last updated:** 18 December 2026  
**Overall assignment deadline:** 13 January 2027, 12:00 noon  

---

## 1. Current Status

**Current stage:** Core v1 implemented and self-verified — peer usability pilot pending  
**Next action:** Ask data/visualisation/documentation teammates to complete the peer pilot using `CORE_HANDOFF.md`

| Area | Status |
|---|---|
| Assignment and paper review | Done |
| Scope for core-only role | Agreed |
| Inputs, outputs, ranges, and tiers | Agreed |
| Membership-function design | Implemented after one documented calibration change |
| 36-rule knowledge base | Implemented as approved |
| Inference and defuzzification | Implemented |
| Public core API | Implemented |
| Automated tests | 86 passed |
| Scenario calibration | Done |
| Example usage / self-verification | Done |
| Handoff guide | Drafted; pilot record pending |
| Peer usability pilot | **Pending — next step** |
| Core freeze sign-off | Pending pilot |

### Self-verification snapshot

- `pytest -q`: **86 passed** in about 15 seconds.
- `python examples/core_usage.py`: all **8 scenario tiers OK**, no exceptions.
- 1,000-row batch: about **9.24 s** (roughly 9.2 ms/row) on this machine.
- Effective centroid score range: about **10.83–89.17**; all five tiers reachable.
- Tiers never decreased in tested grids/slices; raw score reversals at overlap
  transitions were below 0.15 points (tests enforce `>= -0.2`).

---

## 2. Implemented Files

- [x] `src/fuzzy_advisor.py` — FIS, membership functions, 36 rules, API, validation, tiering
- [x] `src/__init__.py` — convenience exports
- [x] `tests/test_fuzzy_advisor.py` — 86 automated tests
- [x] `examples/core_usage.py` — scenario and batch smoke check
- [x] `requirements.txt`, `requirements-dev.txt` — dependency definitions
- [x] `pyproject.toml` — pytest configuration
- [x] `.gitignore` — excludes `.venv`, caches, bytecode
- [x] `CORE_HANDOFF.md` — usage contract, frozen spec, self-verification results, pilot checklist
- [x] `progress.md` — this tracker

---

## 3. Confirmed Design Decisions

- **Inputs**
  - `rainfall_intensity`: mm/h, `[0, 100]`
  - `cumulative_rain`: mm, `[0, 150]`, trailing 3 hours including current hour
  - `water_level`: `%` of normal-to-danger range, `[0, 120]`, prepared upstream
- **Output**
  - `flood_risk`: `[0, 100]`
- **Inference**
  - Mamdani inference; AND = minimum, OR = maximum, implication = minimum, aggregation = maximum
  - Centroid defuzzification
  - No OR rules in v1
- **Rule base**
  - Complete `4 × 3 × 3 = 36` rule table, generated from one dictionary
  - Approved rule consequences implemented unchanged
- **Input handling**
  - Reject non-numeric, boolean, non-finite, and out-of-range values with `ValueError`
  - Core does not clip inputs
- **Public API**
  - Immutable `RiskResult(score, tier, advisory)` with `.as_dict()`
  - `FloodRiskAdvisor.evaluate(rainfall_intensity, cumulative_rain, water_level)`
  - `FloodRiskAdvisor.evaluate_many(rows)` accepting iterables of triples
  - `classify_score(score)`
- **Crisp risk tiers**
  - `0 ≤ score < 25`: `SAFE`
  - `25 ≤ score < 45`: `WATCH`
  - `45 ≤ score < 65`: `ALERT`
  - `65 ≤ score < 85`: `WARNING`
  - `85 ≤ score ≤ 100`: `SEVERE`

### Final v1 Membership Functions

Calibration changed input terms from mixed triangles/trapezoids to overlapping-core trapezoids. Output terms remain as originally proposed. Full rationale is in `CORE_HANDOFF.md`, Section 6.

| Variable | Term | Function and breakpoints |
|---|---|---|
| Rainfall `[0,100]` | Light | `trapmf [0, 0, 10, 22]` |
|  | Moderate | `trapmf [2, 10, 30, 42]` |
|  | Heavy | `trapmf [18, 30, 60, 72]` |
|  | Very_Heavy | `trapmf [50, 60, 100, 100]` |
| Cumulative rain `[0,150]` | Low | `trapmf [0, 0, 30, 50]` |
|  | Medium | `trapmf [10, 30, 80, 100]` |
|  | High | `trapmf [60, 80, 150, 150]` |
| Water level `[0,120]` | Normal | `trapmf [0, 0, 45, 65]` |
|  | Elevated | `trapmf [25, 45, 90, 105]` |
|  | Critical | `trapmf [75, 90, 120, 120]` |
| Risk `[0,100]` | Very_Low | `trapmf [0, 0, 10, 30]` |
|  | Low | `trimf [10, 30, 50]` |
|  | Moderate | `trimf [30, 50, 70]` |
|  | High | `trimf [50, 70, 90]` |
|  | Severe | `trapmf [70, 90, 100, 100]` |

---

## 4. Scope Guardrails

**In scope**
- Mamdani FIS construction with `scikit-fuzzy`
- Membership-function definitions and calibration
- 36-rule knowledge base
- Input validation
- Inference and centroid defuzzification
- Risk-tier classification and advisory lookup
- Public API and exposed FIS handles for teammates
- Core tests, scenario calibration, usability pilot, and handoff notes

**Out of scope**
- Open-Meteo/JPS fetching and cleaning
- River-level normalisation
- Historical backtesting scripts
- Matplotlib figures and 3D surfaces
- Streamlit/CLI frontend
- Report formatting and video editing

---

## 5. Core Development To-Do List

### Phase 0 — Planning and specification
- [x] Read assignment brief and development plan
- [x] Review all four supplied articles
- [x] Define core-only scope and boundaries
- [x] Confirm inputs, output, ranges, and units
- [x] Confirm membership-function starting breakpoints
- [x] Confirm the 36-rule rule base as starting design
- [x] Confirm Mamdani inference and centroid defuzzification
- [x] Confirm public result format and batch API
- [x] Confirm out-of-range input behaviour
- [x] Define core-only development plan and usability gate

### Phase 1 — Environment and skeleton
- [x] Create local project folder `MyFloodGuard/`
- [x] Create Python virtual environment (`.venv`)
- [x] Install and verify `numpy`, `scikit-fuzzy`, `scipy`, `networkx`, `pytest`
- [x] Record tested versions (`Python 3.13.0`, `numpy 2.5.5`, `scikit-fuzzy 0.5.0`, `scipy 1.18.1`, `networkx 3.7`, `pytest 9.2.0`)
- [x] Create `src/fuzzy_advisor.py` skeleton and `src/__init__.py`
- [ ] Confirm shared team repository/GitHub and final integration path

### Phase 2 — FIS construction
- [x] Implement universe helper with guaranteed endpoint inclusion
- [x] Define antecedent variables and membership functions
- [x] Define output variable and membership functions
- [x] Add tier thresholds and advisory messages
- [x] Encode complete 36-entry `RULE_TABLE`
- [x] Generate 36 rules programmatically with deterministic labels
- [x] Explicitly configure/verify min-max inference and centroid defuzzification
- [x] Add construction-time integrity checks
- [x] Add structural tests for rule count and term names

### Phase 3 — Inference API
- [x] Implement immutable `RiskResult` with `as_dict()`
- [x] Implement input conversion and strict validation
- [x] Implement `classify_score(score)` with gap-free boundaries
- [x] Implement `evaluate(...)`
- [x] Implement `evaluate_many(...)`
- [x] Expose FIS handles for plotting
- [x] Implement tier/advisory configuration
- [x] Add validation, classification, batch, and state-isolation tests
- [x] Add `examples/core_usage.py`

### Phase 4 — Calibration and automated verification
- [x] Run the eight representative scenarios
- [x] Review scores and tiers for domain plausibility
- [x] Calibrate MFs with documented justification (overlapping-core trapezoids)
- [x] Check monotonic tiers and score reversals on a coarse grid and dense slices
- [x] Check a 1,170-point 3D grid for dead zones
- [x] Check repeated-call and batch state isolation
- [x] Check output resolution stability (`0.1` vs `0.05`; difference below `0.001`)
- [x] Freeze scenario expectations and tolerances in tests
- [x] Record final scenario results and timing

### Phase 5 — Core usability pilot — **CURRENT NEXT STEP**
- [x] Draft handoff flow and usage instructions (`CORE_HANDOFF.md`)
- [ ] Ask data teammate to create a fresh environment and run fixture rows through public API only
- [ ] Ask visualisation/demo owner to test exposed FIS handles with one basic plot or surface
- [ ] Ask documentation teammate to perform a fresh-eyes run of the usage example
- [ ] Record pilot setup issues, scenario results, tester names, and batch timing
- [ ] Fix pilot issues and rerun tests

**Gate 5:** A teammate can use the core from the handoff notes alone; visualisation handles are sufficient. **Not yet passed.**

### Phase 6 — Freeze and handoff
- [ ] Rerun full test suite after pilot fixes
- [ ] Record pilot sign-off in `CORE_HANDOFF.md`
- [ ] Notify teammates that core v1 is frozen
- [ ] Hand off for backtesting, plotting, and demo work

**Gate 6:** Core frozen and downstream full development can begin. **Pending pilot.**

---

## 6. End-of-Part Usability Gate

- [x] `pytest` passes from this environment (86 tests)
- [x] `python examples/core_usage.py` produces scenario scores, tiers, advisories, and timing
- [x] Eight scenarios cover all five tiers and return calibrated results
- [x] Risk tiers do not decrease with any input; raw score reversals stay within 0.2 tolerance
- [x] No valid input in tested grids causes an unfired-system error
- [x] Invalid input errors are clear and identify the offending field
- [x] Batch results match individual calls
- [ ] Teammate can call the core in a fresh environment without reading private internals
- [ ] Visualisation owner can use exposed FIS objects without editing the core

The unchecked items are the remaining peer-pilot steps.

---

## 7. Teammate Inputs Needed for the Pilot

- [ ] **Lead / knowledge owner**
  - [ ] Approve advisory wording
  - [ ] Review calibrated scenario scores/tiers for domain plausibility
  - [ ] Confirm rule table and final MF calibration for the report
- [ ] **Data / validation owner**
  - [ ] Confirm water-level normalisation/clipping contract and 3-hour cumulative window
  - [ ] Create fresh environment from `requirements-dev.txt`
  - [ ] Supply and run 8–12 scenario input rows/fixtures
  - [ ] Check whether realistic 3-hour rainfall totals exceed 150 mm
- [ ] **Visualisation/demo owner**
  - [ ] Confirm which FIS handles are needed
  - [ ] Test one MF plot and one basic surface/activation check from exposed handles
- [ ] **Documentation / video owner**
  - [ ] Perform fresh-eyes test of `CORE_HANDOFF.md` quick start
  - [ ] Flag confusing terminology or outputs

---

## 8. Suggested Timeline

| Dates (2026) | Milestone | Status |
|---|---|---|
| 18 Dec | Environment, FIS, API, tests, calibration, self-verification | **Done early** |
| 19–22 Dec | Teammate peer usability pilot | **Next** |
| On pilot pass | Record sign-off, final freeze, notify team | Pending |
| By 31 Dec | Absolute latest frozen-core handoff | Buffer |

Downstream validation, plots, demo, report, and video work begin after the peer pilot passes.

---

## 9. Open Items / Decisions Log

### Resolved
- Input 2 is 3-hour cumulative rainfall, not soil moisture.
- 36 rules required for complete 4 × 3 × 3 rule base.
- Centroid defuzzification selected.
- Core returns `RiskResult` and batch results; out-of-range inputs raise `ValueError`.
- Interior-triangle input MFs were replaced with overlapping-core trapezoids after
  calibration found score reversals up to about 2.4 points; calibrated reversals
  are below 0.15 points and tiers remain non-decreasing.
- Output MFs and rule consequences remain as approved.

### Pending coordination
- [ ] Shared team repository/GitHub
- [ ] Final advisory text approved by team
- [ ] Identity of post-handoff plotting/demo owner
- [ ] Pilot fixtures and tester sign-off
- [ ] Team confirmation of calibrated MFs/rules for report

---

## 10. Progress Log

| Date | Update |
|---|---|
| 18 Dec 2026 | Planning complete. Scope, MFs, 36-rule KB, inference, API, and usability gate agreed. |
| 18 Dec 2026 | Moved tracker into `MyFloodGuard/`. Created venv; installed numpy 2.5.5, scikit-fuzzy 0.5.0, scipy 1.18.1, networkx 3.7, pytest 9.2.0. Implemented core module, tests, usage example, and handoff guide. |
| 18 Dec 2026 | Calibration: input interior triangles replaced with overlapping-core trapezoids to address score reversals; output and rules unchanged. Self-verification: 86 tests passed; 8/8 scenario tiers OK; 1,000-row batch 9.24 s. Peer usability pilot is the next action. |
