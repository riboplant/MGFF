"""
Maps IMF DOTS area codes to ISO3.

The IMF uses its own area codes. Most overlap with ISO 3166-1 alpha-2,
but some are non-standard (aggregates, territories). Non-resolvable codes
are simply absent from this dict — callers should drop those rows.

Source: http://dataservices.imf.org/REST/SDMX_JSON.svc/CodeList/CL_AREA_DOT
"""
import pycountry


def _build_map() -> dict:
    """Auto-build ISO2 → ISO3 map from pycountry, then add IMF-specific overrides."""
    m: dict = {}
    for c in pycountry.countries:
        m[c.alpha_2] = c.alpha_3

    # Kosovo: IMF uses "XK" (same as EU/WB convention)
    m["XK"] = "XKX"  # Kosovo — not an official ISO3, use XKX (common convention)

    return m


IMF_TO_ISO3: dict = _build_map()


def resolve_imf(imf_code: str):
    """Return ISO3 for an IMF area code, or None if it cannot be resolved."""
    if not imf_code:
        return None
    return IMF_TO_ISO3.get(imf_code)
