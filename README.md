# Urban Flash Flood Risk Advisor

**Course:** WID3007 Fuzzy Logic — Group Assignment  
**Submission deadline:** 13 January 2027, 12:00 noon  

This project is a fuzzy-logic advisory tool for urban flash-flood risk in
Malaysia. It takes three rainfall and water-level readings and returns a risk
score from 0 to 100, a risk level, and a short recommended action.

**Current status:** The fuzzy-logic core is built and self-verified. A web
demonstration interface (Nuxt 4 frontend + FastAPI backend — see `WEB_APP.md`)
is now in place. The team still needs to collect the real data, run historical
checks, create report plots, and finish the report and video.

---

## 1. What the final application will do

The finished application will:

1. Collect rainfall data from **Open-Meteo** and river/drain station data from
   **JPS (Public InfoBanjir)**.
2. Convert those readings into the three inputs required by the core.
3. Run the fuzzy rules to calculate a flood-risk score.
4. Show the score, risk level, and advice to a non-specialist user.
5. Include charts and test results showing how the system behaves.

The core has already been built. Everything else listed above is still team
work for the next stage.

---

## 2. What has been completed

The following parts are implemented in `MyFloodGuard/`:

- **Fuzzy core:** a complete Mamdani fuzzy inference system built with
  `scikit-fuzzy`.
- **Three inputs and one output:** all ranges, labels, and membership functions
  are defined.
- **Knowledge base:** all **36 rules** are generated from one rule table.
- **Risk scoring:** the fuzzy result is converted into a 0–100 score using
  centroid defuzzification.
- **Advice layer:** the score is mapped to `SAFE`, `WATCH`, `ALERT`, `WARNING`,
  or `SEVERE`, with an advisory message.
- **Input checking:** invalid or out-of-range readings are rejected with clear
  error messages.
- **Reusable interface:** single evaluations and batch evaluations are
  available.
- **Tests:** 86 automated checks pass.
- **Example script:** eight test scenarios run successfully and cover all five
  risk levels.
- **Documentation:** `CORE_HANDOFF.md` explains how the core works and how to
  use it; `progress.md` tracks remaining tasks.

### 2.1 Inputs accepted by the core

| Input | Meaning | Unit and accepted range |
|---|---|---|
| `rainfall_intensity` | Rain falling in the current hour | mm/h, from 0 to 100 |
| `cumulative_rain` | Total rain over the past 3 hours, including the current hour | mm, from 0 to 150 |
| `water_level` | River or drain level as a percentage of the normal-to-danger range | %, from 0 to 120 |

Important: the core **does not prepare these values itself**. The data layer
must calculate the 3-hour rainfall total and normalise the water level before
calling the core. The core rejects values outside the ranges above.

### 2.2 Risk levels and advice

| Score range | Risk level | Advice |
|---|---|---|
| 0 to below 25 | `SAFE` | Normal drainage conditions. Routine monitoring. |
| 25 to below 45 | `WATCH` | Localized ponding is possible in poor-drainage zones. Stay updated. |
| 45 to below 65 | `ALERT` | High runoff accumulation. Avoid low-lying roads and underpasses. |
| 65 to below 85 | `WARNING` | Flash flooding is likely. Move vehicles to higher ground and prepare drainage or barrier response. |
| 85 to 100 | `SEVERE` | Imminent or active flash flooding. Issue emergency alerts, evacuate if instructed, and restrict access. |

The advisory wording is a draft and should be approved by the team before the
report is finalised.

### 2.3 How the fuzzy core works (in plain terms)

- Each input is described using overlapping categories rather than one hard
  cut-off. For example, rainfall around 10–30 mm/h can partly count as both
  `Light` and `Moderate`.
- The 36 “IF … THEN …” rules combine the three input categories and assign a
  fuzzy risk category.
- The rule results are combined using minimum/maximum operations.
- Centroid defuzzification finds the balance point of the combined risk area.
  That balance point is the final score from 0 to 100.
- The score is then placed into one of the five risk levels above.

Exact membership-function numbers are listed in `CORE_HANDOFF.md`, Section 4.
They are also stored in one place in `src/fuzzy_advisor.py`.

### 2.4 Verification completed so far

| Check | Result |
|---|---|
| Automated test suite | **86 passed** in about 15 seconds |
| Eight representative scenarios | **8 of 8** produced the expected risk level |
| Coarse 3D grid check | 1,170 valid input combinations; no failed evaluations |
| Resolution stability check | Changing the calculation step from `0.1` to `0.05` changed scenario scores by less than `0.001` |
| 1,000-row batch | Complete in about **9.24 seconds** (roughly 9.2 ms per row) |
| Single evaluation | About 8–10 ms on this machine |

Calibrated scenario results:

| Scenario | Rain | 3-h rain | Water | Score | Level |
|---|---:|---:|---:|---:|---|
| Dry day, normal drains | 0 | 0 | 10 | 10.83 | SAFE |
| Light rain, normal drains | 5 | 15 | 25 | 23.88 | SAFE |
| Watch boundary | 10 | 30 | 45 | 40.26 | WATCH |
| Light rain, critical drains | 5 | 15 | 100 | 50.56 | ALERT |
| Moderate rain, critical drains | 20 | 60 | 95 | 68.12 | WARNING |
| Prolonged moderate rain, elevated | 25 | 90 | 70 | 76.85 | WARNING |
| Cloudburst, normal drains | 85 | 60 | 20 | 89.17 | SEVERE |
| All inputs at maximum | 100 | 150 | 120 | 89.17 | SEVERE |

### 2.5 Files in this folder

| File | What it is |
|---|---|
| `src/fuzzy_advisor.py` | The complete fuzzy core: rules, membership functions, inference, validation, and risk levels |
| `src/__init__.py` | Makes the main core classes easy to import |
| `tests/test_fuzzy_advisor.py` | Automated tests for the core |
| `examples/core_usage.py` | Small runnable example that checks the eight scenarios and a batch of 1,000 rows |
| `CORE_HANDOFF.md` | Detailed technical handoff guide and usability-pilot checklist |
| `progress.md` | Checklist showing what is done and what remains |
| `requirements.txt` | Packages needed to run the core |
| `requirements-dev.txt` | Runtime packages plus `pytest` for running tests |
| `backend/` | FastAPI service wrapping the core (evaluation, FIS data, backtest endpoints) and its own tests; see `backend/README.md` |
| `frontend/` | Nuxt 4 web interface (Advisor, FIS explorer, historical check); see `frontend/README.md` |
| `WEB_APP.md` | How to run, test and extend the web application; API list and historical data contract |
| `pyproject.toml` | Test configuration |
| `.gitignore` | Keeps the virtual environment and temporary Python files out of version control |

---

## 3. How to set up and verify the core

The setup below was tested on Windows with Python 3.13. Other recent Python 3
versions should also work, but use a virtual environment.

From the `MyFloodGuard/` folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe examples\core_usage.py
```

Expected result:

- `pytest` reports **86 passed**.
- `examples/core_usage.py` shows **8 scenarios**, all `OK`, and
  `Scenario tier failures: 0`.
- The 1,000-row batch completes without errors.

If PowerShell blocks script execution, run the commands from a normal terminal
after activating the environment, or ask another teammate who has already run
the commands. On macOS/Linux, use `.venv/bin/python` instead of
`.venv\Scripts\python.exe`.

### 3.1 A small usage example

```python
from src.fuzzy_advisor import FloodRiskAdvisor

advisor = FloodRiskAdvisor()

result = advisor.evaluate(
    rainfall_intensity=20.0,  # mm/h, 0 to 100
    cumulative_rain=60.0,     # mm, 0 to 150
    water_level=95.0,         # %, 0 to 120, already normalised
)

print(result.score)       # about 68.12
print(result.tier)        # WARNING
print(result.advisory)    # advice text
print(result.as_dict())   # dictionary for tables or a frontend
```

Batch example:

```python
rows = [
    (0.0, 0.0, 10.0),
    (85.0, 60.0, 20.0),
]
results = advisor.evaluate_many(rows)
```

More API details and the plotting variables available to teammates are in
`CORE_HANDOFF.md`.

---

## 4. Important things the team should know

1. **The core is only the fuzzy engine.** It does not download data, clean CSV
   files, calculate the water-level percentage, or draw graphs.
2. **The 3-hour rainfall value includes the current hour.** It is the sum of
   the current hourly rainfall and the two previous hourly totals.
3. **Water level must be normalised before calling the core.** Raw station
   readings in metres are not accepted.
4. **The core rejects out-of-range values.** It does not silently clip them;
   the data layer must decide and document how values outside the ranges are
   handled.
5. **The membership functions were adjusted once during calibration.**
   Triangular input sets caused local score drops of up to about 2.4 points as
   rainfall increased under wet conditions. Input terms were changed to
   trapezoids with overlapping fully-true regions. The 36 rule conclusions and
   the five output membership functions were not changed. After calibration,
   risk levels never decreased in tests; tiny raw-score reversals were below
   0.15 points. The full explanation is in `CORE_HANDOFF.md`, Section 6.
6. **Scores normally fall between about 10.83 and 89.17**, not 0 and 100.
   This is because the lowest and highest risk labels use flat-topped
   membership shapes. All five risk levels are still reachable.
7. **One advisor instance is not thread-safe.** Use one instance per thread or
   evaluate calls one after another.
8. **The team still needs to approve the final wording and design.** The
   calibrated membership functions, rule table, and advisory messages should
   be reviewed by the lead before they are treated as final for the report.

---

## 5. What the team still needs to complete the application

The core is ready to use, but the application is not finished. The important
remaining work is below.

### 5.1 Fetch real data from JPS and Open-Meteo

This is the **next major data task**. Two sources are required.

#### A. JPS / Public InfoBanjir data

Use JPS (Jabatan Pengairan dan Saliran) river and station information for
Klang Valley stations.

- Source: JPS Public InfoBanjir  
  `https://publicinfobanjir.water.gov.my/` and/or the Selangor JPS portal
  `https://infobanjirjps.selangor.gov.my/`
- Collect station details for **3–5 urban Klang Valley stations**, including:
  - station name and river;
  - **Normal**, **Alert**, **Warning**, and **Danger** levels in metres.
- Record real station readings or snapshots on both dry days and rainy days.
- Save the data under `data/` (for example,
  `data/jps_stations_klang_valley.csv` and `data/jps_snapshots.csv`).
- Convert each reading into the core input using the station thresholds:

  ```text
  water_level (%) =
      ((current level - normal level)
       / (danger level - normal level)) × 100
  ```

  Then cap the result to the range **0 to 120**.
- Do **not** pass metres directly into the core.
- Prefer current readings from the JPS portal. A previously noted government
  flood-warning feed had stopped updating in 2024, so check that any automated
  source is still current before relying on it.
- If continuous historical JPS readings are unavailable, record exactly what
  readings or assumptions were used. Do not present estimated water levels as
  measured data.

#### B. Open-Meteo weather data

Use the free Open-Meteo Historical Weather API (no API key required).

- Endpoint: `https://archive-api.open-meteo.com/v1/archive`
- Locations to start with:
  - Kuala Lumpur: latitude `3.1412`, longitude `101.6865`
  - Shah Alam: latitude `3.0738`, longitude `101.5183`
- Request **hourly rainfall** data (for example, the hourly `rain` or
  precipitation variable), using timezone `Asia/Kuala_Lumpur`.
- Recommended periods:
  - a known major storm period (for example, the December 2021 Klang Valley
    floods);
  - a normal or dry week for comparison.
- For every hour, calculate:

  ```text
  cumulative_rain = rain(t) + rain(t-1) + rain(t-2)
  ```

  This is the trailing 3-hour rainfall total in millimetres, including the
  current hour.
- Save the cleaned hourly data under `data/` (for example,
  `data/openmeteo_hourly.csv`).
- Check the largest 3-hour totals in the downloaded data. The core accepts up
  to **150 mm**. If real totals regularly exceed 150 mm, discuss with the core
  owner before extending the range or clipping values; do not hide the issue.
- Optional: soil moisture may be collected for discussion or future work, but
  it is **not** the current Input 2 and should not be passed to the core in
  place of `cumulative_rain` unless the design is changed and reapproved.

#### C. Combine the datasets for testing

- Match weather and water-level data by location and time.
- Produce input rows in the exact order
  `(rainfall_intensity, cumulative_rain, water_level)`.
- Document missing values, time gaps, station assumptions, and any estimated
  readings.
- Keep raw downloaded files separate from cleaned files so the cleaning steps
  can be checked.

### 5.2 Run historical validation and backtesting

The data/validation owner should:

- Run a dry or normal period through the core and check that most scores stay
  in `SAFE` or `WATCH`.
- Run a major storm period through the core and inspect when the score rises
  to `ALERT`, `WARNING`, or `SEVERE`.
- Plot rainfall and risk score over time.
- Compare the results with known flood reports or news where available.
- Clearly state limitations: the core is an advisory model, not a proven
  flood-forecasting system, and a high score does not guarantee a flood will
  occur.

### 5.3 Create graphs and control-surface plots

The visualisation owner should use the exposed core variables to produce:

- input and output membership-function graphs;
- an example showing which rules fire for a sample input;
- 3D control-surface plots, such as rainfall intensity versus water level
  producing flood risk;
- a time-series plot comparing rainfall and risk during a historical event.

These should import the core rather than re-implementing the fuzzy
calculations separately.

### 5.4 Build a simple demonstration interface

Build a small Streamlit app or interactive script where a user can:

- enter or select the three readings;
- click a button to calculate;
- see the score, risk level, and advice;
- see a simple chart or rule explanation if time allows.

The interface must call `FloodRiskAdvisor` and must not copy the fuzzy rules
into the interface code.

**Status:** implemented as a Nuxt 4 frontend + FastAPI backend (`frontend/` +
`backend/`) instead of Streamlit. Run the two servers separately: FastAPI on
`http://localhost:8020` and the Nuxt UI on `http://localhost:3000` (exact
commands are in `backend/README.md` and `frontend/README.md`). The API
reference and historical data contract are in `WEB_APP.md`. The interface
calls `FloodRiskAdvisor` only through the API and copies no fuzzy rules.

### 5.5 Complete the team pilot and sign-off

Before treating the core as final, teammates should:

- set up the core in a fresh environment using `requirements-dev.txt`;
- run `pytest` and `examples/core_usage.py`;
- evaluate their own 8–12 test rows through the public API;
- have the visualisation owner confirm that the exposed variables are enough
  for plotting;
- have one person follow `CORE_HANDOFF.md` with fresh eyes and report anything
  confusing;
- record tester names, issues, and pass/fail results in `CORE_HANDOFF.md` and
  tick the remaining pilot boxes in `progress.md`.

If an issue is found, the core owner fixes it and reruns the tests before the
core is frozen.

### 5.6 Finish the report, presentation, and submission

- Write the problem description, objectives, literature review, fuzzy design,
  test results, conclusion, and references.
- Keep the report body to **12 pt font** and **no more than 7 pages**, not
  counting the title page and reference list.
- Record and share the **15-minute group presentation**, including a working
  demonstration.
- Zip the report PDF and all program files into **one submission file** and
  upload the zip to Spectrum. Do not submit only a cloud link.

---

## 6. Quick team checklist

- [ ] Fetch and save JPS station thresholds and water-level readings.
- [ ] Fetch and save Open-Meteo hourly rainfall for the chosen locations and periods.
- [ ] Calculate 3-hour cumulative rainfall and normalised water levels.
- [ ] Run dry-period and storm-period checks with the core.
- [ ] Create membership, rule, surface, and time-series plots.
- [ ] Build the demo interface.
- [ ] Complete the peer pilot and record sign-off.
- [ ] Approve final advisory wording and calibrated design for the report.
- [ ] Finish the report within the page limit.
- [ ] Record the 15-minute presentation with demonstration.
- [ ] Submit the single zip file before 13 January 2027, 12:00 noon.

For the detailed core rules, exact membership-function numbers, and test
evidence, see `CORE_HANDOFF.md`. For the item-by-item progress tracker, see
`progress.md`.
