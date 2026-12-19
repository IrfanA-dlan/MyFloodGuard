# MyFloodGuard Frontend — Nuxt 4

## How to run both (backend + frontend)

Run from the project root in **two PowerShell terminals**.

**Terminal 1 — the backend (API on http://localhost:8020):**

```powershell
# One-time: install Python dependencies
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt

# Start the API
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8020
```

**Terminal 2 — this frontend (UI on http://localhost:3000, or the next free port):**

```powershell
cd frontend
bun install      # one-time
bun run dev
```

Open the URL Nuxt prints (if port 3000 is already in use it picks 3001, 3002, … —
that works out of the box). The Advisor page loads a calibrated scenario
automatically once the API answers.

- On macOS/Linux use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.
- Both servers must be running; the backend URL defaults to
  `http://localhost:8020` and can be overridden with `NUXT_PUBLIC_API_BASE`.
- The Advisor page loads a calibrated scenario automatically once the API
  answers.

---

## What this app is

A client-rendered Nuxt 4 single-page app (TypeScript, ECharts 6 + `echarts-gl`)
for the Urban Flash Flood Risk Advisor. It renders data from the FastAPI
backend and **never re-implements fuzzy logic** — ranges, tiers, membership
functions, rules and scores are all fetched from the API.

| Route | Page |
|---|---|
| `/` | **Advisor** — three readings (slider + number input), 8 calibrated scenario presets, risk score with a tier-band scale, tier badge, advisory, "Why this score?" (membership degrees + fired rules), disclaimer |
| `/fis` | **How it works** — membership-function charts + breakpoint tables, the 36-rule matrix, live rule-activation explorer with aggregated output curve, control surface as 2D heatmap or rotatable 3D surface |
| `/backtest` | **Historical check** — event selector, summary strip (rows, peak score, tier distribution), rainfall/water-level + risk-score charts over tier bands, CSV download; shows an informative empty state until `data/events.json` + CSVs exist |

Full API/data-contract notes: [`../WEB_APP.md`](../WEB_APP.md).

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `NUXT_PUBLIC_API_BASE` | `http://localhost:8020` | Base URL of the FastAPI backend. Set it in `frontend/.env` (see `.env.example`) or the environment. |

The backend allows any `localhost` / `127.0.0.1` origin by default, so the
frontend works on any local port. Deployment/build details for the backend
side live in `../backend/README.md`.

## Scripts

| Command | What it does |
|---|---|
| `bun run dev` | Dev server on port 3000 (auto-increments if busy) |
| `bun run typecheck` | `nuxt typecheck` (vue-tsc) |
| `bun run build` | Production build to `.output/` (Nitro node-server preset) |
| `bun run generate` | Static SPA output (same app, `ssr: false`) |
| `bun run preview` | Preview a production build |

## Notes

- Nuxt is pinned to `~4.4.8` because the machine runs Node 22.18; Nuxt 4.5+
  requires Node ≥ 22.19. Tooling uses Bun.
- IBM Plex Sans and IBM Plex Mono are self-hosted from `public/fonts/` (SIL
  Open Font License, see `public/fonts/OFL.txt`), so the demo works offline.
- `echarts` and `echarts-gl` are pre-bundled via `vite.optimizeDeps.include`
  in `nuxt.config.ts` so the dev server does not reload when a chart or the 3D
  surface first opens. `echarts-gl` is lazy-loaded only when "3D surface" is
  selected.
- `ssr: false` keeps the demo simple; charts and inputs are client-side.

## Layout

```text
frontend/
├─ nuxt.config.ts        # ssr: false, runtimeConfig.public.apiBase, optimizeDeps
├─ package.json          # bun scripts; nuxt ~4.4.8, echarts ^6.1, echarts-gl ^2.1
├─ bun.lock
├─ .env.example
├─ public/
│  ├─ favicon.svg
│  └─ fonts/             # self-hosted IBM Plex Sans/Mono woff2 + OFL licence
└─ app/
   ├─ app.vue
   ├─ layouts/default.vue
   ├─ assets/css/main.css   # design tokens, type, base components
   ├─ pages/
   │  ├─ index.vue      # Advisor
   │  ├─ fis.vue        # How it works
   │  └─ backtest.vue   # Historical check
   ├─ components/       # PageHeader, StatePanel, UnderlineTabs, BaseChart,
   │                    # ResultSummary, TierScale, TierBadge, TierLegend,
   │                    # NumberSliderInput, DegreeBars, MembershipChart,
   │                    # RuleMatrix, FiringRulesTable, ActivationOutputChart,
   │                    # SurfaceView
   ├─ composables/      # useApi, useFisMeta, useSharedInputs
   ├─ utils/risk.ts     # tier palette, term colours, formatting helpers
   ├─ utils/chart.ts    # shared ECharts theme and tooltip helpers
   └─ types/api.ts      # API response types
```
