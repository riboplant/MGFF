# Mapa Global de Flujos Financieros — Design Spec

**Date:** 2026-03-18
**Status:** Approved

---

## Overview

An interactive web application that visualizes global financial flows on an animated 3D globe. Users can explore how money moves between countries (FDI, remittances, sovereign debt, trade), filter by flow type, navigate through time, and query data via natural language AI.

**Goal:** Visually impactful (Bloomberg/Financial Times style), technically solid, deployable, and extensible.

---

## Stack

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
| AI / Chat | Anthropic Claude API (claude-sonnet) — V2 |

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
└── docs/
```

Root `package.json` includes a `dev` script using `concurrently` to start frontend and backend simultaneously.

---

## Implementation Strategy: Globe-first

**Phase 1 — Globe with in-memory data**
- `GlobeView` component with synthetic data hardcoded in `src/data/mockFlows.ts`
- No backend required
- Globe shows animated arcs between 30 countries

**Phase 2 — Controls and side panel**
- `FlowTypeFilter`, `YearSlider`, `CountryPanel` components
- State in Zustand stores
- Filters mutate in-memory data

**Phase 3 — Backend connected**
- FastAPI + DuckDB serve the same synthetic data (now in Parquet)
- Frontend replaces mocks with React Query calling `/api/flows`

---

## Frontend Architecture

### Component Tree (MVP)

```
App
├── Navbar
│   ├── FlowTypeFilter       ← toggle buttons per flow type
│   └── YearSlider           ← scrubber 2000–2023
├── GlobeView                ← globe.gl, occupies center
│   ├── ArcLayer             ← animated arcs
│   └── CountryMarker        ← white dots
└── CountryPanel             ← slide-in on country click
    ├── CountryBarChart      ← top 5 partners (D3)
    └── FlowDetails          ← breakdown by type
```

### Folder Structure

```
frontend/src/
├── components/
│   ├── Globe/
│   │   ├── GlobeView.tsx
│   │   ├── ArcLayer.tsx
│   │   └── CountryMarker.tsx
│   ├── Panels/
│   │   ├── CountryPanel.tsx
│   │   └── FlowDetails.tsx
│   ├── Filters/
│   │   ├── FlowTypeFilter.tsx
│   │   └── YearSlider.tsx
│   └── Charts/
│       └── CountryBarChart.tsx
├── store/
│   ├── globeStore.ts         ← selected country, camera point
│   └── filtersStore.ts       ← active flow type, selected year
├── hooks/
│   ├── useFlows.ts           ← React Query for flows
│   └── useCountry.ts         ← country data
├── data/
│   └── mockFlows.ts          ← synthetic data (Phase 1 only)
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

Hooks `useFlows` and `useCountry` read from these stores and drive React Query.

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

---

## Globe Configuration (globe.gl)

```typescript
{
  backgroundColor: '#0a0a0f',
  globeImageUrl: '//unpkg.com/three-globe/example/img/earth-night.jpg',
  atmosphereColor: '#3a86ff',
  atmosphereAltitude: 0.15,
  arcColor: (flow) => getFlowColor(flow.flow_type),
  arcAltitude: 0.3,
  arcStroke: (flow) => Math.log(flow.value_usd) / 10,
  arcDashLength: 0.4,
  arcDashGap: 0.2,
  arcDashAnimateTime: 2000,
  pointColor: () => '#ffffff',
  pointAltitude: 0.01,
  pointRadius: 0.4,
}
```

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
│   └── cache.py         ← in-memory cache (TTL 5 min) with functools.lru_cache
└── data/
    └── processed/
        ├── flows.parquet
        └── countries.parquet
```

No ORM. Direct SQL queries on Parquet files. DuckDB handles analytical aggregations in <50ms over millions of rows.

### API Endpoints (MVP)

**`GET /api/flows`**
```
Query params: flow_type, year_from, year_to, source, target, limit
Response: { flows: [...], total: int, metadata: { year_range: [...] } }
```

**`GET /api/countries/{iso3}`**
```
Response: { iso3, name, region, lat, lon, summary: { top_partners, top_flow_type, totals } }
```

### Parquet Schema

```
flows.parquet:
  flow_id: string
  source_country: string (ISO3)
  target_country: string (ISO3)
  year: integer
  value_usd: float (millions)
  flow_type: enum [FDI, REMITTANCES, TRADE_EXPORT, TRADE_IMPORT, DEBT]
  direction: enum [inbound, outbound]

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
- Values realistically scaled by country GDP (not pure random)
- Output: `flows.parquet` (~50k rows), `countries.parquet` (30 rows with lat/lon)

---

## Data Flow

```
generate_synthetic.py → flows.parquet
                              ↓
                        DuckDB (backend)
                              ↓  HTTP REST
                        React Query (frontend)
                              ↓
                        Zustand stores
                              ↓
                        globe.gl (render)
```

---

## Error Handling

- **Frontend:** React Query handles retries (2 attempts). `isLoading`/`isError` states show skeletons or inline messages — no global crashes.
- **Globe:** Empty `arcsData` shows the planet without arcs (doesn't break). Texture load failure falls back to solid-color globe.
- **Backend:** Standard HTTP errors (422 for invalid params, 500 with generic message). No stack traces exposed to client.
- **Missing data:** Country panel shows "Sin datos disponibles" instead of empty chart.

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
- Country panel shows real data from DuckDB
- App works on mobile (touch globe)
- Zero TypeScript errors (`tsc --noEmit` clean)

---

## Feature Roadmap

### MVP (current scope)
1. Functional 3D globe with animated FDI arcs (top 50 flow countries)
2. Flow type filter (toggle buttons)
3. Country side panel on click — top 5 partners + mini bar chart
4. Timeline scrubber — year 2000–2023, globe updates
5. Synthetic data loaded in DuckDB

### V1
6. Multiple datasets (Remittances, Trade)
7. 2D Heatmap view (toggle)
8. Ranking panel — top 10 countries by inbound/outbound flow
9. Historical evolution chart (D3 line chart)
10. "Animated history" mode — auto-play advancing years

### V2
11. AI Chat — natural language input animates the globe with response
12. Anomaly detection — highlight flows that grew >200% YoY
13. Export as image/video
14. Country comparison — split screen mode

---

## Technical Constraints

- `globe.gl` is not SSR-compatible. With Vite this is not an issue.
- CORS: `CORSMiddleware` in FastAPI configured for `http://localhost:5173`
- Chat rate limiting (V2): 10 requests/minute per session
- TypeScript strict mode, no `any`
- Small components with single responsibility
- Custom hooks for all data logic
- Comments in English, UI messages in Spanish
- Design constants centralized in `src/utils/theme.ts`
