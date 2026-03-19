import os
import duckdb
from threading import Lock

_conn: duckdb.DuckDBPyConnection | None = None
_conn_lock = Lock()
_query_lock = Lock()


def _init_connection() -> duckdb.DuckDBPyConnection:
    conn = duckdb.connect(database=":memory:")
    flows_path = os.getenv("FLOWS_PATH", "./data/processed/flows.parquet")
    countries_path = os.getenv("COUNTRIES_PATH", "./data/processed/countries.parquet")
    conn.execute(
        f"CREATE OR REPLACE VIEW flows AS SELECT * FROM read_parquet('{flows_path}')"
    )
    conn.execute(
        f"CREATE OR REPLACE VIEW countries AS SELECT * FROM read_parquet('{countries_path}')"
    )
    return conn


def get_connection() -> duckdb.DuckDBPyConnection:
    global _conn
    if _conn is None:
        with _conn_lock:
            if _conn is None:
                _conn = _init_connection()
    return _conn


def query(sql: str, params: list | None = None) -> list[dict]:
    conn = get_connection()
    with _query_lock:
        if params:
            result = conn.execute(sql, params).fetchdf()
        else:
            result = conn.execute(sql).fetchdf()
    return result.to_dict(orient="records")


def reset() -> None:
    """Destroy the singleton connection so the next call to get_connection() reloads Parquet."""
    global _conn
    with _conn_lock:
        if _conn is not None:
            _conn.close()
        _conn = None
