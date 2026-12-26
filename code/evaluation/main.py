"""Measure the project-authored scenarios separately from the submission."""

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from dotenv import load_dotenv
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_loader import ROOT, DataLoader
from main import write_predictions
from router import Router

LABELS = ["notify", "digest", "mute"]


def score(cases, predictions):
    expected = {c["message_id"]: c for c in cases}
    actual = {p["message_id"]: p for p in predictions}
    if (
        not expected
        or len(expected) != len(cases)
        or len(actual) != len(predictions)
        or expected.keys() != actual.keys()
    ):
        raise ValueError("Expected exactly one prediction per evaluation ID")
    truth = [x["action"] for x in cases]
    ordered = [actual[k] for k in expected]
    pred = [x["action"] for x in ordered]
    report = classification_report(truth, pred, labels=LABELS, output_dict=True, zero_division=0)
    misses = [
        k
        for k, c in expected.items()
        if (c["action"] == "notify" and actual[k]["action"] == "mute")
        or (c["message_type"] in ("scam", "spam") and actual[k]["action"] == "notify")
    ]
    return {
        "n": len(cases),
        "accuracy": accuracy_score(truth, pred),
        "type_accuracy": accuracy_score(
            [c["message_type"] for c in cases], [p["message_type"] for p in ordered]
        ),
        "macro_f1": report["macro avg"]["f1-score"],
        "classes": {k: report[k] for k in LABELS},
        "confusion_order": LABELS,
        "confusion": confusion_matrix(truth, pred, labels=LABELS).tolist(),
        "critical_errors": misses,
        "action_errors": [k for k, c in expected.items() if actual[k]["action"] != c["action"]],
        "scams_muted": sum(
            c["message_type"] == "scam" and actual[k]["action"] == "mute"
            for k, c in expected.items()
        ),
        "scams_total": sum(c["message_type"] == "scam" for c in cases),
    }


def scenario(case):
    contact = case["contact"]
    kind, field = {
        "u": ("personal", "sender_user_id"),
        "business": ("business", "business_id"),
        "group": ("group", "group_id"),
    }[contact.split("_")[0]]
    return {
        "message_id": case["message_id"],
        "user_id": case["user_id"],
        "message_text": case["message_text"],
        "created_at": "2026-08-01 13:00",
        "conversation_type": kind,
        field: contact,
    }


class SyntheticContext(DataLoader):
    """Fictional context for comparing models without transmitting dataset records."""

    def __init__(self, cases):
        self.users = {c["user_id"]: {"do_not_disturb_window": "22:00-06:00"} for c in cases}
        self.businesses = {
            c["contact"]: {
                "verified": 1,
                "official_domain": "example.org",
                "domain_used_by_sender": "example.org",
            }
            for c in cases
            if c["contact"].startswith("business")
        }
        self.relationships = {
            ("u_001", "business_003"): {"activity_count_180d": 4, "allows_promotions": 0},
            ("u_002", "business_003"): {"activity_count_180d": 5, "allows_promotions": 1},
            ("u_001", "business_001"): {"activity_count_180d": 1, "allows_promotions": 0},
            ("u_010", "business_001"): {"activity_count_180d": 2, "allows_promotions": 1},
        }
        self.daily, self.members, self.history = {}, {}, {}
        for c in cases:
            key = self.key(scenario(c))
            if key in self.history:
                continue
            prior = {
                "personal": "Shared a reading list last month.",
                "group": "Meeting agenda for the club.",
                "business": "Weekend member discount and coupon.",
            }[key[1]]
            self.history[key] = [
                {
                    "message_id": f"past_{len(self.history)}",
                    "created_at": "2026-07-01",
                    "message_text": prior,
                    "message_opened": 1,
                    "message_replied": 0,
                    "notification_dismissed": 0,
                    "muted_after_message": 0,
                    "message_reported": 0,
                }
            ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", choices=["offline", "llm", "retrieval", "hybrid", "all"], default="offline"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "benchmarks" / "runs")
    parser.add_argument("--cases", type=Path, default=ROOT / "benchmarks" / "scenarios.csv")
    parser.add_argument("--synthetic-context", action="store_true")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    with args.cases.open(encoding="utf-8-sig") as handle:
        cases = list(csv.DictReader(handle))
    data = SyntheticContext(cases) if args.synthetic_context else DataLoader()
    inputs = [scenario(c) for c in cases]
    modes = ["offline", "llm", "retrieval", "hybrid"] if args.mode == "all" else [args.mode]
    for mode in modes:
        router = Router(data, mode)
        start = perf_counter()
        rows = router.run(inputs)
        elapsed = perf_counter() - start
        if any(r["source"] == "fallback" for r in rows):
            raise SystemExit(f"{mode} incomplete. Refusing to score provider failures.")
        stats = score(cases, rows)
        stats.update(
            mode=mode,
            context="synthetic" if args.synthetic_context else "dataset",
            sources=dict(Counter(r["source"] for r in rows)),
            seconds=round(elapsed, 4),
            calls=router.engine.calls,
            tokens=router.engine.tokens,
            estimated_usd=router.engine.cost,
            latency_ms_mean_p95=[
                round(float(x), 3)
                for x in (
                    np.mean([r["latency_ms"] for r in rows]),
                    np.percentile([r["latency_ms"] for r in rows], 95),
                )
            ],
            scenarios_sha256=hashlib.sha256(args.cases.read_bytes()).hexdigest(),
        )
        write_predictions(rows, args.out / f"{mode}.csv")
        (args.out / f"{mode}.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
