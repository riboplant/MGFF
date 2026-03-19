from fastapi import APIRouter, Query
from typing import Optional
from services import db, cache

router = APIRouter()


@router.get("/flows")
def get_flows(
    flow_type: Optional[str] = Query(None),
    year_from: Optional[int] = Query(None),
    year_to: Optional[int] = Query(None),
    source: Optional[str] = Query(None),
    target: Optional[str] = Query(None),
    limit: int = Query(500, le=2000),
):
    key = cache.cache_key("flows", flow_type, year_from, year_to, source, target, limit)
    cached = cache.get(key)
    if cached is not None:
        return cached

    conditions = []
    params = []
    scope_conditions = []
    scope_params = []
    if flow_type:
        conditions.append("flow_type = ?")
        params.append(flow_type)
        scope_conditions.append("flow_type = ?")
        scope_params.append(flow_type)
    if year_from:
        conditions.append("year >= ?")
        params.append(year_from)
    if year_to:
        conditions.append("year <= ?")
        params.append(year_to)
    if source:
        conditions.append("source_country = ?")
        params.append(source)
        scope_conditions.append("source_country = ?")
        scope_params.append(source)
    if target:
        conditions.append("target_country = ?")
        params.append(target)
        scope_conditions.append("target_country = ?")
        scope_params.append(target)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    scope_where = f"WHERE {' AND '.join(scope_conditions)}" if scope_conditions else ""

    flows = db.query(
        f"SELECT flow_id, source_country, target_country, year, value_usd, flow_type "
        f"FROM flows {where} ORDER BY value_usd DESC LIMIT ?",
        params + [limit],
    )

    year_range = db.query(
        f"SELECT MIN(year) AS min_year, MAX(year) AS max_year FROM flows {scope_where}",
        scope_params,
    )[0]

    if year_range["min_year"] is None or year_range["max_year"] is None:
        year_range = db.query(
            "SELECT MIN(year) AS min_year, MAX(year) AS max_year FROM flows"
        )[0]

    result = {
        "flows": flows,
        "total": len(flows),
        "metadata": {
            "year_range": [int(year_range["min_year"]), int(year_range["max_year"])]
        },
    }
    cache.set(key, result)
    return result
