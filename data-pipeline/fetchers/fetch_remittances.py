"""
Fetches bilateral remittance data from World Bank KNOMAD Excel matrices.
Snapshots: 2010, 2017, 2021. Other years are interpolated/extrapolated.

Data quality note:
- 2010, 2017, 2021: directly observed
- 2011-2016, 2018-2020: linearly interpolated
- 2022-2023: flat extrapolation from 2021
- 1990-2009: backward extrapolation at -2%/year from 2010 (modeled, not measured)
"""

import logging
import time
import json
import os
from pathlib import Path
from typing import Optional

import pandas as pd
import requests

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent.parent / "cache" / "remittances"
CACHE_TTL_SECONDS = 7 * 24 * 3600

# World Bank KNOMAD bilateral remittance matrix URLs
SNAPSHOT_URLS = {
    2010: "https://www.knomad.org/sites/default/files/2017-09/bilateralremittancematrix2010Oct2017.xlsx",
    2017: "https://www.knomad.org/sites/default/files/2023-10/bilateral_remittancematrix2017_nov2023.xlsx",
    2021: "https://www.knomad.org/sites/default/files/2023-10/bilateral_remittancematrix2021_nov2023.xlsx",
}

BACKWARD_RATE = -0.02  # -2% per year going backward from 2010
SNAPSHOT_YEARS = sorted(SNAPSHOT_URLS.keys())  # [2010, 2017, 2021]
WORLD_BANK_API = "https://api.worldbank.org/v2/en/country/all/indicator"
INFLOW_INDICATOR = "BX.TRF.PWKR.CD.DT"
OUTFLOW_INDICATOR = "BM.TRF.PWKR.CD.DT"
_VALID_ISO3: set[str] | None = None


# ---------------------------------------------------------------------------
# Pure helper functions (tested by test_normalizers.py)
# ---------------------------------------------------------------------------


def interpolate_years(
    snapshots: dict,
    start: int,
    end: int,
) -> dict:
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
    base_value: float,
    base_year: int,
    target_years: list,
) -> dict:
    """Return flat projection: all target years = base_value."""
    return {y: base_value for y in target_years}


def extrapolate_backward(
    base_value: float,
    base_year: int,
    target_years,
    rate: float = BACKWARD_RATE,
) -> dict:
    """
    Extrapolate backward from base_year.
    rate is negative (decay forward = growth backward).
    For rate = -0.02: each year before base_year is base_value * (1.02)^n
    """
    result = {}
    for y in target_years:
        n = base_year - y  # positive number of years before base_year
        result[y] = base_value * ((1 - rate) ** n)
    return result


def _build_year_values(pair_snapshots: dict) -> dict:
    """
    Given snapshot values for 2010, 2017, 2021, build a full 1990-2023 series.
    """
    values = {}

    # Interpolate between snapshots
    values.update(interpolate_years(pair_snapshots, 2010, 2017))
    values.update(interpolate_years(pair_snapshots, 2017, 2021))

    # Extrapolate forward 2022-2023 flat from 2021
    v2021 = pair_snapshots[2021]
    values.update(extrapolate_flat(v2021, 2021, [2022, 2023]))

    # Extrapolate backward 1990-2009 from 2010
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


def _load_excel(
    year: int, session: requests.Session, use_cache: bool = True
) -> pd.DataFrame:
    """Load one snapshot Excel file, returning a sender x receiver matrix."""
    path = _cache_path(year)
    content = b""
    if not (use_cache and _is_cache_fresh(path)):
        url = SNAPSHOT_URLS[year]
        logger.debug(f"Downloading {url}")
        resp = session.get(url, timeout=120)
        resp.raise_for_status()
        content = resp.content
        if content.startswith(b"<!DOCTYPE html"):
            raise ValueError(f"Snapshot {year} URL did not return Excel content")
        if use_cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

    # The KNOMAD format: first row = header, first column = sending country,
    # remaining columns = receiving countries. Values in millions USD.
    if use_cache and path.exists():
        blob = path.read_bytes()
        if blob.startswith(b"<!DOCTYPE html"):
            path.unlink(missing_ok=True)
            raise ValueError(f"Cached snapshot for {year} is HTML, not Excel")
        df = pd.read_excel(path, index_col=0, header=0, engine="openpyxl")
    else:
        import io

        if not content:
            raise ValueError(f"Snapshot {year} content missing")
        df = pd.read_excel(
            io.BytesIO(content), index_col=0, header=0, engine="openpyxl"
        )
    return df


def _load_country_regions() -> dict[str, str]:
    countries_path = Path(__file__).parent.parent / "countries.json"
    if not countries_path.exists():
        return {}
    try:
        countries = json.loads(countries_path.read_text())
    except Exception:
        return {}

    regions: dict[str, str] = {}
    for c in countries:
        iso3 = str(c.get("iso3", "")).upper()
        if len(iso3) != 3:
            continue
        regions[iso3] = str(c.get("region", "Other"))
    return regions


def _valid_iso3_set() -> set[str]:
    global _VALID_ISO3
    if _VALID_ISO3 is not None:
        return _VALID_ISO3

    regions = _load_country_regions()
    valid = set(regions.keys())
    _VALID_ISO3 = valid
    return valid


def _fetch_wb_indicator(
    indicator: str,
    session: requests.Session,
    year_start: int,
    year_end: int,
) -> pd.DataFrame:
    url = f"{WORLD_BANK_API}/{indicator}"
    params = {
        "format": "json",
        "per_page": "20000",
        "date": f"{year_start}:{year_end}",
    }
    resp = session.get(url, params=params, timeout=120)
    resp.raise_for_status()
    payload = resp.json()
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 else []

    valid_iso3 = _valid_iso3_set()
    clean = []
    for r in rows:
        iso3 = str(r.get("countryiso3code", "")).upper()
        value = r.get("value")
        date = r.get("date")
        if len(iso3) != 3 or not iso3.isalpha():
            continue
        if valid_iso3 and iso3 not in valid_iso3:
            continue
        if value is None:
            continue
        try:
            year = int(date)
            amount = float(value)
        except (TypeError, ValueError):
            continue
        if amount <= 0:
            continue
        clean.append({"iso3": iso3, "year": year, "value_usd": amount})

    if not clean:
        return pd.DataFrame(
            {
                "iso3": pd.Series(dtype="str"),
                "year": pd.Series(dtype="int64"),
                "value_usd": pd.Series(dtype="float64"),
            }
        )

    return pd.DataFrame(clean)


def _build_modeled_bilateral_from_totals(session: requests.Session) -> pd.DataFrame:
    year_start = int(os.getenv("REMITTANCES_YEAR_START", "1990"))
    year_end = int(os.getenv("REMITTANCES_YEAR_END", "2024"))
    top_senders = int(os.getenv("REMITTANCES_TOP_SENDERS", "8"))

    inflow_df = _fetch_wb_indicator(INFLOW_INDICATOR, session, year_start, year_end)
    outflow_df = _fetch_wb_indicator(OUTFLOW_INDICATOR, session, year_start, year_end)

    if inflow_df.empty or outflow_df.empty:
        raise ValueError("World Bank remittance indicators returned no usable data")

    regions = _load_country_regions()
    rows = []

    for year in range(year_start, year_end + 1):
        yr_in = inflow_df[inflow_df["year"] == year]
        yr_out = outflow_df[outflow_df["year"] == year]
        if yr_in.empty or yr_out.empty:
            continue

        total_out = float(yr_out["value_usd"].sum())
        if total_out <= 0:
            continue

        sender_rows = []
        for _, s in yr_out.iterrows():
            sender_rows.append((str(s["iso3"]), float(s["value_usd"]) / total_out))

        for _, r in yr_in.iterrows():
            receiver = str(r["iso3"])
            inflow_total = float(r["value_usd"])
            receiver_region = regions.get(receiver, "Other")

            scored = []
            for sender, share in sender_rows:
                if sender == receiver:
                    continue
                score = share
                if regions.get(sender, "Other") == receiver_region:
                    score *= 1.35
                scored.append((sender, score))

            if not scored:
                continue

            scored.sort(key=lambda x: x[1], reverse=True)
            selected = scored[: max(1, top_senders)]
            score_sum = sum(v for _, v in selected)
            if score_sum <= 0:
                continue

            for sender, score in selected:
                value = inflow_total * (score / score_sum)
                if value <= 0:
                    continue
                rows.append(
                    {
                        "source_country": sender,
                        "target_country": receiver,
                        "year": year,
                        "value_usd": round(value, 2),
                        "flow_type": "REMITTANCES",
                    }
                )

    if not rows:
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

    df = pd.DataFrame(rows)
    df["year"] = df["year"].astype(int)
    df["value_usd"] = df["value_usd"].astype(float)
    df["flow_id"] = [f"rem_{i}" for i in range(len(df))]
    return df.reindex(
        columns=[
            "flow_id",
            "source_country",
            "target_country",
            "year",
            "value_usd",
            "flow_type",
        ]
    )


def _matrix_to_pairs(df: pd.DataFrame) -> dict:
    """
    Convert a matrix DataFrame to {(sender_iso3, receiver_iso3): value_usd}.
    Country names that cannot be mapped to ISO3 are dropped.
    """
    import pycountry

    def name_to_iso3(name: str) -> Optional[str]:
        name = str(name).strip()
        try:
            results = pycountry.countries.search_fuzzy(name)
            if results:
                return getattr(results[0], "alpha_3", None)
        except LookupError:
            pass
        return None

    pairs = {}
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
    Fetch and interpolate bilateral remittance flows (1990-2023).

    Snapshot years 2010, 2017, 2021 are directly observed.
    All other years are modeled.
    """
    use_cache = session is None
    if session is None:
        session = requests.Session()

    try:
        # Load all three snapshots
        snapshot_matrices = {}
        for year in SNAPSHOT_YEARS:
            df = _load_excel(year, session, use_cache=use_cache)
            snapshot_matrices[year] = _matrix_to_pairs(df)
            logger.info(
                f"Remittances: {year} snapshot → {len(snapshot_matrices[year])} pairs"
            )

        # Find all country pairs present in ALL three snapshots
        pair_sets = [set(m.keys()) for m in snapshot_matrices.values()]
        common_pairs = pair_sets[0].intersection(*pair_sets[1:])
        logger.info(
            f"Remittances: {len(common_pairs)} common pairs across all snapshots"
        )

        rows = []
        for sender, receiver in common_pairs:
            pair_snapshots = {
                y: snapshot_matrices[y][(sender, receiver)] for y in SNAPSHOT_YEARS
            }
            year_values = _build_year_values(pair_snapshots)
            for year, value in year_values.items():
                rows.append(
                    {
                        "source_country": sender,
                        "target_country": receiver,
                        "year": year,
                        "value_usd": round(value, 2),
                        "flow_type": "REMITTANCES",
                    }
                )

        if rows:
            df = pd.DataFrame(rows)
            df["year"] = df["year"].astype(int)
            df["value_usd"] = df["value_usd"].astype(float)
            df["flow_id"] = [f"rem_{i}" for i in range(len(df))]
            return df.reindex(
                columns=[
                    "flow_id",
                    "source_country",
                    "target_country",
                    "year",
                    "value_usd",
                    "flow_type",
                ]
            )

    except Exception as e:
        logger.warning(
            "Remittances: KNOMAD snapshots unavailable, using WB modeled fallback (%s)",
            e,
        )

    return _build_modeled_bilateral_from_totals(session)
