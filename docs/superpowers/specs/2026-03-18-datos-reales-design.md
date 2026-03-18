# Datos Reales — Design Spec

**Date:** 2026-03-18
**Status:** Approved

---

## Overview

Replace the synthetic financial flows dataset with real bilateral data sourced from IMF DOTS (trade), OECD (FDI), and World Bank KNOMAD (remittances). Sovereign debt remains synthetic. Expand country coverage from 30 hardcoded countries to all available (~180). The backend gains a `GET /api/countries` list endpoint and a dev-only `POST /api/admin/reload` endpoint. The frontend replaces the static `MOCK_COUNTRIES` array with data fetched from the backend.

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
- **Strategy:** Iterate by reporter country, request all partners for full year range. Cache raw JSON response per country in `data-pipeline/cache/trade/<iso3>.json`. If cache file exists and `os.path.getmtime()` shows it is less than 7 days old, read from cache; otherwise fetch from API. Map IMF country codes → ISO3 using a static dictionary bundled in `fetchers/imf_iso_map.py`.
- **IMF code mapping:** The authoritative codelist is at `http://dataservices.imf.org/REST/SDMX_JSON.svc/CodeList/CL_AREA_DOT`. Non-standard codes include aggregates (e.g. `"W00"` → world, `"1C_199"` → low-income countries) and territories not in ISO3 (e.g. `"XC"` → Kosovo, `"1B_036"` → Pacific island groups). Rows whose IMF code cannot be resolved to a valid ISO3 are **silently dropped** with a `logging.debug` message — they are typically aggregates, not individual countries.
- **Output:** rows where `value_usd` is in millions USD

### OECD FDI — `FDI`

- **API:** `https://stats.oecd.org/SDMX-JSON/data/FDI_FLOW_PARTNER` — public, no API key
- **Coverage:** ~36 OECD reporter countries, ~200 partner countries, 1990–2023 (pre-1995 sparse)
- **Trade-off vs UNCTAD:** UNCTAD covers ~200+ economies as reporters but has no machine-readable REST API (requires manual CSV bulk download). OECD offers a stable SDMX-JSON API at the cost of narrower reporter coverage (~36 OECD members as origin countries only). This trade-off is intentional — automation and reproducibility are prioritized over marginal additional coverage.
- **Strategy:** Request full dataset per reporter country. Cache in `data-pipeline/cache/fdi/<iso3>.json` using same 7-day mtime rule. Include only available years — no artificial gap-filling for sparse pre-1995 data.
- **Output:** rows where `value_usd` is in millions USD

### World Bank KNOMAD — `REMITTANCES`

- **Source:** Bilateral remittance matrices, 3 snapshots: 2010, 2017, 2021 (Excel files at fixed World Bank URLs)
- **Strategy:**
  - Download and cache 3 Excel files in `data-pipeline/cache/remittances/` using same 7-day mtime rule
  - Parse sender→receiver bilateral matrices
  - Interpolate linearly between 2010→2017→2021 for intermediate years
  - Extrapolate 2021→2023 with flat trend (no growth assumption)
  - Extrapolate 1990→2009 backward from 2010 at −2%/year (conservative reversal of historical ~5%/year growth; this range is **modeled data, not measured data**)
- **Data quality note:** Years 1990–2009 and 2022–2023 are model estimates. They are stored with the same schema as measured years; consumers should be aware that only 2010, 2017, and 2021 are directly observed.
- **Output:** rows where `value_usd` is in millions USD

### DEBT — Synthetic

No public bilateral sovereign debt API exists. `generate_synthetic.py` is updated to produce only `DEBT` rows (removing the FDI corridors it previously generated). Output is merged with real data in `build.py`.

---

## Pipeline Architecture

```
data-pipeline/
├── fetchers/
│   ├── __init__.py
│   ├── imf_iso_map.py        # static dict: IMF code → ISO3
│   ├── fetch_trade.py        # IMF DOTS → TRADE_EXPORT + TRADE_IMPORT rows
│   ├── fetch_fdi.py          # OECD SDMX → FDI rows
│   └── fetch_remittances.py  # World Bank KNOMAD → REMITTANCES rows
├── countries.json            # static lookup: iso3, iso2, name, name_es, region, lat, lon
├── cache/                    # gitignored — raw API responses + Excel files
│   ├── trade/
│   ├── fdi/
│   └── remittances/
├── build.py                  # orchestrator
└── generate_synthetic.py     # updated — exposes generate_debt_rows() function
```

### `generate_synthetic.py` — refactor

The existing script is refactored to expose an importable function instead of writing Parquet as a side effect:

```python
def generate_debt_rows() -> pd.DataFrame:
    """Return synthetic DEBT flows as a DataFrame. No file I/O."""
    ...

if __name__ == "__main__":
    # standalone fallback — still writes full Parquet (all types) for dev use
    df = generate_debt_rows()
    df.to_parquet(OUTPUT_DIR / "flows.parquet", index=False)
```

The root `package.json` `"generate"` script is updated to call `build.py` instead of `generate_synthetic.py`:
```json
"generate": "python data-pipeline/build.py"
```

### `build.py` — Orchestrator

```python
from fetchers.fetch_trade import fetch_trade
from fetchers.fetch_fdi import fetch_fdi
from fetchers.fetch_remittances import fetch_remittances
from generate_synthetic import generate_debt_rows
```

1. Call `fetch_trade()` → DataFrame
2. Call `fetch_fdi()` → DataFrame
3. Call `fetch_remittances()` → DataFrame
4. Call `generate_debt_rows()` → DataFrame
5. `pd.concat` all DataFrames, assign `flow_id`, write `backend/data/processed/flows.parquet`
6. Build countries DataFrame from `countries.json` (add computed `flag_emoji` column), write `backend/data/processed/countries.parquet`

**Bootstrap note:** `countries.parquet` is always regenerated from the bundled `countries.json` in step 6. On a fresh clone with no Parquet files, running `python data-pipeline/build.py` is the required first step — same as the MVP's `npm run generate`. The `README` documents this.

**Partial degradation:** If any fetcher raises an exception, `build.py` logs the error and continues with remaining sources. The final Parquet is written as long as at least one flow-type source succeeded. This ensures a network failure for one API does not block the entire pipeline.

### `countries.json`

Static file committed to the repo. Contains ~180 countries with both ISO codes:

```json
[
  { "iso3": "USA", "iso2": "US", "name": "United States", "name_es": "Estados Unidos",
    "region": "North America", "lat": 38.9, "lon": -77.0 },
  ...
]
```

`flag_emoji` is **not stored** in `countries.json`. It is computed at build time in `build.py` from `iso2`:

```python
def iso2_to_flag(iso2: str) -> str:
    return ''.join(chr(0x1F1E6 + ord(c) - ord('A')) for c in iso2.upper())
```

The computed `flag_emoji` column is included in `countries.parquet` and returned by `GET /api/countries`, so the frontend receives it directly and does not need to compute it.

---

## Data Schema

### `flows.parquet` — unchanged from MVP

| Column | Type | Notes |
|---|---|---|
| `flow_id` | string | unique identifier |
| `source_country` | string | ISO3 |
| `target_country` | string | ISO3 |
| `year` | int | 1990–2023 |
| `value_usd` | float | millions USD |
| `flow_type` | string | FDI / REMITTANCES / TRADE_EXPORT / TRADE_IMPORT / DEBT |

No `direction` field — directionality is fully encoded in `source_country` / `target_country` + `flow_type`. (The project planning document referenced a `direction` field that was never implemented in the MVP schema and is not added here.)

### `countries.parquet` — expanded from MVP

| Column | Type | Notes |
|---|---|---|
| `iso3` | string | |
| `iso2` | string | new — needed for flag computation |
| `name` | string | English name |
| `name_es` | string | Spanish name |
| `region` | string | |
| `lat` | float | |
| `lon` | float | |
| `flag_emoji` | string | computed from iso2 at build time |

---

## Backend Changes

### New function: `db.reset()`

Add to `backend/services/db.py`:

```python
def reset() -> None:
    global _conn
    _conn = None
```

Destroys the singleton so the next call to `get_connection()` recreates it by reading the updated Parquet files from disk.

### New endpoint: `GET /api/countries`

Added to `backend/routers/countries.py`:

```python
@router.get("/countries")
def list_countries():
    key = cache.cache_key("all_countries")
    cached = cache.get(key)
    if cached is not None:
        return cached
    result = db.query("SELECT * FROM countries ORDER BY name")
    cache.set(key, result)
    return result
```

**Response shape** — array of objects, one per country:

```json
[
  {
    "iso3": "ARG",
    "iso2": "AR",
    "name": "Argentina",
    "name_es": "Argentina",
    "region": "South America",
    "lat": -34.6,
    "lon": -58.4,
    "flag_emoji": "🇦🇷"
  },
  ...
]
```

The `Country` TypeScript interface gains `iso2: string` to match.

### New endpoint: `POST /api/admin/reload`

Added to `backend/main.py`. **Dev-only** — no authentication, must not be exposed in production. Documents this constraint in a comment.

```python
@app.post("/api/admin/reload")
def reload_data():
    db.reset()
    return {"status": "reloaded"}
```

CORS `allow_methods` is expanded from `["GET"]` to `["GET", "POST"]` in `main.py` to allow this endpoint from the browser during development.

---

## Frontend Changes

### New hook: `useCountries`

```typescript
// frontend/src/hooks/useCountries.ts
export function useCountries() {
  return useQuery<Country[]>({
    queryKey: ['countries'],
    queryFn: () => fetch(`${API_BASE}/api/countries`).then(r => r.json()),
    staleTime: Infinity,
  })
}
```

### `GlobeView.tsx`

- Replace `import { MOCK_COUNTRIES }` with `useCountries()`
- Pass `countries ?? []` to `buildArcData` and `globe.pointsData()`
- Globe initializes with empty points; populates reactively when data arrives (same pattern as `arcsData`)

### `CountryPanel.tsx`

- Accept `countries: Country[]` prop (passed from `App.tsx` which holds the `useCountries` result)
- Replace `MOCK_COUNTRIES.find(...)` with `countries.find(...)`
- No visual changes

### `App.tsx`

- Call `useCountries()` once at the app root
- Pass `countries ?? []` down to `GlobeView` and `CountryPanel`

### `frontend/src/types/index.ts`

- Add `iso2: string` to the `Country` interface

### Deleted file

- `frontend/src/data/mockCountries.ts` — removed once `useCountries` is wired

### Error handling

If `useCountries` fails, the globe renders without points and `CountryPanel` never opens (no clickable points). This is a **deliberate UX trade-off**: the globe still shows animated arcs, which is the primary visual. An error state on country data would obscure the globe for a secondary interaction. This decision is conscious — a toast or status indicator can be added in a future iteration if the UX proves confusing.

---

## Testing

### Pipeline tests (`data-pipeline/tests/`)

**All pipeline tests are fully offline** — no real HTTP calls. Each fetcher function accepts an optional `session` parameter (a `requests.Session`); tests pass a `unittest.mock.MagicMock` in its place. `test_build.py` patches the four source functions directly.

- `test_imf_iso_map.py` — spot-check known IMF→ISO3 mappings against the codelist (e.g. `"US"` → `"USA"`, `"W00"` → dropped); uses the static dictionary only, no network
- `test_normalizers.py` — test interpolation logic, flag emoji generation (`"US"` → `"🇺🇸"`), and that output DataFrames have the correct columns and dtypes
- `test_build.py` — mock all four source functions; verify (a) concat produces correct schema, (b) one fetcher raising still writes Parquet with remaining data

### Backend tests

Add to existing `backend/tests/test_smoke.py`:
- `test_countries_list_returns_200` — `GET /api/countries` returns array with `iso3`, `flag_emoji`
- `test_reload_endpoint` — `POST /api/admin/reload` returns `{"status": "reloaded"}`

### Frontend

Existing Vitest tests pass unchanged. No new tests — `useCountries` logic is thin (fetch + cache) and covered by the backend tests.
