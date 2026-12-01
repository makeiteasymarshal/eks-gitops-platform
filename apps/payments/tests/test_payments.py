from fastapi.testclient import TestClient

from app import main


def client() -> TestClient:
    return TestClient(main.app)


def test_healthz():
    r = client().get("/healthz")
    assert r.status_code == 200
    assert r.json()["service"] == "payments"


def test_create_payment():
    r = client().post("/payments", json={"order_id": "o-1", "amount": 499.0})
    assert r.status_code == 201
    assert r.json()["status"] == "CAPTURED"


def test_rejects_negative_amount():
    r = client().post("/payments", json={"order_id": "o-1", "amount": -1})
    assert r.status_code == 422


def test_failure_injection(monkeypatch):
    monkeypatch.setattr(main, "FAILURE_RATE", 1.0)
    r = client().post("/payments", json={"order_id": "o-1", "amount": 10})
    assert r.status_code == 503


def test_metrics_exposed():
    c = client()
    c.get("/healthz")
    body = c.get("/metrics").text
    assert "http_requests_total" in body
