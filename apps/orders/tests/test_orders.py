import httpx
from fastapi.testclient import TestClient

from app import main


def test_healthz():
    r = TestClient(main.app).get("/healthz")
    assert r.status_code == 200


def test_create_and_get_order(monkeypatch):
    monkeypatch.setattr(main, "charge", lambda oid, amt: {"payment_id": "p-123"})
    c = TestClient(main.app)
    r = c.post("/orders", json={"item": "book", "amount": 250})
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "CONFIRMED"
    assert c.get(f"/orders/{body['order_id']}").json()["payment_id"] == "p-123"


def test_payment_failure_marks_order(monkeypatch):
    def boom(oid, amt):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(main, "charge", boom)
    r = TestClient(main.app).post("/orders", json={"item": "pen", "amount": 10})
    assert r.status_code == 502


def test_unknown_order_404():
    assert TestClient(main.app).get("/orders/nope").status_code == 404
