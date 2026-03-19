import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
import pytest


class TestIso2ToFlag:
    """Tests for iso2_to_flag — imported from build.py once it exists."""

    def test_us_flag(self):
        from build import iso2_to_flag

        assert iso2_to_flag("US") == "🇺🇸"

    def test_de_flag(self):
        from build import iso2_to_flag

        assert iso2_to_flag("DE") == "🇩🇪"

    def test_br_flag(self):
        from build import iso2_to_flag

        assert iso2_to_flag("BR") == "🇧🇷"

    def test_lowercase(self):
        from build import iso2_to_flag

        assert iso2_to_flag("us") == "🇺🇸"


class TestRemittanceInterpolation:
    """Tests for the interpolation/extrapolation in fetch_remittances."""

    def test_interpolate_between_snapshots(self):
        from fetchers.fetch_remittances import interpolate_years

        # snapshots at year 10 (value=100) and year 20 (value=200)
        result = interpolate_years({10: 100.0, 20: 200.0}, start=10, end=20)
        assert result[10] == pytest.approx(100.0)
        assert result[15] == pytest.approx(150.0)
        assert result[20] == pytest.approx(200.0)

    def test_extrapolate_flat_forward(self):
        from fetchers.fetch_remittances import extrapolate_flat

        result = extrapolate_flat(
            base_value=500.0, base_year=2021, target_years=[2022, 2023]
        )
        assert result[2022] == pytest.approx(500.0)
        assert result[2023] == pytest.approx(500.0)

    def test_extrapolate_backward_decay(self):
        from fetchers.fetch_remittances import extrapolate_backward

        # base 2010 = 100, rate = -0.02/year
        result = extrapolate_backward(
            base_value=100.0, base_year=2010, target_years=range(2008, 2011), rate=-0.02
        )
        # 2010 -> 100, 2009 -> 100 * 1.02 ≈ 102, 2008 -> 100 * 1.02^2 ≈ 104.04
        assert result[2010] == pytest.approx(100.0)
        assert result[2009] == pytest.approx(102.0, rel=1e-3)
        assert result[2008] == pytest.approx(104.04, rel=1e-3)


class TestFetchTradeSchema:
    """fetch_trade() output has correct columns and dtypes (offline)."""

    FLOW_COLS = [
        "flow_id",
        "source_country",
        "target_country",
        "year",
        "value_usd",
        "flow_type",
    ]

    def _make_sdmx_response(self, reporter_iso2: str) -> dict:
        """Minimal SDMX-JSON response fixture for one reporter, one partner, two years."""
        return {
            "CompactData": {
                "DataSet": {
                    "Series": [
                        {
                            "@INDICATOR": "TXG_FOB_USD",
                            "@COUNTERPART_AREA": "DE",
                            "Obs": [
                                {"@TIME_PERIOD": "2020", "@OBS_VALUE": "1000.5"},
                                {"@TIME_PERIOD": "2021", "@OBS_VALUE": "1200.0"},
                            ],
                        }
                    ]
                }
            }
        }

    def test_fetch_trade_returns_correct_schema(self):
        from fetchers.fetch_trade import fetch_trade
        from unittest.mock import MagicMock

        mock_session = MagicMock()
        mock_session.get.return_value.json.return_value = self._make_sdmx_response("US")

        df = fetch_trade(reporters=["US"], session=mock_session)
        for col in self.FLOW_COLS:
            assert col in df.columns, f"Missing column: {col}"
        assert pd.api.types.is_integer_dtype(df["year"])
        assert pd.api.types.is_float_dtype(df["value_usd"])
        assert df["flow_type"].iloc[0] == "TRADE_EXPORT"

    def test_fetch_trade_drops_unresolvable_partner(self):
        from fetchers.fetch_trade import fetch_trade
        from unittest.mock import MagicMock

        mock_session = MagicMock()
        # Partner "W00" is an IMF aggregate — not resolvable to ISO3
        mock_session.get.return_value.json.return_value = {
            "CompactData": {
                "DataSet": {
                    "Series": [
                        {
                            "@INDICATOR": "TXG_FOB_USD",
                            "@COUNTERPART_AREA": "W00",
                            "Obs": [{"@TIME_PERIOD": "2020", "@OBS_VALUE": "9999"}],
                        }
                    ]
                }
            }
        }
        df = fetch_trade(reporters=["US"], session=mock_session)
        assert len(df) == 0


class TestFetchFDISchema:
    """fetch_fdi() output has correct columns and dtypes (offline)."""

    FLOW_COLS = [
        "flow_id",
        "source_country",
        "target_country",
        "year",
        "value_usd",
        "flow_type",
    ]

    def _make_oecd_response(self) -> dict:
        """Minimal OECD SDMX-JSON response fixture."""
        return {
            "dataSets": [{"observations": {"0:0:1:0:0": [1500.0, 0]}}],
            "structure": {
                "dimensions": {
                    "observation": [
                        {
                            "id": "FLOW_TYPE",
                            "values": [{"id": "INFLOWS"}, {"id": "OUTFLOWS"}],
                        },
                        {"id": "REPORTING_COUNTRY", "values": [{"id": "US"}]},
                        {
                            "id": "PARTNER_COUNTRY",
                            "values": [{"id": "_T"}, {"id": "DE"}],
                        },
                        {"id": "SECTOR", "values": [{"id": "TOTAL"}]},
                        {"id": "TIME_PERIOD", "values": [{"id": "2020"}]},
                    ]
                }
            },
        }

    def test_fetch_fdi_returns_correct_schema(self):
        from fetchers.fetch_fdi import fetch_fdi
        from unittest.mock import MagicMock

        mock_session = MagicMock()
        mock_session.get.return_value.json.return_value = self._make_oecd_response()

        df = fetch_fdi(reporters=["US"], session=mock_session)
        for col in self.FLOW_COLS:
            assert col in df.columns, f"Missing column: {col}"
        if len(df) > 0:
            assert pd.api.types.is_integer_dtype(df["year"])
            assert pd.api.types.is_float_dtype(df["value_usd"])
            assert all(df["flow_type"] == "FDI")


class TestGenerateDebtRows:
    """generate_debt_rows() returns correct schema with only DEBT flow_type."""

    def test_returns_dataframe(self):
        from generate_synthetic import generate_debt_rows

        df = generate_debt_rows()
        assert isinstance(df, pd.DataFrame)

    def test_only_debt_rows(self):
        from generate_synthetic import generate_debt_rows

        df = generate_debt_rows()
        assert (df["flow_type"] == "DEBT").all()

    def test_year_range_1990_2024(self):
        from generate_synthetic import generate_debt_rows

        df = generate_debt_rows()
        assert df["year"].min() == 1990
        assert df["year"].max() == 2024

    def test_required_columns(self):
        from generate_synthetic import generate_debt_rows

        df = generate_debt_rows()
        for col in [
            "flow_id",
            "source_country",
            "target_country",
            "year",
            "value_usd",
            "flow_type",
        ]:
            assert col in df.columns
