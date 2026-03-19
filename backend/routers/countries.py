import math
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from services import db, cache


def _safe(value) -> float:
    """Return 0.0 for None or NaN (SUM of empty set)."""
    if value is None:
        return 0.0
    f = float(value)
    return 0.0 if math.isnan(f) else f


router = APIRouter()


@router.get("/countries")
def list_countries():
    key = cache.cache_key("all_countries")
    cached = cache.get(key)
    if cached is not None:
        return cached
    result = db.query("SELECT * FROM countries ORDER BY name")
    cache.set(key, result)
    return result


@router.get("/countries/{iso3}")
def get_country(iso3: str, flow_type: Optional[str] = Query("FDI")):
    key = cache.cache_key("country", iso3, flow_type)
    cached = cache.get(key)
    if cached is not None:
        return cached

    countries = db.query("SELECT * FROM countries WHERE iso3 = ?", [iso3])
    if not countries:
        raise HTTPException(status_code=404, detail=f"Country {iso3} not found")

    country = countries[0]

    # Top 5 partners by total value across all years for given flow_type
    partners = db.query(
        """
        SELECT
            CASE WHEN source_country = ? THEN target_country ELSE source_country END AS partner,
            SUM(value_usd) AS total_value
        FROM flows
        WHERE (source_country = ? OR target_country = ?) AND flow_type = ?
        GROUP BY partner
        ORDER BY total_value DESC
        LIMIT 5
        """,
        [iso3, iso3, iso3, flow_type],
    )

    inbound = db.query(
        "SELECT SUM(value_usd) AS total FROM flows WHERE target_country = ? AND flow_type = ?",
        [iso3, flow_type],
    )
    outbound = db.query(
        "SELECT SUM(value_usd) AS total FROM flows WHERE source_country = ? AND flow_type = ?",
        [iso3, flow_type],
    )

    result = {
        **country,
        "summary": {
            "top_partners": [
                {
                    "iso3": p["partner"],
                    "total_value": _safe(p["total_value"]),
                }
                for p in partners
            ],
            "top_flow_type": flow_type,
            "total_inbound_usd": _safe(inbound[0]["total"]),
            "total_outbound_usd": _safe(outbound[0]["total"]),
        },
    }
    cache.set(key, result)
    return result
