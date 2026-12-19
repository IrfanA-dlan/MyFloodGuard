# MyFloodGuard Web Application — FastAPI + Nuxt 4

The fuzzy core (`src/fuzzy_advisor.py`) is unchanged. A FastAPI service wraps
it over HTTP, and a Nuxt 4 single-page app provides the demonstration
interface requested in `README.md` §5.4 (instead of Streamlit).

```text
Nuxt 4 SPA (frontend/)  ──HTTP/JSON──▶  FastAPI (backend/)  ──▶  src/fuzzy_advisor.py
  rendering only                         validation, lock,          (frozen core)
                                         FIS data, cache
```

The frontend never computes fuzzy values. Ranges, tiers, membership curves,
rules, activation and scores all come from the API, which calls the core.

---

## 1. Quick start (two servers)

From the project root in PowerShell:

```powershell
# One-time: Python dependencies for the core + API
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt

# Terminal 1 — API on http://localhost:8020
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8020

# Terminal 2 — UI (http://localhost:3000, or the next free port if 3000 is busy)
cd frontend
bun install
bun run dev
```

Open the URL Nuxt prints. Interactive API docs: <http://localhost:8020/docs>.

- **Backend URL in the frontend:** `runtimeConfig.public.apiBase`, default
  `http://localhost:8020`. Override with `NUXT_PUBLIC_API_BASE` (see
  `frontend/.env.example`).
- **CORS:** by default the API accepts any `localhost` / `127.0.0.1` origin on
  any port. To restrict it, set `FLOODGUARD_CORS_ORIGINS` to a comma-separated
  list (for example `http://localhost:3000`).
- **Data folder:** `data/` at the project root; override with
  `FLOODGUARD_DATA_DIR`.
- **Node version:** Nuxt is pinned to `~4.4.8` because the machine runs
  Node 22.18; Nuxt 4.5+ requires Node ≥ 22.19. Bun is used for the frontend
  tooling.

### Pages

| Route | Purpose |
|---|---|
| `/` | **Advisor.** Three readings (sliders + numeric input), 8 calibrated scenario presets, risk score with a tier-band scale, tier badge, advisory, membership degrees and fired rules ("Why this score?"). |
| `/fis` | **How it works.** Membership-function charts with breakpoint tables, the 36-rule matrix, live rule-activation explorer (memberships, fired rules, aggregated output curve), and the control surface as a 2D heatmap or rotatable 3D surface. |
| `/backtest` | **Historical check.** Event selector, summary strip, rainfall / 3-hour rain / water-level chart, risk-score chart over tier bands, CSV download. Shows an informative empty state until the data teammate delivers `data/events.json` + CSVs. |

### Regenerating the control-surface cache

`GET /api/fis/surface` serves `backend/app/data/surfaces.json` (three 21×21
slices, 1,323 core evaluations, ~20 s). Regenerate after any core change:

```powershell
.\.venv\Scripts\python.exe backend\scripts\precompute_surface.py
```

---

## 2. API reference

Base path `/api`. Invalid input returns **422** with
`{"detail": [{"field": "...", "message": "..."}]}`; the messages mirror the
core's own validation wording. Other errors return `{"detail": "..."}`.

| Method & path | Description |
|---|---|
| `GET /api/health` | `{status, rules: 36, resolution: 0.1}` |
| `GET /api/meta` | Input metadata/units/ranges, tier bounds + advisories, effective score span (10.83–89.17), 8 scenario presets, disclaimer. The frontend hardcodes no thresholds. |
| `POST /api/evaluate` | `{rainfall_intensity, cumulative_rain, water_level}` → `{score, tier, advisory}` (full-precision score). |
| `POST /api/evaluate/batch` | `{rows: [[r, c, w], ...]}` → `{results: [...]}`; at most 100 rows. |
| `GET /api/fis/memberships?points=201` | Downsampled membership curves for all four variables, read from the advisor's exposed handles. |
| `GET /api/fis/rules` | 36 structured rules (`R01`–`R36`) from `RULE_TABLE`. |
| `POST /api/fis/activation` | Same body as `/evaluate`; returns per-term membership degrees, firing strength per rule (min-AND), clipped/aggregated output curves and the core result. |
| `GET /api/fis/surface` | Cached control-surface slices (503 if the cache has not been generated). |
| `GET /api/backtest/events` | Event metadata list from `data/events.json` (`{"events": []}` when absent). |
| `GET /api/backtest/events/{id}` | Scored series `{event, points, summary}`; each point has timestamp, inputs, score and tier. |

### Thread safety

The core documents one `FloodRiskAdvisor` per thread. `backend/app/core.py`
creates a single advisor at startup and serialises every evaluation (and
activation computation) behind a `threading.Lock`; FastAPI runs the sync
endpoints in its worker threadpool. Core construction validates the frozen
specification once at startup.

---

## 3. Historical data contract (for the data/validation teammate)

```text
data/
├─ raw/                         # untouched downloads (Open-Meteo, JPS snapshots)
├─ events.json                  # JSON list of event metadata
└─ events/
   └─ <event-id>.csv            # cleaned hourly inputs for one event
```

`data/events.json` — required fields per entry: `id` (letters, digits, `_`,
`-`; max 64 chars) and `title`. Optional fields displayed by the UI:
`location`, `kind` (`storm` / `dry`), `period_start`, `period_end`, `source`,
`notes`.

```json
[
  {
    "id": "dec-2021-klang",
    "title": "December 2021 Klang Valley floods",
    "location": "Kuala Lumpur",
    "kind": "storm",
    "period_start": "2021-12-17T00:00:00+08:00",
    "period_end": "2021-12-20T23:00:00+08:00",
    "source": "Open-Meteo archive + JPS snapshot",
    "notes": "Water level estimated from station thresholds"
  }
]
```

`data/events/<event-id>.csv` — header row required, values already prepared
per the core contract (trailing 3-hour rainfall including the current hour;
water level normalised to % of normal-to-danger range and clipped to 0–120):

```csv
timestamp,rainfall_intensity,cumulative_rain,water_level
2021-12-17T00:00:00+08:00,0,0,35
```

The backend validates each row against the core's ranges and scores it with
the same `FloodRiskAdvisor`, so backtest results cannot drift from the model.
Results are cached per file (invalidated when the file changes), and errors in
a CSV are reported on the page without crashing the rest of the app.

---

## 4. Tests and build

```powershell
# Core (unchanged): 86 passed
.\.venv\Scripts\python.exe -m pytest -q

# API: 35 passed
.\.venv\Scripts\python.exe -m pytest backend\tests -q

# Frontend
cd frontend
bun run typecheck
bun run build        # production bundle in frontend/.output
```

The API tests cover the 8 calibrated scenarios, core-parity checks, field-level
validation/error shape, batch limits, CORS, FIS endpoints, control-surface
cache parity with live evaluations, the backtest contract (empty state,
scoring, malformed CSV) and concurrent thread-safety.

---

## 5. File map

```text
backend/
├─ README.md                  # how to run both servers, API endpoints, tests
├─ requirements.txt / requirements-dev.txt
├─ app/
│  ├─ main.py                 # app factory, CORS, lifespan, error handlers
│  ├─ core.py                 # AdvisorEngine: one advisor + lock
│  ├─ dependencies.py         # FastAPI dependency returning the engine
│  ├─ schemas.py              # Pydantic models bounded by core constants
│  ├─ errors.py               # ApiFieldError -> 422 {detail: [{field,message}]}
│  ├─ scenarios.py            # 8 calibrated presets (mirrors examples/)
│  ├─ routers/
│  │  ├─ meta.py              # /health, /meta
│  │  ├─ evaluate.py          # /evaluate, /evaluate/batch
│  │  ├─ fis.py               # /fis/memberships, /rules, /activation, /surface
│  │  └─ backtest.py          # /backtest/events[/id]
│  ├─ services/
│  │  ├─ variables.py         # labels/units/descriptions for display
│  │  ├─ fis_data.py          # membership curves, rules, activation views
│  │  ├─ surfaces.py          # control-surface specs + cached file loader
│  │  └─ backtest.py          # events manifest + CSV scoring with caching
│  └─ data/surfaces.json      # precomputed control-surface cache
├─ scripts/precompute_surface.py
└─ tests/                     # test_api.py + conftest.py

frontend/
├─ README.md                  # how to run both servers, pages, scripts
├─ nuxt.config.ts             # ssr: false, runtimeConfig, optimizeDeps
├─ package.json               # bun scripts; Nuxt 4.4.x, ECharts 6 + echarts-gl
├─ public/
│  ├─ favicon.svg
│  └─ fonts/                  # self-hosted IBM Plex Sans/Mono (SIL OFL)
└─ app/
   ├─ app.vue, layouts/default.vue
   ├─ assets/css/main.css     # design tokens and shared base styles
   ├─ pages/{index,fis,backtest}.vue
   ├─ components/             # PageHeader, StatePanel, UnderlineTabs, BaseChart,
   │                          # ResultSummary, TierScale, TierBadge, TierLegend,
   │                          # NumberSliderInput, DegreeBars, MembershipChart,
   │                          # RuleMatrix, FiringRulesTable,
   │                          # ActivationOutputChart, SurfaceView
   ├─ composables/useApi.ts, useFisMeta.ts
   ├─ utils/risk.ts           # tier palette, term colours, formatting helpers
   ├─ utils/chart.ts          # shared ECharts theme and tooltip helpers
   └─ types/api.ts
```

The core (`src/`, `tests/`, `examples/`) was not modified.

---

## 6. Live data later (seam)

The app intentionally uses manual inputs, presets and pre-recorded history
now. Data access is grouped in `backend/app/services/` so a live provider can
be added without touching the fuzzy logic or chart components:

1. Add a service (for example `services/live_conditions.py`) that fetches from
   Open-Meteo / JPS, caches results and returns readings already converted to
   the core's inputs.
2. Expose it through a new router endpoint such as
   `GET /api/conditions/current`.
3. Add a "Use live readings" button on the Advisor page that fills the three
   inputs from that endpoint; everything else stays unchanged.

Historical data already works through the same boundary (swap `data/` files,
or replace `services/backtest.py` with a live-backed source).

---

## 7. Still owned by the rest of the team

- Deliver `data/events.json` + `data/events/<id>.csv` (the `/backtest` page
  populates automatically).
- Approve final advisory wording (currently the core's draft wording from
  `/api/meta`); the UI reads it live.
- Complete the peer-pilot sign-off in `CORE_HANDOFF.md` / `progress.md`; using
  the FIS endpoints and charts covers the visualisation/demo owner checks
  (exposed handles are used without editing the core).
- Update `README.md` / `progress.md` statuses, capture screenshots for the
  report, and record the two-server demo flow for the presentation.
