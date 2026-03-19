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
import pycountry
import requests

from fetchers.imf_iso_map import resolve_imf

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent.parent / "cache" / "fdi"
CACHE_FILE = CACHE_DIR / "all.json"
BASE_URL = "https://stats.oecd.org/SDMX-JSON/data/FDI_FLOW_PARTNER"
CACHE_TTL_SECONDS = 7 * 24 * 3600


def _iso2_to_iso3(iso2: str) -> Optional[str]:
    country = pycountry.countries.get(alpha_2=iso2)
    return country.alpha_3 if country else None


def _is_cache_fresh(path: Path) -> bool:
    if not path.exists():
        return False
    return (time.time() - path.stat().st_mtime) < CACHE_TTL_SECONDS


def _fetch_dataset(session: requests.Session, use_cache: bool = True) -> dict:
    if use_cache and _is_cache_fresh(CACHE_FILE):
        return json.loads(CACHE_FILE.read_text())

    logger.info("FDI: fetching OECD dataset")
    resp = session.get(BASE_URL, timeout=120)
    resp.raise_for_status()
    data = resp.json()

    if use_cache:
        CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text(json.dumps(data))

    return data


def _normalize_country(code: str) -> Optional[str]:
    code = str(code or "").strip().upper()
    if not code:
        return None

    if len(code) == 3:
        if pycountry.countries.get(alpha_3=code) is not None:
            return code
        if code == "XKX":
            return code

    if len(code) == 2:
        iso3 = _iso2_to_iso3(code)
        if iso3:
            return iso3

    return resolve_imf(code)


def _parse_oecd_legacy(raw: dict) -> list[dict]:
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

    dim_map = {}
    for dim in dims:
        name = dim.get("id", "")
        values = {str(i): v.get("id", "") for i, v in enumerate(dim.get("values", []))}
        dim_map[name] = values

    for key_str, obs in data_values.items():
        try:
            indices = key_str.split(":")
            flow_dir = dim_map.get("FLOW_TYPE", {}).get(indices[0], "")
            partner_code = dim_map.get("PARTNER_COUNTRY", {}).get(indices[2], "")
            reporter_code = dim_map.get("REPORTING_COUNTRY", {}).get(indices[1], "")
            year_str = dim_map.get("TIME_PERIOD", {}).get(indices[4], "")
            value = float(obs[0]) if obs[0] is not None else None
        except (IndexError, TypeError, ValueError):
            continue

        if value is None:
            continue

        reporter_iso3 = _normalize_country(reporter_code)
        partner_iso3 = _normalize_country(partner_code)
        if not reporter_iso3 or not partner_iso3:
            continue

        try:
            year = int(year_str)
        except ValueError:
            continue

        if flow_dir in ("INFLOWS", "IN"):
            src, tgt = partner_iso3, reporter_iso3
        elif flow_dir in ("OUTFLOWS", "OUT"):
            src, tgt = reporter_iso3, partner_iso3
        else:
            continue

        rows.append(
            {
                "source_country": src,
                "target_country": tgt,
                "year": year,
                "value_usd": abs(value),
                "flow_type": "FDI",
            }
        )

    return rows


def _parse_oecd_v2(raw: dict) -> list[dict]:
    rows = []
    try:
        data = raw.get("data", {})
        datasets = data.get("dataSets", [])
        structures = data.get("structures", [])
        if not datasets or not structures:
            return rows

        series_map = datasets[0].get("series", {})
        dims = structures[0].get("dimensions", {})
        series_dims = dims.get("series", [])
        observation_dims = dims.get("observation", [])
        if len(series_dims) < 4 or not observation_dims:
            return rows
    except (KeyError, TypeError, IndexError):
        return rows

    series_values = [
        [v.get("id", "") for v in dim.get("values", [])] for dim in series_dims
    ]
    time_values = [v.get("id", "") for v in observation_dims[0].get("values", [])]

    for series_key, series_entry in series_map.items():
        try:
            s_idx = [int(x) for x in series_key.split(":")]
            flow_dir = series_values[0][s_idx[0]]
            partner_code = series_values[1][s_idx[1]]
            currency = series_values[2][s_idx[2]]
            reporter_code = series_values[3][s_idx[3]]
        except (ValueError, IndexError, TypeError):
            continue

        if currency != "USD":
            continue

        reporter_iso3 = _normalize_country(reporter_code)
        partner_iso3 = _normalize_country(partner_code)
        if not reporter_iso3 or not partner_iso3:
            continue

        observations = series_entry.get("observations", {})
        for obs_key, obs_value in observations.items():
            try:
                year = int(time_values[int(obs_key)])
                value = float(obs_value[0]) if obs_value[0] is not None else None
            except (ValueError, TypeError, IndexError):
                continue

            if value is None:
                continue

            if flow_dir == "IN":
                src, tgt = partner_iso3, reporter_iso3
            elif flow_dir == "OUT":
                src, tgt = reporter_iso3, partner_iso3
            else:
                continue

            rows.append(
                {
                    "source_country": src,
                    "target_country": tgt,
                    "year": year,
                    "value_usd": abs(value),
                    "flow_type": "FDI",
                }
            )

    return rows


def _parse_oecd(raw: dict) -> list[dict]:
    rows = _parse_oecd_v2(raw)
    if rows:
        return rows
    return _parse_oecd_legacy(raw)


def fetch_fdi(
    reporters: Optional[list] = None,
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """
    Fetch bilateral FDI flows from OECD.

    Args:
        reporters: optional list of reporter codes (ISO2 or ISO3) for filtering.
        session: optional requests.Session for testing.
    """
    use_cache = session is None
    if session is None:
        session = requests.Session()

    try:
        raw = _fetch_dataset(session, use_cache=use_cache)
        all_rows = _parse_oecd(raw)
    except Exception as e:
        logger.error(f"FDI fetch failed: {e}")
        all_rows = []

    if reporters:
        reporter_iso3 = set()
        for code in reporters:
            code = str(code).upper()
            normalized = _normalize_country(code)
            if normalized:
                reporter_iso3.add(normalized)
        if reporter_iso3:
            all_rows = [
                r
                for r in all_rows
                if r["source_country"] in reporter_iso3
                or r["target_country"] in reporter_iso3
            ]

    if not all_rows:
        return pd.DataFrame(
            {
                "flow_id": pd.Series(dtype="str"),
                "source_country": pd.Series(dtype="str"),
                "target_country": pd.Series(dtype="str"),
                "year": pd.Series(dtype="int64"),
                "value_usd": pd.Series(dtype="float64"),
                "flow_type": pd.Series(dtype="str"),
            }
        )

    df = pd.DataFrame(all_rows)
    df["year"] = df["year"].astype(int)
    df["value_usd"] = df["value_usd"].astype(float)
    df.insert(0, "flow_id", [f"fdi_{i}" for i in range(len(df))])  # type: ignore[arg-type]
    logger.info(f"FDI: parsed {len(df)} rows")
    return df
