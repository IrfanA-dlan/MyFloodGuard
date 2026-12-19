# MyFloodGuard Backend — FastAPI

## How to run both (backend + frontend)

Run from the project root in **two PowerShell terminals**.

**Terminal 1 — this backend (API on http://localhost:8020):**

```powershell
# One-time: install Python dependencies (core + FastAPI + uvicorn + test tools)
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt

# Start the API (auto-reloads on code changes)
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8020
```

**Terminal 2 — the frontend (UI on http://localhost:3000, or the next free port):**

```powershell
cd frontend
bun install      # one-time
bun run dev
```

Open the URL Nuxt prints (if port 3000 is already in use it picks 3001, 3002, … —
that works out of the box). Interactive API docs: <http://localhost:8020/docs>.

- On macOS/Linux use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.
- Both servers must be running; the frontend calls this API at
  `http://localhost:8020` by default (`NUXT_PUBLIC_API_BASE` overrides it).

---

## What this service is

A thin FastAPI wrapper around the frozen fuzzy core (`../src/fuzzy_advisor.py`),
which is **not modified**. The frontend never computes fuzzy values: ranges,
tiers, membership curves, rules, activation and scores all come from here.

- `app/core.py` builds **one** `FloodRiskAdvisor` at startup and serialises every
  evaluation behind a `threading.Lock` (the core's shared simulation is not
  thread-safe). FastAPI runs the sync endpoints in its worker threadpool.
- Validation mirrors the core's input contract (ranges, no booleans/strings/
  non-finite numbers) and returns field-level 422 errors:
  `{"detail": [{"field": "...", "message": "..."}]}`.
- Data access lives in `app/services/` so a future live-fetch provider
  (Open-Meteo / JPS) can be added without changing the frontend.

Full API reference, data contract and architecture: [`../WEB_APP.md`](../WEB_APP.md).

## Endpoints (base `/api`)

| Method & path | Purpose |
|---|---|
| `GET /api/health` | Liveness, rule count, resolution |
| `GET /api/meta` | Input ranges/units, tiers + advisories, effective score span, 8 scenario presets, disclaimer |
| `POST /api/evaluate` | One input triple → `{score, tier, advisory}` |
| `POST /api/evaluate/batch` | Up to 100 rows → `{results: [...]}` |
| `GET /api/fis/memberships?points=201` | Downsampled membership curves for all 4 variables |
| `GET /api/fis/rules` | 36 structured rules (`R01`–`R36`) |
| `POST /api/fis/activation` | Membership degrees, firing strengths, output curves + result |
| `GET /api/fis/surface` | Cached control-surface slices (2D/3D data) |
| `GET /api/backtest/events` | Historical event list (`data/events.json`) |
| `GET /api/backtest/events/{id}` | Scored historical series for one event |

## Configuration

| Environment variable | Default | Meaning |
|---|---|---|
| `FLOODGUARD_CORS_ORIGINS` | *(unset)* | Comma-separated allowed origins (e.g. `http://localhost:3000`). When unset, any `localhost` / `127.0.0.1` origin on any port is allowed. |
| `FLOODGUARD_DATA_DIR` | `<project root>/data` | Folder holding `events.json` and `events/<id>.csv` for the backtest endpoints. |

## Control-surface cache

`GET /api/fis/surface` serves `app/data/surfaces.json` (three 21×21 slices,
1,323 evaluations). The file is pre-generated; regenerate it after a core
change (takes ~20 s):

```powershell
.\.venv\Scripts\python.exe backend\scripts\precompute_surface.py
```

## Tests

```powershell
# API tests (35) — run from project root
.\.venv\Scripts\python.exe -m pytest backend\tests -q

# Frozen core tests (86) — unchanged
.\.venv\Scripts\python.exe -m pytest -q
```

## Layout

```text
backend/
├─ requirements.txt / requirements-dev.txt
├─ scripts/precompute_surface.py
├─ app/
│  ├─ main.py            # app, CORS, lifespan, error handlers
│  ├─ core.py            # AdvisorEngine: one advisor + lock
│  ├─ dependencies.py    # engine dependency
│  ├─ schemas.py         # Pydantic models bounded by core constants
│  ├─ errors.py          # ApiFieldError → 422 {detail: [{field, message}]}
│  ├─ scenarios.py       # 8 calibrated presets
│  ├─ routers/           # meta, evaluate, fis, backtest
│  ├─ services/          # variables, fis_data, surfaces, backtest loader
│  └─ data/surfaces.json # cached control surfaces
└─ tests/                # test_api.py + conftest.py
```
