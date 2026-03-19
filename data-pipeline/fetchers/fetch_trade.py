"""
Fetches bilateral trade data from IMF DOTS SDMX-JSON API.
Produces TRADE_EXPORT and TRADE_IMPORT rows.
"""

import json
import logging
import os
import time
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from fetchers.imf_iso_map import resolve_imf

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent.parent / "cache" / "trade"
BASE_URL = "https://dataservices.imf.org/REST/SDMX_JSON.svc/CompactData/DOT"
COMTRADE_BASE_URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
BACI_RELEASE = "202601"
BACI_ARCHIVES = {
    "HS92": {
        "url": f"https://www.cepii.fr/DATA_DOWNLOAD/baci/data/BACI_HS92_V{BACI_RELEASE}.zip",
        "path": CACHE_DIR / "baci" / f"BACI_HS92_V{BACI_RELEASE}.zip",
    },
    "HS22": {
        "url": f"https://www.cepii.fr/DATA_DOWNLOAD/baci/data/BACI_HS22_V{BACI_RELEASE}.zip",
        "path": CACHE_DIR / "baci" / f"BACI_HS22_V{BACI_RELEASE}.zip",
    },
}
CACHE_TTL_SECONDS = 7 * 24 * 3600  # 7 days

# IMF indicator codes
INDICATOR_MAP = {
    "TXG_FOB_USD": "TRADE_EXPORT",
    "TMG_CIF_USD": "TRADE_IMPORT",
}


def _cache_path(reporter_iso2: str) -> Path:
    return CACHE_DIR / f"{reporter_iso2}.json"


def _comtrade_cache_path(year: int, flow_code: str, page: int) -> Path:
    return CACHE_DIR / "comtrade" / f"trade_{year}_{flow_code}_{page}.json"


def _baci_dataset_for_year(year: int) -> str:
    # HS22 archive contains 2022+ and HS92 covers older years.
    return "HS22" if year >= 2022 else "HS92"


def _download_baci_zip(dataset: str) -> Optional[Path]:
    archive = BACI_ARCHIVES.get(dataset)
    if not archive:
        return None

    zip_url = archive["url"]
    zip_path = archive["path"]

    if zip_path.exists() and zip_path.stat().st_size > 0:
        # Keep existing file if it is already a valid archive.
        try:
            with zipfile.ZipFile(zip_path):
                return zip_path
        except zipfile.BadZipFile:
            pass

    try:
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        existing_size = zip_path.stat().st_size if zip_path.exists() else 0
        headers = {"Range": f"bytes={existing_size}-"} if existing_size > 0 else None

        with requests.get(zip_url, headers=headers, stream=True, timeout=240) as resp:
            resp.raise_for_status()
            mode = "ab" if existing_size > 0 and resp.status_code == 206 else "wb"
            with zip_path.open(mode) as f:
                for chunk in resp.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)

        with zipfile.ZipFile(zip_path):
            pass
        return zip_path
    except Exception as e:
        logger.error("Trade/BACI download failed for %s: %s", dataset, e)
        return None


def _load_baci_country_map(zip_path: Path) -> dict[int, str]:
    with zipfile.ZipFile(zip_path) as z:
        with z.open(f"country_codes_V{BACI_RELEASE}.csv") as f:
            cdf = pd.read_csv(f)

    code_to_iso3: dict[int, str] = {}
    for _, row in cdf.iterrows():
        try:
            code = int(row["country_code"])
            iso3 = str(row["country_iso3"]).upper().strip()
        except Exception:
            continue
        if len(iso3) == 3:
            code_to_iso3[code] = iso3
    return code_to_iso3


def _parse_baci_year(
    zip_path: Path,
    year: int,
    code_to_iso3: dict[int, str],
    dataset: str,
) -> list[dict]:
    rows: list[dict] = []
    target_name = f"BACI_{dataset}_Y{year}_V{BACI_RELEASE}.csv"

    with zipfile.ZipFile(zip_path) as z:
        if target_name not in z.namelist():
            logger.warning("Trade/BACI: year %s not present in archive", year)
            return rows

        totals: defaultdict[tuple[int, int], float] = defaultdict(float)
        with z.open(target_name) as f:
            chunks = pd.read_csv(f, chunksize=500_000)
            for chunk in chunks:
                grp = chunk.groupby(["i", "j"], as_index=False)["v"].sum()
                for _, r in grp.iterrows():
                    try:
                        i_code = int(r["i"])
                        j_code = int(r["j"])
                        v_thousand_usd = float(r["v"])
                    except Exception:
                        continue
                    totals[(i_code, j_code)] += v_thousand_usd

    for (i_code, j_code), v_thousand in totals.items():
        exporter = code_to_iso3.get(i_code)
        importer = code_to_iso3.get(j_code)
        if not exporter or not importer:
            continue

        value_usd = max(0.0, v_thousand * 1000.0)
        rows.append(
            {
                "source_country": exporter,
                "target_country": importer,
                "year": year,
                "value_usd": value_usd,
                "flow_type": "TRADE_EXPORT",
            }
        )
        rows.append(
            {
                "source_country": exporter,
                "target_country": importer,
                "year": year,
                "value_usd": value_usd,
                "flow_type": "TRADE_IMPORT",
            }
        )

    return rows


def _fetch_trade_baci(years: list[int]) -> list[dict]:
    all_rows: list[dict] = []

    years_by_dataset: dict[str, list[int]] = {"HS92": [], "HS22": []}
    for year in years:
        years_by_dataset[_baci_dataset_for_year(year)].append(year)

    for dataset, dataset_years in years_by_dataset.items():
        if not dataset_years:
            continue

        zip_path = _download_baci_zip(dataset)
        if not zip_path:
            continue

        try:
            code_to_iso3 = _load_baci_country_map(zip_path)
        except Exception as e:
            logger.error(
                "Trade/BACI: failed loading country map for %s: %s", dataset, e
            )
            continue

        for year in dataset_years:
            try:
                rows = _parse_baci_year(zip_path, year, code_to_iso3, dataset)
                all_rows.extend(rows)
                logger.info("Trade/BACI %s: %s → %s rows", dataset, year, len(rows))
            except Exception as e:
                logger.error(
                    "Trade/BACI parse failed for %s (%s): %s", year, dataset, e
                )

    return all_rows


def _parse_years_env(
    years_env: str, default_start: int = 1990, default_end: int = 2024
) -> list[int]:
    raw = years_env.strip().upper()
    if raw == "ALL":
        return list(range(default_start, default_end + 1))

    years: list[int] = []
    for token in years_env.split(","):
        token = token.strip()
        if not token:
            continue

        if "-" in token:
            a, b = token.split("-", 1)
            try:
                start = int(a.strip())
                end = int(b.strip())
            except ValueError:
                logger.warning("Ignoring invalid year range token: %s", token)
                continue
            if start > end:
                start, end = end, start
            years.extend(range(start, end + 1))
            continue

        try:
            years.append(int(token))
        except ValueError:
            logger.warning("Ignoring invalid year token: %s", token)

    # keep order, remove duplicates
    seen = set()
    uniq = []
    for y in years:
        if y in seen:
            continue
        seen.add(y)
        uniq.append(y)
    return uniq


def _is_cache_fresh(path: Path) -> bool:
    if not path.exists():
        return False
    return (time.time() - path.stat().st_mtime) < CACHE_TTL_SECONDS


def _build_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=2,
        connect=2,
        read=2,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=frozenset(["GET"]),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _fetch_reporter(
    reporter_iso2: str, session: requests.Session, use_cache: bool = True
) -> dict:
    """Fetch all partners for one reporter. Returns raw SDMX-JSON response."""
    path = _cache_path(reporter_iso2)
    if use_cache and _is_cache_fresh(path):
        logger.debug(f"Cache hit: {path}")
        return json.loads(path.read_text())

    # Request all partners, all years 1990-2023, both indicators
    indicators = "+".join(INDICATOR_MAP.keys())
    url = f"{BASE_URL}/{indicators}.{reporter_iso2}.ALL.A/?startPeriod=1990&endPeriod=2023"
    logger.debug(f"Fetching {url}")
    resp = session.get(url, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return data


def _numeric_to_iso3(code: object) -> Optional[str]:
    import pycountry

    try:
        value = int(str(code))
    except (TypeError, ValueError):
        return None
    if value <= 0:
        return None

    country = pycountry.countries.get(numeric=f"{value:03d}")
    if not country:
        return None
    return country.alpha_3


def _fetch_comtrade_year(
    year: int,
    session: requests.Session,
    subscription_key: str,
    use_cache: bool = True,
) -> list[dict]:
    rows: list[dict] = []
    limit = int(os.getenv("TRADE_COMTRADE_MAX_RECORDS", "10000"))

    for flow_code in ("M", "X"):
        offset = 0
        page = 0

        while True:
            cache_path = _comtrade_cache_path(year, flow_code, page)
            if use_cache and _is_cache_fresh(cache_path):
                payload = json.loads(cache_path.read_text())
            else:
                params = {
                    "reporterCode": "all",
                    "partnerCode": "all",
                    "flowCode": flow_code,
                    "period": str(year),
                    "cmdCode": "TOTAL",
                    "format": "json",
                    "maxRecords": str(limit),
                    "offset": str(offset),
                }
                headers = {
                    "Ocp-Apim-Subscription-Key": subscription_key,
                }
                resp = session.get(
                    COMTRADE_BASE_URL, params=params, headers=headers, timeout=120
                )
                resp.raise_for_status()
                payload = resp.json()
                if use_cache:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    cache_path.write_text(json.dumps(payload))

            data = payload.get("data", [])
            if not data:
                break

            for item in data:
                reporter_iso3 = _numeric_to_iso3(item.get("reporterCode"))
                partner_iso3 = _numeric_to_iso3(item.get("partnerCode"))
                if not reporter_iso3 or not partner_iso3:
                    continue

                row_flow = str(item.get("flowCode", flow_code)).upper()
                if row_flow == "X":
                    flow_type = "TRADE_EXPORT"
                    src, tgt = reporter_iso3, partner_iso3
                elif row_flow == "M":
                    flow_type = "TRADE_IMPORT"
                    src, tgt = partner_iso3, reporter_iso3
                else:
                    continue

                value = item.get("primaryValue")
                year_value = item.get("refYear", year)
                try:
                    value_usd = float(value)
                    ref_year = int(year_value)
                except (TypeError, ValueError):
                    continue

                rows.append(
                    {
                        "source_country": src,
                        "target_country": tgt,
                        "year": ref_year,
                        "value_usd": value_usd,
                        "flow_type": flow_type,
                    }
                )

            if len(data) < limit:
                break

            offset += limit
            page += 1

    return rows


def _fetch_trade_comtrade(
    years: list[int],
    session: requests.Session,
    subscription_key: str,
    use_cache: bool = True,
) -> list[dict]:
    all_rows: list[dict] = []
    for year in years:
        try:
            rows = _fetch_comtrade_year(
                year=year,
                session=session,
                subscription_key=subscription_key,
                use_cache=use_cache,
            )
            all_rows.extend(rows)
            logger.info(f"Trade/Comtrade: {year} → {len(rows)} rows")
        except Exception as e:
            logger.error(f"Trade/Comtrade fetch failed for {year}: {e}")
    return all_rows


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
            rows.append(
                {
                    "source_country": reporter_iso3,
                    "target_country": partner_iso3,
                    "year": year,
                    "value_usd": value,
                    "flow_type": flow_type,
                }
            )
    return rows


def fetch_trade(
    reporters: Optional[list] = None,
    session: Optional[requests.Session] = None,
    max_reporters: Optional[int] = None,
) -> pd.DataFrame:
    """
    Fetch bilateral trade flows for all reporter countries.

    Args:
        reporters: list of IMF alpha-2 codes (defaults to all ~185 countries).
        session: optional requests.Session (used by tests to inject a mock).
        max_reporters: optional hard limit for reporter count (dev speed/safety).

    Returns:
        DataFrame with columns: flow_id, source_country, target_country,
        year, value_usd, flow_type
    """
    session_provided = session is not None
    use_cache = session is None
    if session is None:
        session = _build_session()

    if reporters is None:
        import pycountry

        reporters = [getattr(c, "alpha_2", "") for c in pycountry.countries]
        reporters = [r for r in reporters if r]

    env_reporters = os.getenv("PIPELINE_TRADE_REPORTERS")
    if env_reporters:
        reporters = [
            code.strip().upper() for code in env_reporters.split(",") if code.strip()
        ]
        logger.info(
            "Trade: using reporters from PIPELINE_TRADE_REPORTERS (%s)", len(reporters)
        )

    if max_reporters is None:
        env_max = os.getenv("PIPELINE_MAX_REPORTERS")
        if env_max:
            try:
                max_reporters = max(1, int(env_max))
            except ValueError:
                logger.warning("Ignoring invalid PIPELINE_MAX_REPORTERS=%s", env_max)

    if max_reporters is not None:
        reporters = reporters[:max_reporters]
        logger.info("Trade: limiting to %s reporters", len(reporters))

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

    # Optional fallback: UN Comtrade (requires subscription key).
    if not all_rows and not session_provided:
        comtrade_key = (
            os.getenv("COMTRADE_SUBSCRIPTION_KEY")
            or os.getenv("COMTRADE_PRIMARY_KEY")
            or os.getenv("OCP_APIM_SUBSCRIPTION_KEY")
        )
        if comtrade_key:
            years_env = (
                os.getenv("TRADE_COMTRADE_YEARS")
                or os.getenv("COMTRADE_YEARS")
                or os.getenv("COMTRADE_YEAR")
                or "2022"
            )
            years = _parse_years_env(years_env)
            if years:
                logger.info("Trade: IMF empty/unavailable, falling back to Comtrade")
                all_rows = _fetch_trade_comtrade(
                    years=years,
                    session=session,
                    subscription_key=comtrade_key,
                    use_cache=use_cache,
                )
                if not all_rows:
                    logger.warning(
                        "Trade/Comtrade returned 0 rows. Check key validity and year(s): %s",
                        years_env,
                    )
        else:
            logger.warning(
                "Trade: IMF returned 0 rows and no Comtrade key found. "
                "Set COMTRADE_SUBSCRIPTION_KEY (or COMTRADE_PRIMARY_KEY) to enable trade fallback."
            )

    # Final fallback: CEPII BACI (free bulk bilateral trade, HS22 release).
    if not all_rows and not session_provided:
        baci_years_env = os.getenv("TRADE_BACI_YEARS", "2022,2023,2024")
        baci_years = _parse_years_env(baci_years_env)
        if baci_years:
            logger.info("Trade: using BACI fallback for years %s", baci_years)
            all_rows = _fetch_trade_baci(baci_years)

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
    df["flow_id"] = [f"trade_{i}" for i in range(len(df))]
    result = df.reindex(
        columns=[
            "flow_id",
            "source_country",
            "target_country",
            "year",
            "value_usd",
            "flow_type",
        ]
    )
    return pd.DataFrame(result)
