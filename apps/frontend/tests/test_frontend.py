from fastapi.testclient import TestClient

from app import main


def test_index_renders():
    r = TestClient(main.app).get("/")
    assert r.status_code == 200
    assert "EKS GitOps Shop" in r.text


def test_healthz():
    assert TestClient(main.app).get("/healthz").json()["service"] == "frontend"
