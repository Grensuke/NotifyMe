import pytest
from fastapi.testclient import TestClient

from backend import main


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "LIVE", False)
    monkeypatch.setattr(main, "DB", tmp_path / "test.db")
    main.requests.clear()
    return TestClient(main.app)


def test_inbox_without_bundled_snapshot(client):
    response = client.get("/demo.json")
    assert response.status_code == 200
    assert len(response.json()["messages"]) == 110


def test_route_and_storage(client):
    item = {"text": "Weekend offer on furniture", "contact": "business_003"}
    res = client.post("/api/v1/route/batch", json={"messages": [item, dict(item, user="u_002")]})
    assert [m["action"] for m in res.json()] == ["mute", "digest"]
    assert client.get("/api/v1/analytics").json()["routed"] == 2
    history = client.get("/api/v1/history").json()
    assert len(history) == 2 and "furniture" not in str(history)


def test_rejections(client, monkeypatch):
    assert client.post("/api/v1/route", json={"text": " "}).status_code == 422
    assert client.post("/api/v1/route", json={"text": "Hi", "user": "unknown"}).status_code == 422
    files = {"file": ("sample.jpg", b"bad image", "image/jpeg")}
    assert client.post("/api/v1/route/media", files=files).status_code == 409
    monkeypatch.setattr(main, "LIVE", True)
    assert client.post("/api/v1/route/media", files=files).status_code == 415


def test_throttle(client):
    for _ in range(20):
        assert client.post("/api/v1/route", json={}).status_code == 422
    assert client.post("/api/v1/route", json={}).status_code == 429
