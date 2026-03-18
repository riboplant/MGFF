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
