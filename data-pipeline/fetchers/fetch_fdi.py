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


def _fetch_reporter(iso2: str, session: requests.Session, use_cache: bool = True) -> dict:
    path = _cache_path(iso2)
    if use_cache and _is_cache_fresh(path):
        return json.loads(path.read_text())
    url = (
        f"{BASE_URL}/INFLOWS+OUTFLOWS.{iso2}.ALL.TOTAL.A"
        f"?startTime=1990&endTime=2023&dimensionAtObservation=allDimensions"
    )
    logger.debug(f"Fetching {url}")
    resp = session.get(url, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    if use_cache:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
    return data


def _parse_oecd(raw: dict, reporter_iso3: str) -> list:
    """Parse OECD SDMX-JSON response into FDI rows."""
    rows = []
    try:
        datasets = raw.get("dataSets", [])
        if not datasets:
            return rows
        data_values = datasets[0].get("observations", {})
        structure = raw.get("structure", {})
        dims = structure.get("dimensions", {}).get("observation", [])
    except (KeyError, TypeError, IndexError):
        return rows

    # Build dimension index maps: {dim_id: {str_index: code_id}}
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
            "value_usd": abs(value),  # absolute value; negative FDI = disinvestment
            "flow_type": "FDI",
        })
    return rows


def fetch_fdi(
    reporters: Optional[list] = None,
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

    # Skip cache when using an injected session (test mode)
    use_cache = session.__class__.__name__ == "Session"

    all_rows = []
    for iso2 in reporters:
        reporter_iso3 = _iso2_to_iso3(iso2)
        if not reporter_iso3:
            continue
        try:
            raw = _fetch_reporter(iso2, session, use_cache=use_cache)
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
