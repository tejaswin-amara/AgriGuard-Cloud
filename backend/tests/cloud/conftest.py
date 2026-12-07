from __future__ import annotations

import pytest
from app.cloud.main import create_app
from app.cloud.repositories.dynamodb import DynamoRepository
from app.cloud.repositories.memory import MemoryRepository
from app.cloud.repositories.tables import ensure_tables
from cloud_helpers import ADMIN, make_settings
from fastapi.testclient import TestClient
from moto import mock_aws


@pytest.fixture(autouse=True)
def aws_env(monkeypatch):
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(k, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")


@pytest.fixture(params=["memory", "dynamodb"])
def repo(request):
    if request.param == "memory":
        yield MemoryRepository()
        return
    with mock_aws():
        s = make_settings(storage_backend="dynamodb")
        ensure_tables(s)
        yield DynamoRepository(s)


@pytest.fixture
def mem_repo() -> MemoryRepository:
    return MemoryRepository()


@pytest.fixture
def make_client(mem_repo):
    def _make(**kw) -> TestClient:
        return TestClient(
            create_app(make_settings(**kw), mem_repo), raise_server_exceptions=False
        )

    return _make


@pytest.fixture
def client(make_client) -> TestClient:
    return make_client()


@pytest.fixture
def farm_device(client):
    """A farm with one registered device; returns (farm_id, device_id, api_key)."""
    farm = client.post(
        "/api/v1/farms",
        json={"name": "North field", "crop": "rice", "lat": 17.4, "lon": 78.4},
        headers=ADMIN,
    )
    assert farm.status_code == 201, farm.text
    fid = farm.json()["farm_id"]
    dev = client.post(
        f"/api/v1/farms/{fid}/devices",
        json={"field": "A1", "interval_seconds": 10},
        headers=ADMIN,
    )
    assert dev.status_code == 201, dev.text
    d = dev.json()
    return fid, d["device_id"], d["api_key"]
