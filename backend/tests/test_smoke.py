import pytest
from fastapi.testclient import TestClient
import os
import sys

# Ensure backend/ is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Point to test data
os.environ["FLOWS_PATH"] = os.path.join(
    os.path.dirname(__file__), "../../backend/data/processed/flows.parquet"
)
os.environ["COUNTRIES_PATH"] = os.path.join(
    os.path.dirname(__file__), "../../backend/data/processed/countries.parquet"
)

from main import app  # noqa: E402

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_flows_returns_200():
    response = client.get("/api/flows")
    assert response.status_code == 200
    data = response.json()
    assert "flows" in data
    assert "total" in data
    assert "metadata" in data
    assert len(data["metadata"]["year_range"]) == 2


def test_flows_filter_by_type():
    response = client.get("/api/flows?flow_type=FDI&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert all(f["flow_type"] == "FDI" for f in data["flows"])


def test_country_usa_returns_200():
    response = client.get("/api/countries/USA")
    assert response.status_code == 200
    data = response.json()
    assert data["iso3"] == "USA"
    assert "summary" in data
    assert len(data["summary"]["top_partners"]) > 0
    first_partner = data["summary"]["top_partners"][0]
    assert "iso3" in first_partner
    assert "total_value" in first_partner


def test_country_not_found():
    response = client.get("/api/countries/ZZZ")
    assert response.status_code == 404


def test_countries_list_returns_200():
    response = client.get("/api/countries")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    first = data[0]
    assert "iso3" in first
    assert "flag_emoji" in first
    assert "iso2" in first


def test_countries_list_is_sorted_by_name():
    response = client.get("/api/countries")
    assert response.status_code == 200
    data = response.json()
    names = [c["name"] for c in data]
    assert names == sorted(names)


def test_reload_endpoint():
    response = client.post("/api/admin/reload")
    assert response.status_code == 200
    assert response.json() == {"status": "reloaded"}
