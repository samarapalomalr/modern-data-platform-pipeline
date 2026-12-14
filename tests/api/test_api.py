"""Testes da API com o TestClient do FastAPI sobre o pipeline de amostra."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="module")
def client(sample_settings):
    import os

    os.environ["MDP_STORAGE_DIR"] = str(sample_settings.storage_dir)
    from api import routes
    from api.main import app

    routes.facts.cache_clear()
    yield TestClient(app)
    routes.facts.cache_clear()


def test_health(client):
    body = client.get("/api/v1/health").json()
    assert body["data_ready"] and body["orders_loaded"] == 300


def test_kpis_and_monthly(client):
    k = client.get("/api/v1/kpis").json()
    assert k["current"]["orders"] > 0 and "delta" in k
    assert isinstance(client.get("/api/v1/sales/monthly").json(), list)


def test_orders_pagination(client):
    page = client.get("/api/v1/orders", params={"limit": 5, "offset": 0}).json()
    assert page["limit"] == 5 and len(page["items"]) <= 5 and page["total"] >= len(page["items"])


def test_invalid_month_is_rejected(client):
    assert client.get("/api/v1/kpis", params={"start": "2018/01"}).status_code == 422


def test_not_found(client):
    assert client.get("/api/v1/orders/nao-existe").status_code == 404


def test_quality_and_runs(client):
    assert client.get("/api/v1/quality").json()["summary"]["failed"] == 0
    assert client.get("/api/v1/pipeline/runs").json()[0]["status"] == "success"
