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
