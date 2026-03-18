import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fetchers.imf_iso_map import IMF_TO_ISO3, resolve_imf

def test_known_mappings():
    assert IMF_TO_ISO3["US"] == "USA"
    assert IMF_TO_ISO3["GB"] == "GBR"
    assert IMF_TO_ISO3["DE"] == "DEU"
    assert IMF_TO_ISO3["JP"] == "JPN"
    assert IMF_TO_ISO3["CN"] == "CHN"
    assert IMF_TO_ISO3["FR"] == "FRA"
    assert IMF_TO_ISO3["CA"] == "CAN"
    assert IMF_TO_ISO3["AU"] == "AUS"
    assert IMF_TO_ISO3["BR"] == "BRA"
    assert IMF_TO_ISO3["IN"] == "IND"

def test_aggregate_codes_not_present():
    """Aggregates like W00 (world) are NOT in the map — they get dropped."""
    assert "W00" not in IMF_TO_ISO3
    assert "1C_199" not in IMF_TO_ISO3

def test_resolve_imf_returns_iso3():
    assert resolve_imf("US") == "USA"
    assert resolve_imf("GB") == "GBR"

def test_resolve_imf_returns_none_for_unknown():
    assert resolve_imf("W00") is None
    assert resolve_imf("XYZ_UNKNOWN") is None
    assert resolve_imf("") is None
