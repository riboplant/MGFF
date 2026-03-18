# Mapa Global de Flujos Financieros — Design Spec

**Date:** 2026-03-18
**Status:** Approved

---

## Overview

An interactive web application that visualizes global financial flows on an animated 3D globe. Users can explore how money moves between countries (FDI, remittances, sovereign debt, trade), filter by flow type, navigate through time, and query data via natural language AI.

**Goal:** Visually impactful (Bloomberg/Financial Times style), technically solid, deployable, and extensible.

---

## Stack

### MVP

| Layer | Technology |
|---|---|
| Frontend framework | React 18 + Vite + TypeScript (strict) |
| 3D Globe | globe.gl (Three.js wrapper) |
| 2D Charts | D3.js |
| Styles | Tailwind CSS v4 |
| UI Animations | Framer Motion |
| State management | Zustand |
| Data fetching | React Query |
| Backend / API | FastAPI (Python) |
| Database | DuckDB (queries on Parquet files) |

### V2 additions

| Layer | Technology |
|---|---|
| AI / Chat | Anthropic Claude API (claude-sonnet) |

---

## Monorepo Structure

```
MGFF/
├── package.json               ← npm workspace root ("workspaces": ["frontend"])
├── frontend/                  ← workspace "frontend"
│   ├── package.json
│   └── src/...
├── backend/                   ← Python (lives in monorepo, outside npm workspaces)
│   ├── main.py
│   ├── requirements.txt
│   └── ...
├── data-pipeline/
│   └── generate_synthetic.py  ← generates flows.parquet + countries.parquet
│                                 outputs directly to backend/data/processed/
└── docs/
```

Root `package.json` includes:
- `"dev"` script: uses `concurrently` to start frontend (Vite) and backend (uvicorn) simultaneously
- `"generate"` script: runs `python data-pipeline/generate_synthetic.py` to populate `backend/data/processed/`

The `generate_synthetic.py` script writes its output directly to `backend/data/processed/` (creates the directory if needed). Run `npm run generate` once before `npm run dev`.

---

## Implementation Strategy: Globe-first

**Phase 1 — Globe with in-memory data**
- `GlobeView` component with synthetic data hardcoded in `src/data/mockFlows.ts`
- No backend required
- Globe shows animated arcs between 30 countries
- State bridge: `filtersStore` is shared between `Navbar` (writes filter changes) and `GlobeView` (reads to recompute visible arcs)

**Phase 2 — Controls and side panel**
- `FlowTypeFilter`, `YearSlider`, `CountryPanel` components
- State in Zustand stores
- Filters recompute the in-memory arc data via `useMemo` in `GlobeView`

**Phase 3 — Backend connected**
- FastAPI + DuckDB serve the same synthetic data (now in Parquet)
- Frontend replaces mocks with React Query calling `/api/flows`
- `mockFlows.ts` is deleted

---

## Frontend Architecture

### Component Tree (MVP)

```
App
├── Navbar
│   ├── FlowTypeFilter       ← toggle buttons per flow type (writes filtersStore)
│   └── YearSlider           ← scrubber 2000–2023 (writes filtersStore)
├── GlobeView                ← globe.gl, occupies center (reads filtersStore)
└── CountryPanel             ← slide-in on country click (reads globeStore)
    ├── CountryBarChart      ← top 5 partners (D3)
    └── FlowDetails          ← breakdown by type
```

**Note on `globe.gl` architecture:** `globe.gl` is an imperative, canvas-based library. All configuration (arc data, point data, colors, callbacks) is passed as props to a single `<Globe>` element — it does not accept React children. `ArcLayer` and `CountryMarker` in the folder structure are **logical modules** (hooks or configuration helpers), not rendered JSX children. They export configuration objects/functions that are composed into the single `<Globe>` props in `GlobeView.tsx`.

### Folder Structure

```
frontend/src/
├── components/
│   ├── Globe/
│   │   ├── GlobeView.tsx         ← single <Globe> element, composes arc/point config
│   │   ├── arcConfig.ts          ← arc data + color/stroke config helpers (not JSX)
│   │   └── pointConfig.ts        ← point/marker config helpers (not JSX)
│   ├── Panels/
│   │   ├── CountryPanel.tsx
│   │   └── FlowDetails.tsx
│   ├── Filters/
│   │   ├── FlowTypeFilter.tsx
│   │   └── YearSlider.tsx
│   └── Charts/
│       └── CountryBarChart.tsx
├── store/
│   ├── globeStore.ts         ← selected country ISO3, camera POV
│   └── filtersStore.ts       ← active flow type, selected year
├── hooks/
│   ├── useFlows.ts           ← React Query for flows
│   └── useCountry.ts         ← country data
├── data/
│   └── mockFlows.ts          ← synthetic data (Phase 1–2 only, deleted in Phase 3)
├── types/
│   └── index.ts
└── utils/
    ├── colorScale.ts
    ├── geoUtils.ts
    ├── formatters.ts
    └── theme.ts              ← design constants
```

### Zustand Stores

- **`globeStore`**: selected country ISO3, camera POV
- **`filtersStore`**: active flow type (`FDI | REMITTANCES | TRADE_EXPORT | TRADE_IMPORT | DEBT`), selected year

`filtersStore` is the shared state bridge: `Navbar` writes to it, `GlobeView` reads from it and recomputes visible arcs with `useMemo`. Hooks `useFlows` and `useCountry` also read from these stores to build their React Query cache keys.

### TypeScript and globe.gl

`globe.gl` has incomplete type definitions. To avoid `any` leakage while maintaining TypeScript strict mode, create a `src/types/globe.d.ts` shim with typed interfaces for the props used in this project. Casting to `unknown` then to the shim type is acceptable at the `<Globe>` boundary; no `any` elsewhere.

### Design System

```typescript
// src/utils/theme.ts
const COLORS = {
  bg: '#0a0a0f',
  surface: '#12121a',
  border: '#1e1e2e',
  textPrimary: '#e2e8f0',
  textSecondary: '#64748b',
  accent: '#3a86ff',
}

const FLOW_COLORS = {
  FDI:           '#3a86ff',
  REMITTANCES:   '#8338ec',
  TRADE_EXPORT:  '#06d6a0',
  TRADE_IMPORT:  '#ffbe0b',
  DEBT:          '#ff006e',
}
```

Fonts: Inter for UI, JetBrains Mono for numbers. Glassmorphism on side panels (`backdrop-blur + bg-opacity`).

### Responsive Layout

The app targets desktop-first with touch support for mobile:

- **Desktop (≥1024px):** Globe occupies full center, `CountryPanel` slides in from the right (340px fixed width).
- **Mobile (<768px):** Globe is full-screen. `CountryPanel` slides up from the bottom (60% viewport height). `Navbar` collapses: `FlowTypeFilter` into a horizontal scroll row, `YearSlider` stacked below.
- `globe.gl` supports touch events natively (rotate, pinch-to-zoom).

---

## Globe Configuration (globe.gl)

```typescript
{
  backgroundColor: '#0a0a0f',
  // NOTE: requires internet access (CDN). Falls back to solid-color globe if offline.
  globeImageUrl: '//unpkg.com/three-globe/example/img/earth-night.jpg',
  atmosphereColor: '#3a86ff',
  atmosphereAltitude: 0.15,
  arcColor: (flow) => getFlowColor(flow.flow_type),
  arcAltitude: 0.3,
  // value_usd is always >= 10 (million USD) in synthetic data, so Math.log is always > 0
  arcStroke: (flow) => Math.log(Math.max(flow.value_usd, 10)) / 10,
  arcDashLength: 0.4,
  arcDashGap: 0.2,
  arcDashAnimateTime: 2000,
  pointColor: () => '#ffffff',
  pointAltitude: 0.01,
  pointRadius: 0.4,
}
```

**Texture note:** `globeImageUrl` loads from unpkg CDN — internet access is required during local development. If offline, the globe falls back to a solid-color sphere (see Error Handling). A local copy of the texture can optionally be placed in `frontend/public/earth-night.jpg` and referenced as `/earth-night.jpg`.

**Performance constraint:** max 500 arcs visible simultaneously. If more data exists, show only the highest-value flows. Use `useMemo` aggressively.

---

## Backend Architecture

```
backend/
├── main.py              ← FastAPI app, CORS middleware, mounts routers
├── routers/
│   ├── flows.py         ← GET /api/flows
│   └── countries.py     ← GET /api/countries/{iso3}
├── services/
│   ├── db.py            ← singleton DuckDB connection + query helpers
│   └── cache.py         ← in-memory cache using cachetools.TTLCache (TTL 5 min)
└── data/
    └── processed/
        ├── flows.parquet
        └── countries.parquet
```

No ORM. Direct SQL queries on Parquet files. DuckDB handles analytical aggregations in <50ms over millions of rows.

### API Endpoints (MVP)

**`GET /api/flows`**
```
Query params: flow_type, year_from, year_to, source, target, limit (default 500)
Response:
{
  "flows": [
    { "source": "USA", "target": "ARG", "year": 2022, "value_usd": 1250.5, "flow_type": "FDI" }
  ],
  "total": 4823,
  "metadata": {
    "year_range": [2000, 2023]   // [min_year, max_year] tuple — always two integers
  }
}
```

**`GET /api/countries/{iso3}`**
```
Response:
{
  "iso3": "ARG",
  "name": "Argentina",
  "region": "South America",
  "lat": -38.4161,
  "lon": -63.6167,
  "summary": {
    // top_partners: top 5 countries by total value_usd summed across all years
    // and the currently active flow_type (defaults to FDI if not specified).
    // Query param: flow_type (optional, defaults to FDI)
    "top_partners": ["USA", "BRA", "ESP", "CHN", "DEU"],
    "top_flow_type": "FDI",
    "total_inbound_usd": 85000,
    "total_outbound_usd": 12000
  }
}
```

**Top partners ranking metric:** sum of `value_usd` across all years for the specified `flow_type`. "Partner" means the other country in a flow where the queried country is either source or target.

### Parquet Schema

```
flows.parquet:
  flow_id: string
  source_country: string (ISO3)
  target_country: string (ISO3)
  year: integer
  value_usd: float (millions, minimum 10.0)
  flow_type: enum [FDI, REMITTANCES, TRADE_EXPORT, TRADE_IMPORT, DEBT]
  // direction is derived (not stored): inbound = this country is target, outbound = source
  // The direction field is NOT in the schema; directionality is computed at query time.

countries.parquet:
  iso3: string
  name: string
  name_es: string
  region: string
  lat: float
  lon: float
  flag_emoji: string
```

### Synthetic Data Generation (`data-pipeline/generate_synthetic.py`)

- 30 countries (largest GDPs + regional representation)
- FDI flows between all relevant pairs, years 2000–2023
- Values realistically scaled by country GDP — minimum `value_usd` is **10.0** (million USD)
- Output written directly to `backend/data/processed/` (directory created if absent)
- Output: `flows.parquet` (~50k rows), `countries.parquet` (30 rows with lat/lon)

---

## Data Flow

```
npm run generate
  → data-pipeline/generate_synthetic.py
  → backend/data/processed/{flows,countries}.parquet
                              ↓
                        DuckDB (backend, npm run dev)
                              ↓  HTTP REST
                        React Query (frontend)
                              ↓
                        Zustand stores (filtersStore, globeStore)
                              ↓
                        globe.gl (render)
```

---

## Error Handling

- **Frontend:** React Query handles retries (2 attempts). `isLoading`/`isError` states show skeletons or inline messages — no global crashes.
- **Globe:** Empty `arcsData` shows the planet without arcs (doesn't break). Texture load failure (e.g., offline) falls back to a solid `#1a237e` dark-blue globe via `onGlobeReady` error handler.
- **Backend:** Standard HTTP errors (422 for invalid params, 500 with generic message). No stack traces exposed to client.
- **Missing data:** Country panel shows "Sin datos disponibles" instead of an empty chart.

---

## Testing (MVP scope)

- `tsc --noEmit` clean as a gate
- Unit tests (Vitest) for: `colorScale.ts`, `formatters.ts`, `geoUtils.ts`
- Backend smoke tests (pytest): verify `/api/flows` and `/api/countries/USA` return 200 with synthetic data loaded
- No frontend-backend integration tests in MVP (added in V1)

---

## MVP Success Criteria

- Globe loads in under 3 seconds
- Arcs animate smoothly without framerate drops
- Changing the year updates arcs in under 500ms
- Country panel shows data from DuckDB (synthetic)
- App works on mobile (touch globe, responsive layout)
- Zero TypeScript errors (`tsc --noEmit` clean)

---

## Feature Roadmap

### MVP (current scope)
1. Functional 3D globe with animated FDI arcs (top 500 flows by value)
2. Flow type filter (toggle buttons)
3. Country side panel on click — top 5 partners + mini bar chart
4. Timeline scrubber — year 2000–2023, globe updates
5. Synthetic data loaded in DuckDB

### V1
6. Multiple datasets (Remittances, Trade — real data from UNCTAD / World Bank)
7. 2D Heatmap view (toggle)
8. Ranking panel — top 10 countries by inbound/outbound flow
9. Historical evolution chart (D3 line chart)
10. "Animated history" mode — auto-play advancing years

### V2
11. AI Chat — natural language input animates the globe with response (Claude API)
12. Anomaly detection — highlight flows that grew >200% YoY
13. Export as image/video
14. Country comparison — split screen mode

---

## Technical Constraints

- `globe.gl` is not SSR-compatible. With Vite this is not an issue.
- CORS: `CORSMiddleware` in FastAPI configured for `http://localhost:5173`
- Chat rate limiting (V2): 10 requests/minute per session
- TypeScript strict mode, no `any` — use `src/types/globe.d.ts` shim for globe.gl types
- Small components with single responsibility
- Custom hooks for all data logic
- Comments in English, UI messages in Spanish
- Design constants centralized in `src/utils/theme.ts`
- `cachetools` must be added to `requirements.txt` for TTLCache
