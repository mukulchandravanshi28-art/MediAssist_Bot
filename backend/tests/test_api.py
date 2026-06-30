from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_login_success():
    res = client.post("/login", json={"username": "nurse.priya", "password": "nurse"})
    assert res.status_code == 200
    assert res.json()["role"] == "nurse"
    assert "token" in res.json()


def test_collections():
    res = client.get("/collections/billing_executive")
    assert res.status_code == 200
    assert res.json()["collections"] == ["general", "billing"]
