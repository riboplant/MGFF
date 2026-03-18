# Datos Reales — Design Spec

**Date:** 2026-03-18
**Status:** Approved

---

## Overview

Replace the synthetic financial flows dataset with real bilateral data sourced from IMF DOTS (trade), OECD (FDI), and World Bank KNOMAD (remittances). Sovereign debt remains synthetic. Expand country coverage from 30 hardcoded countries to all available (~180). The backend gains a `GET /api/countries` list endpoint and a `POST /api/admin/reload` endpoint. The frontend replaces the static `MOCK_COUNTRIES` array with data fetched from the backend.

**Goal:** Make the globe show real financial flows, covering 1990–2023 across all available country pairs.

---

## Stack Changes

No new dependencies on the frontend. Python pipeline additions:

| Package | Purpose |
|---|---|
| `requests` | HTTP calls to IMF, OECD, World Bank APIs |
| `openpyxl` | Parse World Bank KNOMAD Excel matrices |
| `pycountry` | ISO3/ISO2 lookups for country normalization |

These are added to `backend/requirements.txt` (shared venv) and used only by the pipeline scripts.

---

## Data Sources

### IMF DOTS — `TRADE_EXPORT`, `TRADE_IMPORT`

- **API:** `http://dataservices.imf.org/REST/SDMX_JSON.svc/` — public, no API key
- **Indicators:** `TXG_FOB_USD` (exports FOB), `TMG_CIF_USD` (imports CIF)
- **Coverage:** ~185 reporter countries, bilateral pairs, 1990–2023
- **Strategy:** Iterate by reporter country, request all partners for full year range. Cache raw JSON response per country in `data-pipeline/cache/trade/`. Map IMF country codes → ISO3 using a static dictionary (IMF uses non-standard codes for ~20 territories).
- **Output:** rows where `value_usd` is in millions USD

### OECD FDI — `FDI`

- **API:** `https://stats.oecd.org/SDMX-JSON/data/FDI_FLOW_PARTNER` — public, no API key
- **Coverage:** ~36 OECD reporter countries, ~200 partner countries, 1990–2023 (pre-1995 sparse)
- **Strategy:** Request full dataset per reporter country. Cache in `data-pipeline/cache/fdi/`. Include only available years — no artificial gap-filling.
- **Output:** rows where `value_usd` is in millions USD

### World Bank KNOMAD — `REMITTANCES`

- **Source:** Bilateral remittance matrices, 3 snapshots: 2010, 2017, 2021 (Excel files at fixed World Bank URLs)
- **Strategy:**
  - Download and cache 3 Excel files in `data-pipeline/cache/remittances/`
  - Parse sender→receiver bilateral matrices
  - Interpolate linearly between 2010→2017→2021 for intermediate years
  - Extrapolate 2021→2023 with flat trend (no growth assumption)
  - Extrapolate 1990→2009 backward from 2010 at −2%/year
- **Output:** rows where `value_usd` is in millions USD

### DEBT — Synthetic

No public bilateral sovereign debt API exists. The existing synthetic generator is kept for `DEBT` flows only.

---

## Pipeline Architecture

```
data-pipeline/
├── fetchers/
│   ├── __init__.py
│   ├── fetch_trade.py        # IMF DOTS → TRADE_EXPORT + TRADE_IMPORT rows
│   ├── fetch_fdi.py          # OECD SDMX → FDI rows
│   └── fetch_remittances.py  # World Bank KNOMAD → REMITTANCES rows
├── countries.json            # static lookup: iso3 → name, name_es, region, lat, lon
├── cache/                    # gitignored — raw API responses + Excel files
│   ├── trade/
│   ├── fdi/
│   └── remittances/
├── build.py                  # orchestrator
└── generate_synthetic.py     # kept — produces DEBT rows + fallback
```

### `build.py` — Orchestrator

1. Run `fetch_trade.py` → DataFrame
2. Run `fetch_fdi.py` → DataFrame
3. Run `fetch_remittances.py` → DataFrame
4. Run `generate_synthetic.py` (DEBT only) → DataFrame
5. `pd.concat` all DataFrames, assign `flow_id`, write `backend/data/processed/flows.parquet`
6. Build countries DataFrame from `countries.json`, write `backend/data/processed/countries.parquet`

If any fetcher raises an exception, log the error and continue with remaining sources (partial degradation). Final Parquet is written only if at least one source succeeded.

Each fetcher checks its cache directory first. If a cache file exists and is less than 7 days old, it reads from cache instead of calling the API.

### `countries.json`

Static file committed to the repo. Contains ~180 countries:

```json
[
  { "iso3": "USA", "name": "United States", "name_es": "Estados Unidos",
    "region": "North America", "lat": 38.9, "lon": -77.0 },
  ...
]
```

Flag emojis are computed at runtime from ISO2 codes (each letter maps to a Unicode Regional Indicator Symbol — no emoji data stored in JSON).

---

## Backend Changes

### New endpoint: `GET /api/countries`

```python
@router.get("/countries")
def list_countries():
    # SELECT * FROM countries ORDER BY name
    # Cached with TTLCache, key = "all_countries"
```

Returns the full countries list as a JSON array. Used by the frontend on app load.

### New endpoint: `POST /api/admin/reload`

```python
@app.post("/api/admin/reload")
def reload():
    db.reset()  # sets _conn = None
    return {"status": "reloaded"}
```

`db.reset()` destroys the DuckDB singleton so the next query recreates it from the updated Parquet files on disk. Allows refreshing data without restarting uvicorn.

### `backend/routers/countries.py` changes

- Add `list_countries()` handler (new function in existing file)
- Existing `get_country(iso3)` handler unchanged

---

## Frontend Changes

### New hook: `useCountries`

```typescript
// frontend/src/hooks/useCountries.ts
export function useCountries() {
  return useQuery<Country[]>({
    queryKey: ['countries'],
    queryFn: () => fetch(`${API_BASE}/api/countries`).then(r => r.json()),
    staleTime: Infinity,  // countries don't change at runtime
  })
}
```

### `GlobeView.tsx`

- Replace `import { MOCK_COUNTRIES } from '../../data/mockCountries'` with `useCountries()`
- Pass `countries ?? []` to `buildArcData` and `globe.pointsData()`
- Globe initializes with empty points, populates reactively when `useCountries` resolves (same pattern as `arcsData`)

### `CountryPanel.tsx`

- Replace `MOCK_COUNTRIES.find(...)` lookup with `countries?.find(...)` from `useCountries()`
- No visual changes

### Deleted file

- `frontend/src/data/mockCountries.ts` — removed once `useCountries` is wired

---

## Error Handling

- **Fetcher failure:** `build.py` logs error, continues. Partial data is better than no data.
- **Cache miss + API down:** fetcher raises, `build.py` logs, skips that flow type.
- **`useCountries` loading:** globe renders without points until data arrives. No spinner needed — the globe texture and atmosphere load immediately.
- **`useCountries` error:** globe renders without points. `CountryPanel` never opens (no clickable points). Silent degradation — no error UI needed since the globe still shows arcs.

---

## Testing

- **Pipeline:** `pytest data-pipeline/tests/` — unit tests for each normalizer function (ISO3 mapping, interpolation, flag emoji generation) using small fixture DataFrames, no real API calls.
- **Backend:** existing smoke tests cover the new `GET /api/countries` endpoint with one additional test case.
- **Frontend:** existing Vitest tests pass unchanged. No new component tests needed (logic moves to hooks, which are tested indirectly via integration).
