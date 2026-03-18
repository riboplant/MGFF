import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
import pytest
from unittest.mock import patch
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
