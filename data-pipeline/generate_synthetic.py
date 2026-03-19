"""
Generates synthetic DEBT flows.

All other flow types (FDI, TRADE_EXPORT, TRADE_IMPORT, REMITTANCES) are
now sourced from real data APIs via fetchers in fetchers/.

Standalone dev use (no network): python data-pipeline/generate_synthetic.py
Writes flows.parquet with DEBT-only rows to backend/data/processed/.
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd

OUTPUT_DIR = Path(__file__).parent.parent / "backend" / "data" / "processed"
COUNTRIES_FILE = Path(__file__).parent / "countries.json"

# Major creditor hubs (synthetic anchors)
DEBT_CREDITOR_HUBS = [
    "USA",
    "CHN",
    "JPN",
    "DEU",
    "GBR",
    "FRA",
    "CAN",
    "NLD",
    "CHE",
    "ITA",
    "ESP",
    "KOR",
    "SAU",
    "ARE",
]

# Relative lending capacity by major creditor (synthetic weights).
HUB_STRENGTH = {
    "USA": 1.45,
    "CHN": 1.35,
    "JPN": 1.20,
    "DEU": 1.10,
    "GBR": 1.05,
    "FRA": 1.00,
    "CAN": 0.90,
    "NLD": 0.90,
    "CHE": 0.85,
    "ITA": 0.85,
    "ESP": 0.80,
    "KOR": 0.85,
    "SAU": 0.95,
    "ARE": 0.80,
}

# Regional debt-intensity multipliers (synthetic priors).
REGION_INTENSITY = {
    "Africa": 0.85,
    "Central Asia": 0.90,
    "East Asia": 0.95,
    "Europe": 0.90,
    "Latin America": 1.00,
    "Middle East": 1.05,
    "North America": 0.80,
    "Oceania": 0.80,
    "Other": 0.90,
    "South America": 0.95,
    "South Asia": 0.95,
    "Southeast Asia": 1.00,
}

_rng = np.random.default_rng(42)


def _fallback_country_meta() -> list[dict]:
    return [
        {"iso3": "BRA", "region": "South America"},
        {"iso3": "ARG", "region": "South America"},
        {"iso3": "MEX", "region": "North America"},
        {"iso3": "TUR", "region": "Middle East"},
        {"iso3": "IND", "region": "South Asia"},
        {"iso3": "IDN", "region": "Southeast Asia"},
        {"iso3": "NGA", "region": "Africa"},
        {"iso3": "EGY", "region": "Africa"},
        {"iso3": "COL", "region": "South America"},
        {"iso3": "ZAF", "region": "Africa"},
        {"iso3": "CHL", "region": "South America"},
        {"iso3": "POL", "region": "Europe"},
        {"iso3": "VNM", "region": "Southeast Asia"},
        {"iso3": "PHL", "region": "Southeast Asia"},
        {"iso3": "BGD", "region": "South Asia"},
        {"iso3": "PAK", "region": "South Asia"},
        {"iso3": "KEN", "region": "Africa"},
        {"iso3": "ETH", "region": "Africa"},
        {"iso3": "GHA", "region": "Africa"},
        {"iso3": "CMR", "region": "Africa"},
    ]


def _load_country_meta() -> list[dict]:
    if not COUNTRIES_FILE.exists():
        return _fallback_country_meta()

    countries = json.loads(COUNTRIES_FILE.read_text())
    clean = []
    for c in countries:
        iso3 = str(c.get("iso3", "")).upper()
        if len(iso3) != 3:
            continue
        clean.append({"iso3": iso3, "region": str(c.get("region", "Other"))})
    return clean


def _weighted_pick(options: list[str], weights: list[float]) -> str:
    total = sum(weights)
    if total <= 0:
        return str(_rng.choice(options))
    probs = np.array(weights, dtype=float) / total
    return str(_rng.choice(options, p=probs))


def _build_debt_corridors() -> list[tuple[str, str, float]]:
    countries = _load_country_meta()
    iso3_codes = sorted({c["iso3"] for c in countries})
    region_by_iso3 = {c["iso3"]: c.get("region", "Other") for c in countries}

    hubs = [code for code in DEBT_CREDITOR_HUBS if code in iso3_codes]
    debtors = [code for code in iso3_codes if code not in hubs]

    if not hubs or not debtors:
        return []

    hubs_by_region: dict[str, list[str]] = {}
    for hub in hubs:
        region = region_by_iso3.get(hub, "Other")
        hubs_by_region.setdefault(region, []).append(hub)

    corridors: list[tuple[str, str, float]] = []

    for debtor in debtors:
        debtor_region = region_by_iso3.get(debtor, "Other")
        regional_hubs = hubs_by_region.get(debtor_region, [])

        creditors: list[str] = []
        if regional_hubs:
            local_weights = [HUB_STRENGTH.get(h, 1.0) for h in regional_hubs]
            creditors.append(_weighted_pick(regional_hubs, local_weights))

        global_pool = [h for h in hubs if h not in creditors]
        global_weights = []
        for hub in global_pool:
            w = HUB_STRENGTH.get(hub, 1.0)
            if region_by_iso3.get(hub) == debtor_region:
                w *= 1.25
            if hub in ("USA", "CHN"):
                w *= 1.10
            global_weights.append(w)

        if global_pool:
            creditors.append(_weighted_pick(global_pool, global_weights))

        # Optional third creditor for larger diversification.
        if len(hubs) >= 3 and _rng.random() < 0.22:
            extra_pool = [h for h in hubs if h not in creditors]
            if extra_pool:
                extra_weights = [HUB_STRENGTH.get(h, 1.0) for h in extra_pool]
                creditors.append(_weighted_pick(extra_pool, extra_weights))

        for creditor in sorted(set(creditors)):
            creditor_region = region_by_iso3.get(creditor, "Other")
            same_region_factor = 1.28 if creditor_region == debtor_region else 1.0
            hub_strength = HUB_STRENGTH.get(creditor, 1.0)
            region_factor = REGION_INTENSITY.get(debtor_region, 0.9)
            base_random = float(_rng.uniform(280.0, 6200.0))
            base = base_random * hub_strength * same_region_factor * region_factor
            corridors.append((debtor, creditor, round(base, 1)))

    # Add creditor-to-creditor links (global finance core).
    for i, src in enumerate(hubs):
        for tgt in hubs[i + 1 :]:
            src_region = region_by_iso3.get(src, "Other")
            tgt_region = region_by_iso3.get(tgt, "Other")
            p = 0.40 if src_region == tgt_region else 0.28
            if _rng.random() < p:
                strength = HUB_STRENGTH.get(src, 1.0) * HUB_STRENGTH.get(tgt, 1.0)
                base = float(_rng.uniform(1800.0, 16000.0) * strength)
                corridors.append((src, tgt, round(base, 1)))

    return corridors


def generate_debt_rows() -> pd.DataFrame:
    """Return synthetic DEBT flows as a DataFrame. No file I/O."""
    debt_corridors = _build_debt_corridors()

    rows = []
    for i, (src, tgt, base) in enumerate(debt_corridors):
        for year in range(1990, 2025):
            year_factor = 1 + (year - 1990) * 0.026
            noise = 0.82 + _rng.random() * 0.36
            value = max(10.0, round(base * year_factor * noise, 1))
            rows.append(
                {
                    "flow_id": f"debt_{i}_{year}",
                    "source_country": src,
                    "target_country": tgt,
                    "year": year,
                    "value_usd": value,
                    "flow_type": "DEBT",
                }
            )
    df = pd.DataFrame(rows)
    df["year"] = df["year"].astype(int)
    df["value_usd"] = df["value_usd"].astype(float)
    return df


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = generate_debt_rows()
    df.to_parquet(OUTPUT_DIR / "flows.parquet", index=False)
    print(
        f"✓ flows.parquet (DEBT only): {len(df)} rows → {OUTPUT_DIR / 'flows.parquet'}"
    )
