from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_weights_sum_to_one():
    w = client.get("/config").json()["weights"]
    assert abs(sum(w.values()) - 1.0) < 1e-9
