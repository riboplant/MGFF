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


def _load_excel(year: int, session: requests.Session, use_cache: bool = True) -> pd.DataFrame:
    """Load one snapshot Excel file, returning a sender x receiver matrix."""
    path = _cache_path(year)
    if not (use_cache and _is_cache_fresh(path)):
        url = SNAPSHOT_URLS[year]
        logger.debug(f"Downloading {url}")
        resp = session.get(url, timeout=120)
        resp.raise_for_status()
        if use_cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(resp.content)

    # The KNOMAD format: first row = header, first column = sending country,
    # remaining columns = receiving countries. Values in millions USD.
    if use_cache and path.exists():
        df = pd.read_excel(path, index_col=0, header=0)
    else:
        import io
        df = pd.read_excel(io.BytesIO(resp.content), index_col=0, header=0)
    return df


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
                return results[0].alpha_3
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

    # Load all three snapshots
    snapshot_matrices = {}
    for year in SNAPSHOT_YEARS:
        try:
            df = _load_excel(year, session, use_cache=use_cache)
            snapshot_matrices[year] = _matrix_to_pairs(df)
            logger.info(f"Remittances: {year} snapshot → {len(snapshot_matrices[year])} pairs")
        except Exception as e:
            logger.error(f"Remittances: failed to load {year} snapshot: {e}")
            # Re-raise intentionally — all three snapshots (2010, 2017, 2021) are required
            # for interpolation. A missing snapshot means we cannot produce valid time series.
            # build.py's outer try/except will catch this and skip remittances entirely.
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
