import csv
import json

import pytest
from data_loader import ROOT
from evaluation.main import score


@pytest.mark.parametrize("mode", ["offline", "llm", "retrieval", "hybrid"])
def test_saved_metrics_match_predictions(mode):
    directory = ROOT / "benchmarks"
    with (directory / "scenarios.csv").open(encoding="utf-8") as handle:
        cases = list(csv.DictReader(handle))
    with (directory / "comparison" / f"{mode}.csv").open(encoding="utf-8") as handle:
        predictions = list(csv.DictReader(handle))
    report = json.loads((directory / "comparison" / f"{mode}.json").read_text())
    observed = score(cases, predictions)
    for key in ("n", "accuracy", "macro_f1", "confusion", "action_errors", "critical_errors"):
        assert observed[key] == report[key]


def test_snapshot_matches_current_engine(data):
    from backend.demo import snapshot

    current = snapshot(data)
    assert sorted(r["message_id"] for r in current["messages"]) == sorted(data.messages.message_id)
    path = ROOT / "frontend/public/demo.json"
    if not path.exists():
        return  # A fresh checkout serves the snapshot directly from FastAPI.
    recorded = json.loads(path.read_text(encoding="utf-8"))
    for run in (recorded, current):
        for entry in run["messages"]:
            entry.pop("latency_ms")
        for example in run["examples"]:
            for entry in example["results"]:
                entry.pop("latency_ms")
    assert recorded == current
