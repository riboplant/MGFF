# Datos Reales Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the 30-country synthetic dataset with real bilateral financial flows from IMF DOTS (trade), OECD (FDI), and World Bank KNOMAD (remittances), expand coverage to ~180 countries, and wire the frontend to fetch the country list from the backend.

**Architecture:** A new `data-pipeline/` module with three independent fetcher scripts plus a refactored `generate_synthetic.py` that produces only DEBT rows. A `build.py` orchestrator concatenates all sources and writes `flows.parquet` + `countries.parquet`. The backend gains `GET /api/countries` (list) and `POST /api/admin/reload`. The frontend replaces `MOCK_COUNTRIES` with `useCountries()`.

**Tech Stack:** Python `requests`, `openpyxl`, `pycountry`; FastAPI; React Query; DuckDB; Parquet.

---

## File Map

**Create:**
- `data-pipeline/fetchers/__init__.py`
- `data-pipeline/fetchers/imf_iso_map.py` — static dict: IMF area code → ISO3
- `data-pipeline/fetchers/fetch_trade.py` — IMF DOTS bilateral trade
- `data-pipeline/fetchers/fetch_fdi.py` — OECD SDMX bilateral FDI
- `data-pipeline/fetchers/fetch_remittances.py` — World Bank KNOMAD bilateral remittances
- `data-pipeline/countries.json` — static ~180-country lookup (iso3, iso2, name, name_es, region, lat, lon)
- `data-pipeline/build.py` — pipeline orchestrator
- `data-pipeline/tests/__init__.py`
- `data-pipeline/tests/test_imf_iso_map.py`
- `data-pipeline/tests/test_normalizers.py`
- `data-pipeline/tests/test_build.py`
- `frontend/src/hooks/useCountries.ts`

**Modify:**
- `backend/requirements.txt` — add requests, openpyxl, pycountry
- `backend/services/db.py` — add `reset()`
- `backend/routers/countries.py` — add `GET /api/countries` list endpoint
- `backend/main.py` — add `POST /api/admin/reload` + expand CORS methods
- `backend/tests/test_smoke.py` — add 2 new tests
- `frontend/src/types/index.ts` — add `iso2: string` to `Country`
- `frontend/src/App.tsx` — call `useCountries()` once, pass down
- `frontend/src/components/Globe/GlobeView.tsx` — accept `countries` prop
- `frontend/src/components/Panels/CountryPanel.tsx` — accept `countries` prop

**Delete:**
- `frontend/src/data/mockCountries.ts` — removed once `useCountries` is wired

**Update:**
- `package.json` — `"generate"` script points to `build.py`

---

## Task 1: Pipeline Dependencies and Cache Dirs

**Files:**
- Modify: `backend/requirements.txt`
- Create: `data-pipeline/cache/.gitkeep` (ensures dirs are tracked)
- Create: `data-pipeline/cache/trade/.gitkeep`
- Create: `data-pipeline/cache/fdi/.gitkeep`
- Create: `data-pipeline/cache/remittances/.gitkeep`

- [ ] **Step 1: Add dependencies to requirements.txt**

Open `backend/requirements.txt` and append:
```
requests==2.32.3
openpyxl==3.1.5
pycountry==24.6.1
```

- [ ] **Step 2: Create cache directory structure**

```bash
mkdir -p data-pipeline/cache/trade data-pipeline/cache/fdi data-pipeline/cache/remittances
touch data-pipeline/cache/trade/.gitkeep
touch data-pipeline/cache/fdi/.gitkeep
touch data-pipeline/cache/remittances/.gitkeep
```

- [ ] **Step 3: Verify .gitignore covers cache contents (not .gitkeep)**

Check `data-pipeline/.gitignore` or the root `.gitignore`. Add if missing:
```
data-pipeline/cache/**
!data-pipeline/cache/**/.gitkeep
```

- [ ] **Step 4: Install new dependencies**

```bash
pip install -r backend/requirements.txt
```

Expected: `Successfully installed requests-2.32.3 openpyxl-3.1.5 pycountry-24.6.1` (or already satisfied)

- [ ] **Step 5: Commit**

```bash
git add backend/requirements.txt data-pipeline/cache/ .gitignore
git commit -m "chore: add pipeline deps and cache dirs"
```

---

## Task 2: `countries.json` — Static Country Lookup

**Files:**
- Create: `data-pipeline/countries.json`

This is a static data file (not generated at runtime). It must contain ~180 countries with iso3, iso2, name, name_es, region, lat, lon. The `flag_emoji` column is NOT stored here — it is computed at build time.

- [ ] **Step 1: Write a one-time bootstrap script to generate the file**

Create `data-pipeline/scripts/bootstrap_countries.py` (this script is run once, not committed):

```python
"""Run once: python data-pipeline/scripts/bootstrap_countries.py"""
import json
import pycountry

# Manual overrides: iso3 -> (name_es, region, lat, lon)
# Region and coords for the most important countries
MANUAL = {
    "USA": ("Estados Unidos", "North America", 38.9, -77.0),
    "CHN": ("China", "East Asia", 39.9, 116.4),
    "DEU": ("Alemania", "Europe", 52.5, 13.4),
    "GBR": ("Reino Unido", "Europe", 51.5, -0.1),
    "JPN": ("Japón", "East Asia", 35.7, 139.7),
    "FRA": ("Francia", "Europe", 48.9, 2.3),
    "CAN": ("Canadá", "North America", 45.4, -75.7),
    "AUS": ("Australia", "Oceania", -35.3, 149.1),
    "BRA": ("Brasil", "South America", -15.8, -47.9),
    "IND": ("India", "South Asia", 28.6, 77.2),
    "KOR": ("Corea del Sur", "East Asia", 37.6, 127.0),
    "NLD": ("Países Bajos", "Europe", 52.4, 4.9),
    "ESP": ("España", "Europe", 40.4, -3.7),
    "CHE": ("Suiza", "Europe", 46.9, 7.4),
    "SGP": ("Singapur", "Southeast Asia", 1.3, 103.8),
    "RUS": ("Rusia", "Europe", 55.8, 37.6),
    "MEX": ("México", "Latin America", 19.4, -99.1),
    "SAU": ("Arabia Saudita", "Middle East", 24.7, 46.7),
    "ZAF": ("Sudáfrica", "Africa", -25.7, 28.2),
    "NGA": ("Nigeria", "Africa", 9.1, 7.5),
    "ARG": ("Argentina", "South America", -34.6, -58.4),
    "CHL": ("Chile", "South America", -33.5, -70.6),
    "COL": ("Colombia", "South America", 4.7, -74.1),
    "IDN": ("Indonesia", "Southeast Asia", -6.2, 106.8),
    "TUR": ("Türkiye", "Europe", 39.9, 32.9),
    "POL": ("Polonia", "Europe", 52.2, 21.0),
    "SWE": ("Suecia", "Europe", 59.3, 18.1),
    "ARE": ("Emiratos Árabes", "Middle East", 24.5, 54.4),
    "EGY": ("Egipto", "Africa", 30.1, 31.2),
    "VNM": ("Vietnam", "Southeast Asia", 21.0, 105.8),
    "PAK": ("Pakistán", "South Asia", 33.7, 73.1),
    "BGD": ("Bangladés", "South Asia", 23.7, 90.4),
    "PHL": ("Filipinas", "Southeast Asia", 14.6, 121.0),
    "THA": ("Tailandia", "Southeast Asia", 13.8, 100.5),
    "MYS": ("Malasia", "Southeast Asia", 3.1, 101.7),
    "IRN": ("Irán", "Middle East", 35.7, 51.4),
    "IRQ": ("Iraq", "Middle East", 33.3, 44.4),
    "ISR": ("Israel", "Middle East", 31.8, 35.2),
    "KWT": ("Kuwait", "Middle East", 29.4, 47.9),
    "QAT": ("Qatar", "Middle East", 25.3, 51.5),
    "NOR": ("Noruega", "Europe", 59.9, 10.7),
    "DNK": ("Dinamarca", "Europe", 55.7, 12.6),
    "FIN": ("Finlandia", "Europe", 60.2, 24.9),
    "AUT": ("Austria", "Europe", 48.2, 16.4),
    "BEL": ("Bélgica", "Europe", 50.8, 4.4),
    "PRT": ("Portugal", "Europe", 38.7, -9.1),
    "ITA": ("Italia", "Europe", 41.9, 12.5),
    "GRC": ("Grecia", "Europe", 37.9, 23.7),
    "CZE": ("República Checa", "Europe", 50.1, 14.5),
    "HUN": ("Hungría", "Europe", 47.5, 19.0),
    "ROU": ("Rumanía", "Europe", 44.4, 26.1),
    "UKR": ("Ucrania", "Europe", 50.4, 30.5),
    "NZL": ("Nueva Zelanda", "Oceania", -41.3, 174.8),
    "ZMB": ("Zambia", "Africa", -15.4, 28.3),
    "KEN": ("Kenia", "Africa", -1.3, 36.8),
    "TZA": ("Tanzania", "Africa", -6.8, 39.3),
    "ETH": ("Etiopía", "Africa", 9.0, 38.7),
    "GHA": ("Ghana", "Africa", 5.6, -0.2),
    "CIV": ("Costa de Marfil", "Africa", 5.3, -4.0),
    "CMR": ("Camerún", "Africa", 3.9, 11.5),
    "MOZ": ("Mozambique", "Africa", -25.9, 32.6),
    "AGO": ("Angola", "Africa", -8.8, 13.2),
    "DZA": ("Argelia", "Africa", 36.7, 3.1),
    "MAR": ("Marruecos", "Africa", 34.0, -6.8),
    "TUN": ("Túnez", "Africa", 36.8, 10.2),
    "LBY": ("Libia", "Africa", 32.9, 13.2),
    "SDN": ("Sudán", "Africa", 15.6, 32.5),
    "COD": ("Congo (RD)", "Africa", -4.3, 15.3),
    "VEN": ("Venezuela", "South America", 10.5, -66.9),
    "PER": ("Perú", "South America", -12.0, -77.0),
    "ECU": ("Ecuador", "South America", -0.2, -78.5),
    "BOL": ("Bolivia", "South America", -16.5, -68.1),
    "PRY": ("Paraguay", "South America", -25.3, -57.6),
    "URY": ("Uruguay", "South America", -34.9, -56.2),
    "GTM": ("Guatemala", "Latin America", 14.6, -90.5),
    "CUB": ("Cuba", "Latin America", 23.1, -82.4),
    "DOM": ("Rep. Dominicana", "Latin America", 18.5, -69.9),
    "CRI": ("Costa Rica", "Latin America", 9.9, -84.1),
    "PAN": ("Panamá", "Latin America", 9.0, -79.5),
    "HND": ("Honduras", "Latin America", 14.1, -87.2),
    "SLV": ("El Salvador", "Latin America", 13.7, -89.2),
    "NIC": ("Nicaragua", "Latin America", 12.1, -86.3),
    "JAM": ("Jamaica", "Latin America", 18.0, -76.8),
    "KAZ": ("Kazajistán", "Central Asia", 51.2, 71.4),
    "UZB": ("Uzbekistán", "Central Asia", 41.3, 69.3),
    "AZE": ("Azerbaiyán", "Central Asia", 40.4, 49.9),
    "GEO": ("Georgia", "Central Asia", 41.7, 44.8),
    "ARM": ("Armenia", "Central Asia", 40.2, 44.5),
    "LKA": ("Sri Lanka", "South Asia", 6.9, 79.9),
    "NPL": ("Nepal", "South Asia", 27.7, 85.3),
    "MMR": ("Myanmar", "Southeast Asia", 16.9, 96.2),
    "KHM": ("Camboya", "Southeast Asia", 11.6, 104.9),
    "HKG": ("Hong Kong", "East Asia", 22.3, 114.2),
    "TWN": ("Taiwán", "East Asia", 25.0, 121.5),
    "MNG": ("Mongolia", "East Asia", 47.9, 106.9),
    "FJI": ("Fiyi", "Oceania", -18.1, 178.4),
    "PNG": ("Papúa Nueva Guinea", "Oceania", -9.4, 147.2),
    "SRB": ("Serbia", "Europe", 44.8, 20.5),
    "HRV": ("Croacia", "Europe", 45.8, 16.0),
    "BGR": ("Bulgaria", "Europe", 42.7, 23.3),
    "SVK": ("Eslovaquia", "Europe", 48.1, 17.1),
    "SVN": ("Eslovenia", "Europe", 46.1, 14.5),
    "LTU": ("Lituania", "Europe", 54.7, 25.3),
    "LVA": ("Letonia", "Europe", 56.9, 24.1),
    "EST": ("Estonia", "Europe", 59.4, 24.7),
    "BLR": ("Bielorrusia", "Europe", 53.9, 27.6),
    "MDA": ("Moldavia", "Europe", 47.0, 28.9),
    "ALB": ("Albania", "Europe", 41.3, 19.8),
    "MKD": ("Macedonia del Norte", "Europe", 42.0, 21.4),
    "BIH": ("Bosnia y Herzegovina", "Europe", 43.9, 17.7),
    "LUX": ("Luxemburgo", "Europe", 49.6, 6.1),
    "ISL": ("Islandia", "Europe", 64.1, -21.9),
    "IRL": ("Irlanda", "Europe", 53.3, -6.2),
    "CYP": ("Chipre", "Europe", 35.2, 33.4),
    "MLT": ("Malta", "Europe", 35.9, 14.5),
    "JOR": ("Jordania", "Middle East", 31.9, 35.9),
    "LBN": ("Líbano", "Middle East", 33.9, 35.5),
    "SYR": ("Siria", "Middle East", 33.5, 36.3),
    "YEM": ("Yemen", "Middle East", 15.4, 44.2),
    "OMN": ("Omán", "Middle East", 23.6, 58.6),
    "BHR": ("Baréin", "Middle East", 26.2, 50.6),
    "TKM": ("Turkmenistán", "Central Asia", 37.9, 58.4),
    "KGZ": ("Kirguistán", "Central Asia", 42.9, 74.6),
    "TJK": ("Tayikistán", "Central Asia", 38.6, 68.8),
    "AFG": ("Afganistán", "South Asia", 34.5, 69.2),
    "MDG": ("Madagascar", "Africa", -18.9, 47.5),
    "MLI": ("Malí", "Africa", 12.6, -8.0),
    "BFA": ("Burkina Faso", "Africa", 12.4, -1.5),
    "NER": ("Níger", "Africa", 13.5, 2.1),
    "SEN": ("Senegal", "Africa", 14.7, -17.4),
    "GIN": ("Guinea", "Africa", 9.5, -13.7),
    "BEN": ("Benín", "Africa", 6.4, 2.4),
    "TGO": ("Togo", "Africa", 6.1, 1.2),
    "ZWE": ("Zimbabue", "Africa", -17.8, 31.1),
    "BWA": ("Botsuana", "Africa", -24.7, 25.9),
    "NAM": ("Namibia", "Africa", -22.6, 17.1),
    "MWI": ("Malaui", "Africa", -13.9, 33.8),
    "UGA": ("Uganda", "Africa", 0.3, 32.6),
    "RWA": ("Ruanda", "Africa", -1.9, 29.9),
    "SOM": ("Somalia", "Africa", 2.0, 45.3),
    "SSD": ("Sudán del Sur", "Africa", 4.9, 31.6),
    "CAF": ("Rep. Centroafricana", "Africa", 4.4, 18.6),
    "TCD": ("Chad", "Africa", 12.1, 15.0),
    "MRT": ("Mauritania", "Africa", 18.1, -15.9),
}

CONTINENT_REGION = {
    "AF": "Africa",
    "AN": "Antarctica",
    "AS": "Asia",
    "EU": "Europe",
    "NA": "North America",
    "OC": "Oceania",
    "SA": "South America",
}

countries = []
for c in pycountry.countries:
    iso3 = c.alpha_3
    iso2 = c.alpha_2
    name = c.name
    if iso3 in MANUAL:
        name_es, region, lat, lon = MANUAL[iso3]
    else:
        name_es = name  # fallback: English name
        region = "Other"
        lat = 0.0
        lon = 0.0
    countries.append({
        "iso3": iso3,
        "iso2": iso2,
        "name": name,
        "name_es": name_es,
        "region": region,
        "lat": lat,
        "lon": lon,
    })

countries.sort(key=lambda x: x["iso3"])

import pathlib
out = pathlib.Path("data-pipeline/countries.json")
out.write_text(json.dumps(countries, ensure_ascii=False, indent=2))
print(f"Written {len(countries)} countries to {out}")
```

- [ ] **Step 2: Run bootstrap script**

```bash
cd /path/to/project
python data-pipeline/scripts/bootstrap_countries.py
```

Expected: `Written 249 countries to data-pipeline/countries.json`

- [ ] **Step 3: Verify structure**

```bash
python -c "import json; c=json.load(open('data-pipeline/countries.json')); print(c[0]); print(len(c))"
```

Expected: a dict with keys `iso3, iso2, name, name_es, region, lat, lon` and count ~249.

- [ ] **Step 4: Commit (not the bootstrap script)**

```bash
git add data-pipeline/countries.json
git commit -m "data: add static countries.json with ~249 countries"
```

---

## Task 3: `imf_iso_map.py` — IMF Code → ISO3

**Files:**
- Create: `data-pipeline/fetchers/__init__.py`
- Create: `data-pipeline/fetchers/imf_iso_map.py`
- Create: `data-pipeline/tests/__init__.py`
- Create: `data-pipeline/tests/test_imf_iso_map.py`

- [ ] **Step 1: Create `__init__.py` files**

```bash
touch data-pipeline/fetchers/__init__.py data-pipeline/tests/__init__.py
```

- [ ] **Step 2: Write the test first**

Create `data-pipeline/tests/test_imf_iso_map.py`:

```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fetchers.imf_iso_map import IMF_TO_ISO3, resolve_imf

def test_known_mappings():
    assert IMF_TO_ISO3["US"] == "USA"
    assert IMF_TO_ISO3["GB"] == "GBR"
    assert IMF_TO_ISO3["DE"] == "DEU"
    assert IMF_TO_ISO3["JP"] == "JPN"
    assert IMF_TO_ISO3["CN"] == "CHN"
    assert IMF_TO_ISO3["FR"] == "FRA"
    assert IMF_TO_ISO3["CA"] == "CAN"
    assert IMF_TO_ISO3["AU"] == "AUS"
    assert IMF_TO_ISO3["BR"] == "BRA"
    assert IMF_TO_ISO3["IN"] == "IND"

def test_aggregate_codes_not_present():
    """Aggregates like W00 (world) are NOT in the map — they get dropped."""
    assert "W00" not in IMF_TO_ISO3
    assert "1C_199" not in IMF_TO_ISO3

def test_resolve_imf_returns_iso3():
    assert resolve_imf("US") == "USA"
    assert resolve_imf("GB") == "GBR"

def test_resolve_imf_returns_none_for_unknown():
    assert resolve_imf("W00") is None
    assert resolve_imf("XYZ_UNKNOWN") is None
    assert resolve_imf("") is None
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd data-pipeline && python -m pytest tests/test_imf_iso_map.py -v
```

Expected: `ImportError` or `ModuleNotFoundError` — `imf_iso_map` does not exist yet.

- [ ] **Step 4: Implement `imf_iso_map.py`**

Create `data-pipeline/fetchers/imf_iso_map.py`:

```python
"""
Maps IMF DOTS area codes to ISO3.

The IMF uses its own area codes. Most overlap with ISO 3166-1 alpha-2,
but some are non-standard (aggregates, territories). Non-resolvable codes
are simply absent from this dict — callers should drop those rows.

Source: http://dataservices.imf.org/REST/SDMX_JSON.svc/CodeList/CL_AREA_DOT
"""
import pycountry

def _build_map() -> dict[str, str]:
    """Auto-build ISO2 → ISO3 map from pycountry, then add IMF-specific overrides."""
    m: dict[str, str] = {}
    for c in pycountry.countries:
        m[c.alpha_2] = c.alpha_3

    # IMF uses some non-standard codes not in ISO 3166-1
    # Kosovo: IMF uses "XK" (same as EU/WB convention)
    m["XK"] = "XKX"  # Kosovo — not an official ISO3, use XKX (common convention)
    # Serbia and Montenegro legacy code (used in pre-2006 historical data)
    # Drop it — no ISO3 equivalent; rows with this code will be discarded
    # Taiwan: IMF uses "TW"
    # pycountry includes TWN, alpha_2="TW" — already handled above

    return m


IMF_TO_ISO3: dict[str, str] = _build_map()


def resolve_imf(imf_code: str) -> str | None:
    """Return ISO3 for an IMF area code, or None if it cannot be resolved."""
    if not imf_code:
        return None
    return IMF_TO_ISO3.get(imf_code)
```

- [ ] **Step 5: Run test to verify it passes**

```bash
cd data-pipeline && python -m pytest tests/test_imf_iso_map.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 6: Commit**

```bash
git add data-pipeline/fetchers/__init__.py data-pipeline/fetchers/imf_iso_map.py \
        data-pipeline/tests/__init__.py data-pipeline/tests/test_imf_iso_map.py
git commit -m "feat: add IMF ISO map and tests"
```

---

## Task 4: Normalizer Tests (`test_normalizers.py`)

These tests cover the two utility functions used across the pipeline: `iso2_to_flag` (in `build.py`) and the remittance interpolation (in `fetch_remittances.py`). They are written before those implementations so the implementations are verified by TDD.

**Files:**
- Create: `data-pipeline/tests/test_normalizers.py`

- [ ] **Step 1: Write tests**

Create `data-pipeline/tests/test_normalizers.py`:

```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
import pytest


class TestIso2ToFlag:
    """Tests for iso2_to_flag — imported from build.py once it exists."""

    def test_us_flag(self):
        from build import iso2_to_flag
        assert iso2_to_flag("US") == "🇺🇸"

    def test_de_flag(self):
        from build import iso2_to_flag
        assert iso2_to_flag("DE") == "🇩🇪"

    def test_br_flag(self):
        from build import iso2_to_flag
        assert iso2_to_flag("BR") == "🇧🇷"

    def test_lowercase(self):
        from build import iso2_to_flag
        assert iso2_to_flag("us") == "🇺🇸"


class TestRemittanceInterpolation:
    """Tests for the interpolation/extrapolation in fetch_remittances."""

    def test_interpolate_between_snapshots(self):
        from fetchers.fetch_remittances import interpolate_years
        # snapshots at year 10 (value=100) and year 20 (value=200)
        result = interpolate_years({10: 100.0, 20: 200.0}, start=10, end=20)
        assert result[10] == pytest.approx(100.0)
        assert result[15] == pytest.approx(150.0)
        assert result[20] == pytest.approx(200.0)

    def test_extrapolate_flat_forward(self):
        from fetchers.fetch_remittances import extrapolate_flat
        result = extrapolate_flat(base_value=500.0, base_year=2021, target_years=[2022, 2023])
        assert result[2022] == pytest.approx(500.0)
        assert result[2023] == pytest.approx(500.0)

    def test_extrapolate_backward_decay(self):
        from fetchers.fetch_remittances import extrapolate_backward
        # base 2010 = 100, rate = -0.02/year
        result = extrapolate_backward(base_value=100.0, base_year=2010,
                                      target_years=range(2008, 2011), rate=-0.02)
        # 2010 -> 100, 2009 -> 100 * 1.02 ≈ 102, 2008 -> 100 * 1.02^2 ≈ 104.04
        assert result[2010] == pytest.approx(100.0)
        assert result[2009] == pytest.approx(102.0, rel=1e-3)
        assert result[2008] == pytest.approx(104.04, rel=1e-3)


class TestFetchTradeSchema:
    """fetch_trade() output has correct columns and dtypes (offline)."""

    FLOW_COLS = ["flow_id", "source_country", "target_country", "year", "value_usd", "flow_type"]

    def _make_sdmx_response(self, reporter_iso2: str) -> dict:
        """Minimal SDMX-JSON response fixture for one reporter, one partner, two years."""
        return {
            "CompactData": {
                "DataSet": {
                    "Series": [
                        {
                            "@INDICATOR": "TXG_FOB_USD",
                            "@COUNTERPART_AREA": "DE",
                            "Obs": [
                                {"@TIME_PERIOD": "2020", "@OBS_VALUE": "1000.5"},
                                {"@TIME_PERIOD": "2021", "@OBS_VALUE": "1200.0"},
                            ],
                        }
                    ]
                }
            }
        }

    def test_fetch_trade_returns_correct_schema(self):
        from fetchers.fetch_trade import fetch_trade
        from unittest.mock import MagicMock
        import json

        mock_session = MagicMock()
        mock_session.get.return_value.json.return_value = self._make_sdmx_response("US")

        df = fetch_trade(reporters=["US"], session=mock_session)
        for col in self.FLOW_COLS:
            assert col in df.columns, f"Missing column: {col}"
        assert pd.api.types.is_integer_dtype(df["year"])
        assert pd.api.types.is_float_dtype(df["value_usd"])
        assert df["flow_type"].iloc[0] == "TRADE_EXPORT"

    def test_fetch_trade_drops_unresolvable_partner(self):
        from fetchers.fetch_trade import fetch_trade
        from unittest.mock import MagicMock

        mock_session = MagicMock()
        # Partner "W00" is an IMF aggregate — not resolvable to ISO3
        mock_session.get.return_value.json.return_value = {
            "CompactData": {
                "DataSet": {
                    "Series": [
                        {
                            "@INDICATOR": "TXG_FOB_USD",
                            "@COUNTERPART_AREA": "W00",
                            "Obs": [{"@TIME_PERIOD": "2020", "@OBS_VALUE": "9999"}],
                        }
                    ]
                }
            }
        }
        df = fetch_trade(reporters=["US"], session=mock_session)
        assert len(df) == 0


class TestFetchFDISchema:
    """fetch_fdi() output has correct columns and dtypes (offline)."""

    FLOW_COLS = ["flow_id", "source_country", "target_country", "year", "value_usd", "flow_type"]

    def _make_oecd_response(self) -> dict:
        """Minimal OECD SDMX-JSON response fixture."""
        return {
            "dataSets": [{
                "observations": {
                    "0:0:1:0:0": [1500.0, 0]
                }
            }],
            "structure": {
                "dimensions": {
                    "observation": [
                        {"id": "FLOW_TYPE", "values": [{"id": "INFLOWS"}, {"id": "OUTFLOWS"}]},
                        {"id": "REPORTING_COUNTRY", "values": [{"id": "US"}]},
                        {"id": "PARTNER_COUNTRY", "values": [{"id": "_T"}, {"id": "DE"}]},
                        {"id": "SECTOR", "values": [{"id": "TOTAL"}]},
                        {"id": "TIME_PERIOD", "values": [{"id": "2020"}]},
                    ]
                }
            }
        }

    def test_fetch_fdi_returns_correct_schema(self):
        from fetchers.fetch_fdi import fetch_fdi
        from unittest.mock import MagicMock

        mock_session = MagicMock()
        mock_session.get.return_value.json.return_value = self._make_oecd_response()

        df = fetch_fdi(reporters=["US"], session=mock_session)
        for col in self.FLOW_COLS:
            assert col in df.columns, f"Missing column: {col}"
        if len(df) > 0:
            assert pd.api.types.is_integer_dtype(df["year"])
            assert pd.api.types.is_float_dtype(df["value_usd"])
            assert all(df["flow_type"] == "FDI")
```

- [ ] **Step 2: Run to confirm failures**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py -v
```

Expected: `ImportError` for `build.iso2_to_flag`, `fetch_remittances.*`, `fetch_trade.*`, and `fetch_fdi.*` — those modules don't exist yet. All schema and fetcher tests will fail with ImportError.

- [ ] **Step 3: Commit the test file**

```bash
git add data-pipeline/tests/test_normalizers.py
git commit -m "test: add normalizer test stubs"
```

---

## Task 5: `fetch_trade.py` — IMF DOTS Trade Fetcher

**Files:**
- Create: `data-pipeline/fetchers/fetch_trade.py`

The fetcher requests bilateral trade data from the IMF DOTS API for each reporter country. It caches raw JSON per country for 7 days and returns a flat DataFrame.

- [ ] **Step 1: Confirm schema tests in `test_normalizers.py` fail for fetch_trade**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py::TestFetchTradeSchema -v
```

Expected: `ImportError` or `ModuleNotFoundError` — `fetch_trade` does not exist yet.

- [ ] **Step 2: Implement `fetch_trade.py`**

```python
"""
Fetches bilateral trade data from IMF DOTS SDMX-JSON API.
Produces TRADE_EXPORT and TRADE_IMPORT rows.
"""
import json
import logging
import os
import time
from pathlib import Path
from typing import Optional

import pandas as pd
import requests

from fetchers.imf_iso_map import resolve_imf

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent.parent / "cache" / "trade"
BASE_URL = "http://dataservices.imf.org/REST/SDMX_JSON.svc/CompactData/DOT"
CACHE_TTL_SECONDS = 7 * 24 * 3600  # 7 days

# IMF indicator codes
INDICATOR_MAP = {
    "TXG_FOB_USD": "TRADE_EXPORT",
    "TMG_CIF_USD": "TRADE_IMPORT",
}


def _cache_path(reporter_iso2: str) -> Path:
    return CACHE_DIR / f"{reporter_iso2}.json"


def _is_cache_fresh(path: Path) -> bool:
    if not path.exists():
        return False
    return (time.time() - path.stat().st_mtime) < CACHE_TTL_SECONDS


def _fetch_reporter(reporter_iso2: str, session: requests.Session) -> dict:
    """Fetch all partners for one reporter. Returns raw SDMX-JSON response."""
    path = _cache_path(reporter_iso2)
    if _is_cache_fresh(path):
        logger.debug(f"Cache hit: {path}")
        return json.loads(path.read_text())

    # Request all partners, all years 1990-2023, both indicators
    indicators = "+".join(INDICATOR_MAP.keys())
    url = f"{BASE_URL}/{indicators}.{reporter_iso2}.ALL.A/?startPeriod=1990&endPeriod=2023"
    logger.debug(f"Fetching {url}")
    resp = session.get(url, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return data


def _parse_sdmx(raw: dict, reporter_iso3: str) -> list[dict]:
    """Parse SDMX-JSON response into flow rows."""
    rows = []
    try:
        series_list = (
            raw["CompactData"]["DataSet"].get("Series", [])
        )
    except (KeyError, TypeError):
        return rows

    if isinstance(series_list, dict):
        series_list = [series_list]

    for series in series_list:
        indicator = series.get("@INDICATOR", "")
        flow_type = INDICATOR_MAP.get(indicator)
        if not flow_type:
            continue
        partner_code = series.get("@COUNTERPART_AREA", "")
        partner_iso3 = resolve_imf(partner_code)
        if not partner_iso3:
            logger.debug(f"Dropping unresolvable partner code: {partner_code}")
            continue

        obs_list = series.get("Obs", [])
        if isinstance(obs_list, dict):
            obs_list = [obs_list]

        for i, obs in enumerate(obs_list):
            year_str = obs.get("@TIME_PERIOD", "")
            value_str = obs.get("@OBS_VALUE", "")
            try:
                year = int(year_str)
                value = float(value_str)
            except (ValueError, TypeError):
                continue
            rows.append({
                "source_country": reporter_iso3,
                "target_country": partner_iso3,
                "year": year,
                "value_usd": value,
                "flow_type": flow_type,
            })
    return rows


def fetch_trade(
    reporters: Optional[list[str]] = None,
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """
    Fetch bilateral trade flows for all reporter countries.

    Args:
        reporters: list of IMF alpha-2 codes (defaults to all ~185 countries).
        session: optional requests.Session (used by tests to inject a mock).

    Returns:
        DataFrame with columns: flow_id, source_country, target_country,
        year, value_usd, flow_type
    """
    if session is None:
        session = requests.Session()

    if reporters is None:
        import pycountry
        reporters = [c.alpha_2 for c in pycountry.countries]

    all_rows = []
    for alpha2 in reporters:
        reporter_iso3 = resolve_imf(alpha2)
        if not reporter_iso3:
            logger.debug(f"Trade: dropping unresolvable reporter code: {alpha2}")
            continue
        try:
            raw = _fetch_reporter(alpha2, session)
            rows = _parse_sdmx(raw, reporter_iso3)
            all_rows.extend(rows)
            logger.info(f"Trade: {alpha2} → {len(rows)} rows")
        except Exception as e:
            logger.error(f"Trade fetch failed for {alpha2}: {e}")

    if not all_rows:
        return pd.DataFrame(columns=["flow_id", "source_country", "target_country",
                                     "year", "value_usd", "flow_type"])

    df = pd.DataFrame(all_rows)
    df["year"] = df["year"].astype(int)
    df["value_usd"] = df["value_usd"].astype(float)
    df.insert(0, "flow_id", [f"trade_{i}" for i in range(len(df))])
    return df
```

- [ ] **Step 3: Run trade schema tests**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py::TestFetchTradeSchema -v
```

Expected: both tests PASS.

- [ ] **Step 4: Commit**

```bash
git add data-pipeline/fetchers/fetch_trade.py
git commit -m "feat: add IMF DOTS trade fetcher"
```

---

## Task 6: `fetch_fdi.py` — OECD FDI Fetcher

**Files:**
- Create: `data-pipeline/fetchers/fetch_fdi.py`

Fetches bilateral FDI flows from OECD SDMX-JSON. ~36 OECD reporter countries.

- [ ] **Step 1: Confirm FDI schema test fails**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py::TestFetchFDISchema -v
```

Expected: `ImportError` — `fetch_fdi` does not exist yet.

- [ ] **Step 2: Implement `fetch_fdi.py`**

```python
"""
Fetches bilateral FDI flow data from OECD SDMX-JSON API.
Produces FDI rows.
"""
import json
import logging
import time
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
import pycountry

from fetchers.imf_iso_map import resolve_imf

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent.parent / "cache" / "fdi"
BASE_URL = "https://stats.oecd.org/SDMX-JSON/data/FDI_FLOW_PARTNER"
CACHE_TTL_SECONDS = 7 * 24 * 3600

# OECD member countries (ISO2) — reporters with available FDI data
OECD_REPORTERS = [
    "AU", "AT", "BE", "CA", "CL", "CO", "CZ", "DK", "EE", "FI",
    "FR", "DE", "GR", "HU", "IS", "IE", "IL", "IT", "JP", "KR",
    "LV", "LT", "LU", "MX", "NL", "NZ", "NO", "PL", "PT", "SK",
    "SI", "ES", "SE", "CH", "TR", "GB", "US",
]


def _iso2_to_iso3(iso2: str) -> Optional[str]:
    try:
        return pycountry.countries.get(alpha_2=iso2).alpha_3
    except AttributeError:
        return None


def _cache_path(iso2: str) -> Path:
    return CACHE_DIR / f"{iso2}.json"


def _is_cache_fresh(path: Path) -> bool:
    if not path.exists():
        return False
    return (time.time() - path.stat().st_mtime) < CACHE_TTL_SECONDS


def _fetch_reporter(iso2: str, session: requests.Session) -> dict:
    path = _cache_path(iso2)
    if _is_cache_fresh(path):
        return json.loads(path.read_text())
    # OECD SDMX-JSON: FDI_FLOW_PARTNER/INFLOWS+OUTFLOWS.reporter.ALL.TOTAL.A
    url = (
        f"{BASE_URL}/INFLOWS+OUTFLOWS.{iso2}.ALL.TOTAL.A"
        f"?startTime=1990&endTime=2023&dimensionAtObservation=allDimensions"
    )
    logger.debug(f"Fetching {url}")
    resp = session.get(url, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return data


def _parse_oecd(raw: dict, reporter_iso3: str) -> list[dict]:
    """Parse OECD SDMX-JSON response into FDI rows."""
    rows = []
    try:
        # OECD SDMX-JSON uses "dataSets" structure
        datasets = raw.get("dataSets", [])
        if not datasets:
            return rows
        data_values = datasets[0].get("observations", {})
        structure = raw.get("structure", {})
        dims = structure.get("dimensions", {}).get("observation", [])
    except (KeyError, TypeError, IndexError):
        return rows

    # Build dimension index maps
    dim_map = {}
    for dim in dims:
        name = dim.get("id", "")
        values = {str(i): v.get("id", "") for i, v in enumerate(dim.get("values", []))}
        dim_map[name] = values

    for key_str, obs in data_values.items():
        try:
            indices = key_str.split(":")
            # Dimensions: FLOW_TYPE, REPORTING_COUNTRY, PARTNER_COUNTRY, SECTOR, TIME_PERIOD
            flow_dir = dim_map.get("FLOW_TYPE", {}).get(indices[0], "")
            partner_code = dim_map.get("PARTNER_COUNTRY", {}).get(indices[2], "")
            year_str = dim_map.get("TIME_PERIOD", {}).get(indices[4], "")
            value = float(obs[0]) if obs[0] is not None else None
        except (IndexError, TypeError, ValueError):
            continue

        if value is None:
            continue

        partner_iso3 = _iso2_to_iso3(partner_code) or resolve_imf(partner_code)
        if not partner_iso3:
            logger.debug(f"FDI: dropping unresolvable partner: {partner_code}")
            continue

        try:
            year = int(year_str)
        except ValueError:
            continue

        # INFLOWS = money flowing INTO reporter FROM partner (source=partner, target=reporter)
        # OUTFLOWS = money flowing OUT OF reporter TO partner (source=reporter, target=partner)
        if flow_dir == "INFLOWS":
            src, tgt = partner_iso3, reporter_iso3
        else:
            src, tgt = reporter_iso3, partner_iso3

        rows.append({
            "source_country": src,
            "target_country": tgt,
            "year": year,
            "value_usd": abs(value),  # take absolute value; negative FDI = disinvestment
            "flow_type": "FDI",
        })
    return rows


def fetch_fdi(
    reporters: Optional[list[str]] = None,
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """
    Fetch bilateral FDI flows for OECD reporter countries.

    Args:
        reporters: list of ISO2 codes (defaults to OECD_REPORTERS).
        session: optional requests.Session for testing.
    """
    if session is None:
        session = requests.Session()
    if reporters is None:
        reporters = OECD_REPORTERS

    all_rows = []
    for iso2 in reporters:
        reporter_iso3 = _iso2_to_iso3(iso2)
        if not reporter_iso3:
            continue
        try:
            raw = _fetch_reporter(iso2, session)
            rows = _parse_oecd(raw, reporter_iso3)
            all_rows.extend(rows)
            logger.info(f"FDI: {iso2} → {len(rows)} rows")
        except Exception as e:
            logger.error(f"FDI fetch failed for {iso2}: {e}")

    if not all_rows:
        return pd.DataFrame(columns=["flow_id", "source_country", "target_country",
                                     "year", "value_usd", "flow_type"])

    df = pd.DataFrame(all_rows)
    df["year"] = df["year"].astype(int)
    df["value_usd"] = df["value_usd"].astype(float)
    df.insert(0, "flow_id", [f"fdi_{i}" for i in range(len(df))])
    return df
```

- [ ] **Step 3: Run FDI schema tests**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py::TestFetchFDISchema -v
```

Expected: tests PASS.

- [ ] **Step 4: Commit**

```bash
git add data-pipeline/fetchers/fetch_fdi.py
git commit -m "feat: add OECD FDI fetcher"
```

---

## Task 7: `fetch_remittances.py` — World Bank KNOMAD

**Files:**
- Create: `data-pipeline/fetchers/fetch_remittances.py`

Downloads 3 Excel files (2010, 2017, 2021), parses bilateral sender→receiver matrices, then interpolates/extrapolates to cover 1990–2023.

- [ ] **Step 1: Implement helper functions first (so normalizer tests can pass)**

Create `data-pipeline/fetchers/fetch_remittances.py`:

```python
"""
Fetches bilateral remittance data from World Bank KNOMAD Excel matrices.
Snapshots: 2010, 2017, 2021. Other years are interpolated/extrapolated.
"""
import io
import json
import logging
import time
from pathlib import Path
from typing import Optional

import pandas as pd
import requests

from fetchers.imf_iso_map import resolve_imf

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent.parent / "cache" / "remittances"
CACHE_TTL_SECONDS = 7 * 24 * 3600

# World Bank KNOMAD bilateral remittance matrix URLs
SNAPSHOT_URLS = {
    2010: "https://www.knomad.org/sites/default/files/2017-09/bilateralremittancematrix2010Oct2017.xlsx",
    2017: "https://www.knomad.org/sites/default/files/2023-10/bilateral_remittancematrix2017_nov2023.xlsx",
    2021: "https://www.knomad.org/sites/default/files/2023-10/bilateral_remittancematrix2021_nov2023.xlsx",
}

BACKWARD_RATE = -0.02  # −2% per year going backward from 2010
YEARS = list(range(1990, 2024))
SNAPSHOT_YEARS = sorted(SNAPSHOT_URLS.keys())  # [2010, 2017, 2021]


# ---------------------------------------------------------------------------
# Pure helper functions (tested by test_normalizers.py)
# ---------------------------------------------------------------------------

def interpolate_years(
    snapshots: dict[int, float], start: int, end: int
) -> dict[int, float]:
    """
    Linearly interpolate values between two snapshot years (inclusive).

    Args:
        snapshots: {year: value} — must contain `start` and `end`.
        start: first year
        end: last year

    Returns:
        {year: interpolated_value} for all years in [start, end]
    """
    v_start = snapshots[start]
    v_end = snapshots[end]
    result = {}
    for y in range(start, end + 1):
        t = (y - start) / (end - start)
        result[y] = v_start + t * (v_end - v_start)
    return result


def extrapolate_flat(
    base_value: float, base_year: int, target_years: list[int]
) -> dict[int, float]:
    """Return flat projection: all target years = base_value."""
    return {y: base_value for y in target_years}


def extrapolate_backward(
    base_value: float, base_year: int, target_years, rate: float = BACKWARD_RATE
) -> dict[int, float]:
    """
    Extrapolate backward from base_year. Each step back multiplies by (1 - rate).
    rate is negative (decay going forward = growth going backward).

    For rate = -0.02: each year *before* base_year is base_value * (1.02)^n
    """
    result = {}
    for y in target_years:
        n = base_year - y  # positive number of years before base_year
        result[y] = base_value * ((1 - rate) ** n)
    return result


def _build_year_values(
    pair_snapshots: dict[int, float]
) -> dict[int, float]:
    """
    Given snapshot values for 2010, 2017, 2021, build a full 1990–2023 series.
    """
    values: dict[int, float] = {}

    # Interpolate between snapshots
    values.update(interpolate_years(pair_snapshots, 2010, 2017))
    values.update(interpolate_years(pair_snapshots, 2017, 2021))

    # Extrapolate forward 2022–2023 flat from 2021
    v2021 = pair_snapshots[2021]
    values.update(extrapolate_flat(v2021, 2021, [2022, 2023]))

    # Extrapolate backward 1990–2009 from 2010
    v2010 = pair_snapshots[2010]
    values.update(extrapolate_backward(v2010, 2010, range(1990, 2010)))

    return values


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------

def _cache_path(year: int) -> Path:
    return CACHE_DIR / f"remittances_{year}.xlsx"


def _is_cache_fresh(path: Path) -> bool:
    if not path.exists():
        return False
    return (time.time() - path.stat().st_mtime) < CACHE_TTL_SECONDS


def _load_excel(year: int, session: requests.Session) -> pd.DataFrame:
    """Load one snapshot Excel file, returning a sender×receiver matrix."""
    path = _cache_path(year)
    if not _is_cache_fresh(path):
        url = SNAPSHOT_URLS[year]
        logger.debug(f"Downloading {url}")
        resp = session.get(url, timeout=120)
        resp.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(resp.content)

    # The KNOMAD format: first row = header, first column = sending country,
    # remaining columns = receiving countries. Values in millions USD.
    df = pd.read_excel(path, index_col=0, header=0)
    return df


def _matrix_to_pairs(df: pd.DataFrame, year: int) -> dict[tuple[str, str], float]:
    """
    Convert a matrix DataFrame to {(sender_iso3, receiver_iso3): value_usd}.
    Rows whose country name cannot be mapped to ISO3 are dropped.
    """
    import pycountry

    def name_to_iso3(name: str) -> Optional[str]:
        name = str(name).strip()
        # pycountry fuzzy search
        try:
            results = pycountry.countries.search_fuzzy(name)
            if results:
                return results[0].alpha_3
        except LookupError:
            pass
        return None

    pairs: dict[tuple[str, str], float] = {}
    for sender_name, row in df.iterrows():
        sender_iso3 = name_to_iso3(str(sender_name))
        if not sender_iso3:
            logger.debug(f"Remittances: dropping sender: {sender_name}")
            continue
        for receiver_name, value in row.items():
            try:
                v = float(value)
            except (ValueError, TypeError):
                continue
            if pd.isna(v) or v <= 0:
                continue
            receiver_iso3 = name_to_iso3(str(receiver_name))
            if not receiver_iso3:
                logger.debug(f"Remittances: dropping receiver: {receiver_name}")
                continue
            pairs[(sender_iso3, receiver_iso3)] = v
    return pairs


def fetch_remittances(
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """
    Fetch and interpolate bilateral remittance flows (1990–2023).

    Snapshot years 2010, 2017, 2021 are directly observed.
    All other years are modeled (see module docstring).
    """
    if session is None:
        session = requests.Session()

    # Load all three snapshots
    snapshot_matrices: dict[int, dict[tuple[str, str], float]] = {}
    for year in SNAPSHOT_YEARS:
        try:
            df = _load_excel(year, session)
            snapshot_matrices[year] = _matrix_to_pairs(df, year)
            logger.info(f"Remittances: {year} snapshot → {len(snapshot_matrices[year])} pairs")
        except Exception as e:
            logger.error(f"Remittances: failed to load {year} snapshot: {e}")
            raise

    # Find all country pairs present in ALL three snapshots
    pair_sets = [set(m.keys()) for m in snapshot_matrices.values()]
    common_pairs = pair_sets[0].intersection(*pair_sets[1:])
    logger.info(f"Remittances: {len(common_pairs)} common pairs across all snapshots")

    rows = []
    for i, (sender, receiver) in enumerate(common_pairs):
        pair_snapshots = {y: snapshot_matrices[y][(sender, receiver)] for y in SNAPSHOT_YEARS}
        year_values = _build_year_values(pair_snapshots)
        for year, value in year_values.items():
            rows.append({
                "source_country": sender,
                "target_country": receiver,
                "year": year,
                "value_usd": round(value, 2),
                "flow_type": "REMITTANCES",
            })

    if not rows:
        return pd.DataFrame(columns=["flow_id", "source_country", "target_country",
                                     "year", "value_usd", "flow_type"])

    df = pd.DataFrame(rows)
    df["year"] = df["year"].astype(int)
    df["value_usd"] = df["value_usd"].astype(float)
    df.insert(0, "flow_id", [f"rem_{i}" for i in range(len(df))])
    return df
```

- [ ] **Step 2: Run normalizer tests — they should now pass**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py -v
```

Expected: All tests in `TestRemittanceInterpolation` PASS. `TestIso2ToFlag` still fails (needs `build.py`).

- [ ] **Step 3: Verify import**

```bash
cd data-pipeline && python -c "from fetchers.fetch_remittances import fetch_remittances; print('ok')"
```

Expected: `ok`

- [ ] **Step 4: Commit**

```bash
git add data-pipeline/fetchers/fetch_remittances.py
git commit -m "feat: add KNOMAD remittances fetcher with interpolation"
```

---

## Task 8: Refactor `generate_synthetic.py`

**Files:**
- Modify: `data-pipeline/generate_synthetic.py`

Remove FDI/TRADE/REMITTANCES corridors. Expose `generate_debt_rows() -> pd.DataFrame`. Keep `__main__` block for standalone dev use.

- [ ] **Step 1: Write test for `generate_debt_rows`**

Add to `data-pipeline/tests/test_normalizers.py` (append at the end):

```python
class TestGenerateDebtRows:
    """generate_debt_rows() returns correct schema with only DEBT flow_type."""

    def test_returns_dataframe(self):
        from generate_synthetic import generate_debt_rows
        df = generate_debt_rows()
        import pandas as pd
        assert isinstance(df, pd.DataFrame)

    def test_only_debt_rows(self):
        from generate_synthetic import generate_debt_rows
        df = generate_debt_rows()
        assert (df["flow_type"] == "DEBT").all()

    def test_year_range_1990_2023(self):
        from generate_synthetic import generate_debt_rows
        df = generate_debt_rows()
        assert df["year"].min() == 1990
        assert df["year"].max() == 2023

    def test_required_columns(self):
        from generate_synthetic import generate_debt_rows
        df = generate_debt_rows()
        for col in ["flow_id", "source_country", "target_country", "year", "value_usd", "flow_type"]:
            assert col in df.columns
```

- [ ] **Step 2: Run tests to confirm failure**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py::TestGenerateDebtRows -v
```

Expected: The existing `generate_synthetic.py` still has `generate_flows()` not `generate_debt_rows()`, so `ImportError` or `AttributeError`.

- [ ] **Step 3: Rewrite `generate_synthetic.py`**

Replace the entire file content:

```python
"""
Generates synthetic DEBT flows.

All other flow types (FDI, TRADE_EXPORT, TRADE_IMPORT, REMITTANCES) are
now sourced from real data APIs via fetchers in fetchers/.

Standalone dev use (no network): python data-pipeline/generate_synthetic.py
Writes flows.parquet with DEBT-only rows to backend/data/processed/.
"""
import numpy as np
import pandas as pd
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "backend" / "data" / "processed"

# Sovereign debt corridors — synthetic only, no public bilateral API
DEBT_CORRIDORS = [
    ("BRA", "USA", 5000), ("ARG", "USA", 3000),
    ("MEX", "USA", 8000), ("TUR", "USA", 2500),
    ("IND", "GBR", 4000), ("IDN", "JPN", 3500),
    ("NGA", "GBR", 1500), ("EGY", "USA", 2000),
    ("COL", "USA", 2500), ("ZAF", "GBR", 2000),
    ("CHL", "USA", 3000), ("POL", "DEU", 4000),
    ("VNM", "JPN", 1500), ("PHL", "USA", 2000),
    ("BGD", "GBR", 1000), ("PAK", "USA", 1800),
    ("KEN", "CHN", 1200), ("ETH", "CHN", 900),
    ("GHA", "GBR", 800), ("CMR", "FRA", 700),
]

_rng = np.random.default_rng(42)


def generate_debt_rows() -> pd.DataFrame:
    """Return synthetic DEBT flows as a DataFrame. No file I/O."""
    rows = []
    for i, (src, tgt, base) in enumerate(DEBT_CORRIDORS):
        for year in range(1990, 2024):
            year_factor = 1 + (year - 1990) * 0.03
            noise = 0.8 + _rng.random() * 0.4
            value = max(10.0, round(base * year_factor * noise, 1))
            rows.append({
                "flow_id": f"debt_{i}_{year}",
                "source_country": src,
                "target_country": tgt,
                "year": year,
                "value_usd": value,
                "flow_type": "DEBT",
            })
    df = pd.DataFrame(rows)
    df["year"] = df["year"].astype(int)
    df["value_usd"] = df["value_usd"].astype(float)
    return df


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = generate_debt_rows()
    df.to_parquet(OUTPUT_DIR / "flows.parquet", index=False)
    print(f"✓ flows.parquet (DEBT only): {len(df)} rows → {OUTPUT_DIR / 'flows.parquet'}")
```

- [ ] **Step 4: Run tests**

```bash
cd data-pipeline && python -m pytest tests/test_normalizers.py::TestGenerateDebtRows -v
```

Expected: all 4 tests PASS.

- [ ] **Step 5: Verify standalone run**

```bash
cd data-pipeline && python generate_synthetic.py
```

Expected: `✓ flows.parquet (DEBT only): 680 rows → ...`

- [ ] **Step 6: Commit**

```bash
git add data-pipeline/generate_synthetic.py data-pipeline/tests/test_normalizers.py
git commit -m "refactor: generate_synthetic produces only DEBT rows, exposes generate_debt_rows()"
```

---

## Task 9: `build.py` Orchestrator + `test_build.py`

**Files:**
- Create: `data-pipeline/build.py`
- Create: `data-pipeline/tests/test_build.py`

- [ ] **Step 1: Write `test_build.py` first**

```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path


FLOW_COLS = ["flow_id", "source_country", "target_country", "year", "value_usd", "flow_type"]


def _make_df(flow_type: str, n: int = 3) -> pd.DataFrame:
    rows = [{
        "flow_id": f"{flow_type.lower()}_{i}",
        "source_country": "USA",
        "target_country": "DEU",
        "year": 2020,
        "value_usd": float(1000 * (i + 1)),
        "flow_type": flow_type,
    } for i in range(n)]
    return pd.DataFrame(rows)


def test_build_produces_correct_schema(tmp_path):
    """All four sources are mocked; output Parquet has correct columns."""
    with patch("build.fetch_trade", return_value=_make_df("TRADE_EXPORT")), \
         patch("build.fetch_fdi", return_value=_make_df("FDI")), \
         patch("build.fetch_remittances", return_value=_make_df("REMITTANCES")), \
         patch("build.generate_debt_rows", return_value=_make_df("DEBT")):

        import build
        flows_path = tmp_path / "flows.parquet"
        countries_path = tmp_path / "countries.parquet"
        build.run(flows_out=flows_path, countries_out=countries_path)

        df = pd.read_parquet(flows_path)
        for col in FLOW_COLS:
            assert col in df.columns, f"Missing column: {col}"
        assert len(df) == 12  # 3 rows * 4 sources
        # flow_ids must be unique
        assert df["flow_id"].nunique() == 12


def test_build_partial_degradation(tmp_path):
    """One fetcher raising still writes Parquet with remaining data."""
    def bad_fetcher(*args, **kwargs):
        raise RuntimeError("Network error")

    with patch("build.fetch_trade", side_effect=bad_fetcher), \
         patch("build.fetch_fdi", return_value=_make_df("FDI")), \
         patch("build.fetch_remittances", return_value=_make_df("REMITTANCES")), \
         patch("build.generate_debt_rows", return_value=_make_df("DEBT")):

        import build
        flows_path = tmp_path / "flows.parquet"
        countries_path = tmp_path / "countries.parquet"
        build.run(flows_out=flows_path, countries_out=countries_path)

        df = pd.read_parquet(flows_path)
        assert len(df) == 9  # 3 sources * 3 rows each (trade failed)
        assert "TRADE_EXPORT" not in df["flow_type"].values


def test_build_countries_has_flag_emoji(tmp_path):
    """countries.parquet includes flag_emoji computed from iso2."""
    with patch("build.fetch_trade", return_value=_make_df("TRADE_EXPORT")), \
         patch("build.fetch_fdi", return_value=_make_df("FDI")), \
         patch("build.fetch_remittances", return_value=_make_df("REMITTANCES")), \
         patch("build.generate_debt_rows", return_value=_make_df("DEBT")):

        import build
        flows_path = tmp_path / "flows.parquet"
        countries_path = tmp_path / "countries.parquet"
        build.run(flows_out=flows_path, countries_out=countries_path)

        cdf = pd.read_parquet(countries_path)
        assert "flag_emoji" in cdf.columns
        usa = cdf[cdf["iso3"] == "USA"]
        assert len(usa) == 1
        assert usa.iloc[0]["flag_emoji"] == "🇺🇸"


def test_iso2_to_flag():
    from build import iso2_to_flag
    assert iso2_to_flag("US") == "🇺🇸"
    assert iso2_to_flag("DE") == "🇩🇪"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd data-pipeline && python -m pytest tests/test_build.py -v
```

Expected: `ImportError` — `build` module does not exist yet.

- [ ] **Step 3: Implement `build.py`**

Create `data-pipeline/build.py`:

```python
"""
Pipeline orchestrator. Fetches all flow sources, merges, writes Parquet.

Usage:
    python data-pipeline/build.py

Partial degradation: if any fetcher raises, it is logged and skipped.
The final Parquet is written as long as at least one source succeeded.
"""
import json
import logging
import sys
from pathlib import Path

import pandas as pd

from fetchers.fetch_trade import fetch_trade
from fetchers.fetch_fdi import fetch_fdi
from fetchers.fetch_remittances import fetch_remittances
from generate_synthetic import generate_debt_rows

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

COUNTRIES_JSON = Path(__file__).parent / "countries.json"
DEFAULT_FLOWS_OUT = Path(__file__).parent.parent / "backend" / "data" / "processed" / "flows.parquet"
DEFAULT_COUNTRIES_OUT = Path(__file__).parent.parent / "backend" / "data" / "processed" / "countries.parquet"


def iso2_to_flag(iso2: str) -> str:
    """Convert ISO 3166-1 alpha-2 code to flag emoji."""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in iso2.upper())


def run(
    flows_out: Path = DEFAULT_FLOWS_OUT,
    countries_out: Path = DEFAULT_COUNTRIES_OUT,
) -> None:
    fetchers = [
        ("trade", fetch_trade),
        ("fdi", fetch_fdi),
        ("remittances", fetch_remittances),
        ("debt", generate_debt_rows),
    ]

    dfs = []
    for name, fn in fetchers:
        try:
            df = fn()
            logger.info(f"{name}: {len(df)} rows")
            dfs.append(df)
        except Exception as e:
            logger.error(f"{name} fetcher failed: {e}")

    if not dfs:
        logger.error("All fetchers failed — aborting.")
        sys.exit(1)

    combined = pd.concat(dfs, ignore_index=True)
    # Reassign globally unique flow_ids
    combined["flow_id"] = [f"f{i}" for i in range(len(combined))]

    flows_out.parent.mkdir(parents=True, exist_ok=True)
    combined.to_parquet(flows_out, index=False)
    logger.info(f"Wrote {len(combined)} rows → {flows_out}")

    # Build countries Parquet from static JSON
    countries_raw = json.loads(COUNTRIES_JSON.read_text())
    cdf = pd.DataFrame(countries_raw)
    cdf["flag_emoji"] = cdf["iso2"].apply(iso2_to_flag)
    cdf.to_parquet(countries_out, index=False)
    logger.info(f"Wrote {len(cdf)} countries → {countries_out}")


if __name__ == "__main__":
    run()
```

- [ ] **Step 4: Run tests**

```bash
cd data-pipeline && python -m pytest tests/test_build.py tests/test_normalizers.py -v
```

Expected: all tests PASS including `TestIso2ToFlag` (previously failing).

- [ ] **Step 5: Run all pipeline tests**

```bash
cd data-pipeline && python -m pytest tests/ -v
```

Expected: all tests PASS.

- [ ] **Step 6: Update `package.json` generate script**

In root `package.json`, change:
```json
"generate": "python data-pipeline/generate_synthetic.py"
```
to:
```json
"generate": "python data-pipeline/build.py"
```

- [ ] **Step 7: Commit**

```bash
git add data-pipeline/build.py data-pipeline/tests/test_build.py package.json
git commit -m "feat: add build.py orchestrator and pipeline tests; update generate script"
```

---

## Task 10: Backend — `db.reset()` + `GET /api/countries` List Endpoint

**Files:**
- Modify: `backend/services/db.py`
- Modify: `backend/routers/countries.py`
- Modify: `backend/tests/test_smoke.py`

- [ ] **Step 1: Add tests first**

Add to `backend/tests/test_smoke.py`:

```python
def test_countries_list_returns_200():
    response = client.get("/api/countries")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    first = data[0]
    assert "iso3" in first
    assert "flag_emoji" in first
    assert "iso2" in first


def test_countries_list_is_sorted_by_name():
    response = client.get("/api/countries")
    assert response.status_code == 200
    data = response.json()
    names = [c["name"] for c in data]
    assert names == sorted(names)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend && python -m pytest tests/test_smoke.py::test_countries_list_returns_200 -v
```

Expected: `404` or `ValidationError` — endpoint doesn't exist yet.

- [ ] **Step 3: Add `reset()` to `db.py`**

Add at the end of `backend/services/db.py`:

```python
def reset() -> None:
    """Destroy the singleton connection so the next call to get_connection() reloads Parquet."""
    global _conn
    _conn = None
```

- [ ] **Step 4: Add `GET /api/countries` list to `countries.py`**

Add before `@router.get("/countries/{iso3}")` in `backend/routers/countries.py`:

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

**Important:** The list route `/countries` must be registered BEFORE the detail route `/countries/{iso3}` in the file to avoid FastAPI routing conflicts. Verify the order in `countries.py`.

- [ ] **Step 5: Run tests**

```bash
cd backend && python -m pytest tests/test_smoke.py -v
```

Expected: all 7 tests PASS (5 existing + 2 new).

- [ ] **Step 6: Commit**

```bash
git add backend/services/db.py backend/routers/countries.py backend/tests/test_smoke.py
git commit -m "feat: add db.reset(), GET /api/countries list endpoint and tests"
```

---

## Task 11: Backend — `POST /api/admin/reload` + CORS Update

**Files:**
- Modify: `backend/main.py`
- Modify: `backend/tests/test_smoke.py`

- [ ] **Step 1: Add test**

Add to `backend/tests/test_smoke.py`:

```python
def test_reload_endpoint():
    response = client.post("/api/admin/reload")
    assert response.status_code == 200
    assert response.json() == {"status": "reloaded"}
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_smoke.py::test_reload_endpoint -v
```

Expected: `405 Method Not Allowed` — POST not allowed yet.

- [ ] **Step 3: Update `main.py`**

1. Change `allow_methods=["GET"]` to `allow_methods=["GET", "POST"]`
2. Add after the router includes:

```python
from services import db as _db  # noqa: E402


@app.post("/api/admin/reload")
def reload_data():
    # Dev-only endpoint — no authentication. Do NOT expose in production.
    _db.reset()
    return {"status": "reloaded"}
```

- [ ] **Step 4: Run all backend tests**

```bash
cd backend && python -m pytest tests/test_smoke.py -v
```

Expected: all 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/main.py backend/tests/test_smoke.py
git commit -m "feat: add POST /api/admin/reload and expand CORS to allow POST"
```

---

## Task 12: Frontend — `iso2` Type + `useCountries` Hook + Wiring

**Files:**
- Modify: `frontend/src/types/index.ts`
- Create: `frontend/src/hooks/useCountries.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/components/Globe/GlobeView.tsx`
- Modify: `frontend/src/components/Panels/CountryPanel.tsx`
- Delete: `frontend/src/data/mockCountries.ts`

- [ ] **Step 1: Add `iso2` to `Country` interface**

In `frontend/src/types/index.ts`, change:

```typescript
export interface Country {
  iso3: string
  name: string
  name_es: string
  region: string
  lat: number
  lon: number
  flag_emoji: string
}
```

to:

```typescript
export interface Country {
  iso3: string
  iso2: string
  name: string
  name_es: string
  region: string
  lat: number
  lon: number
  flag_emoji: string
}
```

- [ ] **Step 2: Create `useCountries.ts`**

Create `frontend/src/hooks/useCountries.ts`:

```typescript
import { useQuery } from '@tanstack/react-query'
import type { Country } from '../types'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

export function useCountries() {
  return useQuery<Country[]>({
    queryKey: ['countries'],
    queryFn: () =>
      fetch(`${API_BASE}/api/countries`).then((r) => {
        if (!r.ok) throw new Error(`countries fetch failed: ${r.status}`)
        return r.json()
      }),
    staleTime: Infinity,
  })
}
```

- [ ] **Step 3: Update `App.tsx` to call `useCountries()` once and pass down**

Replace `frontend/src/App.tsx`:

```typescript
import { GlobeView } from './components/Globe/GlobeView'
import { Navbar } from './components/Navbar'
import { CountryPanel } from './components/Panels/CountryPanel'
import { useCountries } from './hooks/useCountries'

export default function App() {
  const { data: countries = [] } = useCountries()

  return (
    <div className="w-screen h-screen overflow-hidden" style={{ background: '#0a0a0f' }}>
      <Navbar />
      <div className="pt-14 w-full h-full">
        <GlobeView countries={countries} />
      </div>
      <CountryPanel countries={countries} />
    </div>
  )
}
```

- [ ] **Step 4: Update `GlobeView.tsx` to accept `countries` prop**

Replace `frontend/src/components/Globe/GlobeView.tsx`:

```typescript
import { useMemo, useRef, useEffect } from 'react'
import Globe from 'globe.gl'
import type { Country } from '../../types'
import { useGlobeStore } from '../../store/globeStore'
import { useFlows } from '../../hooks/useFlows'
import { buildArcData, type ArcDatum } from './arcConfig'
import { clampArcs, arcAltitudeForValue, arcAltitudeForDistance } from '../../utils/geoUtils'
import { getFlowColor } from '../../utils/colorScale'

interface Props {
  countries: Country[]
}

export function GlobeView({ countries }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const globeRef = useRef<ReturnType<typeof Globe> | null>(null)
  const { setSelectedCountry } = useGlobeStore()
  const { data } = useFlows()

  const arcData = useMemo(() => {
    if (!data?.flows) return []
    return buildArcData(clampArcs(data.flows), countries)
  }, [data, countries])

  useEffect(() => {
    if (!containerRef.current) return
    const container = containerRef.current

    const globe = Globe()(container)
    globeRef.current = globe

    globe
      .backgroundColor('#0a0a0f')
      .globeImageUrl('//unpkg.com/three-globe/example/img/earth-night.jpg')
      .atmosphereColor('#3a86ff')
      .atmosphereAltitude(0.15)
      .width(container.clientWidth)
      .height(container.clientHeight)
      // Points
      .pointsData(countries)
      .pointLat((d) => (d as Country).lat)
      .pointLng((d) => (d as Country).lon)
      .pointColor(() => '#ffffff')
      .pointAltitude(0.01)
      .pointRadius(0.4)
      .onPointClick((d) => setSelectedCountry((d as Country).iso3))
      // Arcs
      .arcStartLat((d) => (d as ArcDatum).startLat)
      .arcStartLng((d) => (d as ArcDatum).startLng)
      .arcEndLat((d) => (d as ArcDatum).endLat)
      .arcEndLng((d) => (d as ArcDatum).endLng)
      .arcColor((d) => getFlowColor((d as ArcDatum).flow.flow_type))
      .arcAltitude((d) => arcAltitudeForDistance(
        (d as ArcDatum).startLat, (d as ArcDatum).startLng,
        (d as ArcDatum).endLat, (d as ArcDatum).endLng,
      ))
      .arcStroke((d) => arcAltitudeForValue((d as ArcDatum).flow.value_usd))
      .arcDashLength(0.4)
      .arcDashGap(0.2)
      .arcDashAnimateTime(2000)

    const onResize = () => {
      globe.width(container.clientWidth).height(container.clientHeight)
    }
    window.addEventListener('resize', onResize)

    return () => {
      window.removeEventListener('resize', onResize)
      globe._destructor?.()
    }
  }, [setSelectedCountry])

  useEffect(() => {
    globeRef.current?.arcsData(arcData)
  }, [arcData])

  useEffect(() => {
    globeRef.current?.pointsData(countries)
  }, [countries])

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: '100%', background: '#0a0a0f' }}
    />
  )
}
```

- [ ] **Step 5: Update `CountryPanel.tsx` to accept `countries` prop**

In `frontend/src/components/Panels/CountryPanel.tsx`:

1. Remove: `import { MOCK_COUNTRIES } from '../../data/mockCountries'`
2. Add `countries: Country[]` prop
3. Replace `MOCK_COUNTRIES.find(...)` with `countries.find(...)`

Full updated file:

```typescript
import { motion, AnimatePresence } from 'framer-motion'
import { useGlobeStore } from '../../store/globeStore'
import { useFiltersStore } from '../../store/filtersStore'
import { useCountry } from '../../hooks/useCountry'
import type { Country } from '../../types'
import { CountryBarChart } from '../Charts/CountryBarChart'
import { getFlowColor } from '../../utils/colorScale'
import { formatUSD } from '../../utils/formatters'

interface Props {
  countries: Country[]
}

export function CountryPanel({ countries }: Props) {
  const { selectedCountry, setSelectedCountry } = useGlobeStore()
  const { flowType } = useFiltersStore()
  const { data: countryDetail, isLoading, isError } = useCountry()

  const country = countries.find((c) => c.iso3 === selectedCountry)

  const topPartners = countryDetail?.summary.top_partners.map((iso3) => {
    const approxValue =
      (countryDetail.summary.total_inbound_usd + countryDetail.summary.total_outbound_usd) /
      countryDetail.summary.top_partners.length
    return { partner: iso3, value_usd: approxValue }
  }) ?? []

  return (
    <AnimatePresence>
      {selectedCountry && country && (
        <motion.div
          key={selectedCountry}
          initial={{ x: '100%', opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: '100%', opacity: 0 }}
          transition={{ type: 'spring', damping: 25, stiffness: 200 }}
          className="fixed top-14 right-0 bottom-0 w-80 overflow-y-auto p-4 flex flex-col gap-4"
          style={{
            background: 'rgba(18,18,26,0.9)',
            backdropFilter: 'blur(12px)',
            borderLeft: '1px solid #1e1e2e',
          }}
        >
          {/* Header */}
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xl">{country.flag_emoji}</p>
              <h2 className="text-base font-bold text-white">{country.name_es}</h2>
              <p className="text-xs text-slate-500">{country.region}</p>
            </div>
            <button
              onClick={() => setSelectedCountry(null)}
              className="text-slate-500 hover:text-white text-lg leading-none"
            >
              ✕
            </button>
          </div>

          {isLoading && (
            <p className="text-sm text-slate-400 animate-pulse">Cargando datos...</p>
          )}

          {isError && (
            <p className="text-sm text-red-400">Error al cargar datos.</p>
          )}

          {countryDetail && (
            <>
              {/* Summary totals */}
              <div className="grid grid-cols-2 gap-2">
                <div className="p-2 rounded" style={{ background: '#1e1e2e' }}>
                  <p className="text-xs text-slate-400">Entradas</p>
                  <p className="text-sm font-mono font-bold text-white">
                    {formatUSD(countryDetail.summary.total_inbound_usd)}
                  </p>
                </div>
                <div className="p-2 rounded" style={{ background: '#1e1e2e' }}>
                  <p className="text-xs text-slate-400">Salidas</p>
                  <p className="text-sm font-mono font-bold text-white">
                    {formatUSD(countryDetail.summary.total_outbound_usd)}
                  </p>
                </div>
              </div>

              {/* Top partners */}
              <div>
                <h3 className="text-xs font-semibold text-slate-400 uppercase mb-2">
                  Top socios
                </h3>
                {topPartners.length > 0 ? (
                  <CountryBarChart data={topPartners} color={getFlowColor(flowType)} />
                ) : (
                  <p className="text-sm text-slate-500">Sin datos disponibles</p>
                )}
              </div>
            </>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  )
}
```

- [ ] **Step 6: Delete `mockCountries.ts`**

```bash
rm frontend/src/data/mockCountries.ts
```

- [ ] **Step 7: Run frontend type checks**

```bash
cd frontend && npx tsc --noEmit
```

Expected: 0 errors.

- [ ] **Step 8: Verify frontend builds**

```bash
cd frontend && npm run build
```

Expected: build succeeds.

- [ ] **Step 9: Commit**

```bash
git add frontend/src/types/index.ts frontend/src/hooks/useCountries.ts \
        frontend/src/App.tsx \
        frontend/src/components/Globe/GlobeView.tsx \
        frontend/src/components/Panels/CountryPanel.tsx
git rm frontend/src/data/mockCountries.ts
git commit -m "feat: wire useCountries hook; replace MOCK_COUNTRIES with real API data"
```

---

## Task 13: README Update

**Files:**
- Modify: `README.md` (or create if it doesn't exist)

- [ ] **Step 1: Update the "Getting Started" section**

Ensure the README documents the required first step:

```markdown
## Getting Started

1. **Install dependencies**
   ```bash
   npm install
   pip install -r backend/requirements.txt
   ```

2. **Generate data** (fetches from APIs — first run takes ~10 min)
   ```bash
   npm run generate
   ```
   Cached responses are reused on subsequent runs (7-day TTL in `data-pipeline/cache/`).

3. **Start development server**
   ```bash
   npm run dev
   ```

4. **Run tests**
   ```bash
   npm test
   cd data-pipeline && python -m pytest tests/ -v
   ```
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: update README with real data pipeline setup instructions"
```

---

## Completion Checklist

After all tasks are done, verify:

- [ ] `cd data-pipeline && python -m pytest tests/ -v` — all pass
- [ ] `cd backend && python -m pytest tests/ -v` — all 8 pass
- [ ] `cd frontend && npx tsc --noEmit` — 0 errors
- [ ] `npm run generate` runs without error (uses cached responses if available)
- [ ] `npm run dev` starts both backend and frontend without errors
- [ ] Globe renders country points from the API (not hardcoded)
- [ ] Clicking a country point opens the panel with real data
