"""
Fetches bilateral trade data from IMF DOTS SDMX-JSON API.
Produces TRADE_EXPORT and TRADE_IMPORT rows.
"""
import json
import logging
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


def _fetch_reporter(reporter_iso2: str, session: requests.Session, use_cache: bool = True) -> dict:
    """Fetch all partners for one reporter. Returns raw SDMX-JSON response."""
    path = _cache_path(reporter_iso2)
    if use_cache and _is_cache_fresh(path):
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


def _parse_sdmx(raw: dict, reporter_iso3: str) -> list:
    """Parse SDMX-JSON response into flow rows."""
    rows = []
    try:
        series_list = raw["CompactData"]["DataSet"].get("Series", [])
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

        for obs in obs_list:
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
    reporters: Optional[list] = None,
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
    use_cache = session is None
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
            raw = _fetch_reporter(alpha2, session, use_cache=use_cache)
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
