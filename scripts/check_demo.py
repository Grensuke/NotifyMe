"""Smoke-test the loopback demo. Writes two synthetic history entries."""

import re
import sys

import httpx


def check(client):
    def get(path):
        return client.get(path).raise_for_status()

    if get("/health").json() != {"status": "ok", "live": False}:
        raise RuntimeError("Run this check with live inference disabled")
    page = get("/").text
    for kind in ("js", "css"):
        asset = re.search(rf'["\'](\./assets/[^"\']+\.{kind})["\']', page)
        assert asset and get(asset[1]).content, f"Missing built {kind} asset"

    rows = get("/demo.json").json()["messages"]
    assert len(rows) == len({row["message_id"] for row in rows}) == 110
    before = get("/api/v1/analytics").json()["routed"]
    messages = [
        {"contact": "business_003", "user": user, "text": "Weekend discount on notebooks."}
        for user in ("u_001", "u_002")
    ]
    response = client.post("/api/v1/route/batch", json={"messages": messages})
    assert [row["action"] for row in response.raise_for_status().json()] == ["mute", "digest"]
    assert get("/api/v1/analytics").json()["routed"] == min(1000, before + 2)
    assert [row["action"] for row in get("/api/v1/history").json()[:2]] == ["digest", "mute"]
    print("Dashboard assets, 110 messages, batch routing and history verified.")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=30, trust_env=False) as client:
        check(client)
