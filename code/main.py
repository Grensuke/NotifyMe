import argparse
import csv
import logging
from collections import Counter
from pathlib import Path

from data_loader import ROOT, DataLoader
from dotenv import load_dotenv
from router import Router

COLUMNS = "message_id action message_type reason confidence evidence_message_ids".split()


def write_predictions(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".csv.tmp")
    with temp.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description="Route the challenge dataset")
    parser.add_argument("--mode", choices=["hybrid", "offline"], default="hybrid")
    parser.add_argument("--output", type=Path, default=ROOT / "output.csv")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    data = DataLoader()
    router = Router(data, args.mode)
    rows = router.run(data.messages.to_dict("records"))
    print("Decision sources", dict(Counter(r["source"] for r in rows)))
    print("Media status", dict(Counter(r["media_status"] for r in rows)))
    if args.mode == "hybrid" and any(
        r["source"] in {"fallback", "unavailable"} or r["media_status"] in {"failed", "empty"}
        for r in rows
    ):
        raise SystemExit("Live run incomplete. Existing output preserved. Check provider access.")
    write_predictions(rows, args.output)
    print(f"Wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    main()
