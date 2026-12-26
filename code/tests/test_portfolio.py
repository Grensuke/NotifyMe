from data_loader import DataLoader

from backend.portfolio import portfolio


def test_portfolio_uses_only_fictional_context(monkeypatch):
    def forbid_dataset(*args, **kwargs):
        raise AssertionError("Portfolio builds cannot read the challenge dataset")

    monkeypatch.setattr(DataLoader, "__init__", forbid_dataset)
    demo = portfolio()
    assert demo["fictional"] is True
    assert {r["action"] for r in demo["messages"]} == {"notify", "digest", "mute"}
    assert all(r["message_id"].startswith("story_") for r in demo["messages"])
    assert {r["evidence_message_ids"] for r in demo["messages"]} == {
        "none",
        "prior_pickup",
    }
    results = {e["name"]: [r["action"] for r in e["results"]] for e in demo["examples"]}
    assert results["Direct mention"] == ["notify", "digest"]
    assert results["Shopping offer"] == ["mute", "digest"]
    assert results["Suspicious link"] == ["mute", "mute"]
