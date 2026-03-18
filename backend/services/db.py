import os
import duckdb
from pathlib import Path

_conn: duckdb.DuckDBPyConnection | None = None


def get_connection() -> duckdb.DuckDBPyConnection:
    global _conn
    if _conn is None:
        _conn = duckdb.connect(database=":memory:")
        flows_path = os.getenv("FLOWS_PATH", "./data/processed/flows.parquet")
        countries_path = os.getenv("COUNTRIES_PATH", "./data/processed/countries.parquet")
        _conn.execute(
            f"CREATE VIEW flows AS SELECT * FROM read_parquet('{flows_path}')"
        )
        _conn.execute(
            f"CREATE VIEW countries AS SELECT * FROM read_parquet('{countries_path}')"
        )
    return _conn


def query(sql: str, params: list | None = None) -> list[dict]:
    conn = get_connection()
    if params:
        result = conn.execute(sql, params).fetchdf()
    else:
        result = conn.execute(sql).fetchdf()
    return result.to_dict(orient="records")


def reset() -> None:
    """Destroy the singleton connection so the next call to get_connection() reloads Parquet."""
    global _conn
    _conn = None
