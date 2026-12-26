"""Build the read-only dashboard from the same engine used by the CLI."""

import json

from data_loader import ROOT, DataLoader
from router import Router

EXAMPLES = [
    ("Shopping offer", "business_003", "Save 25% on your next order with this weekend offer."),
    ("Direct mention", "group_001", "@u_001 can you pick up the spare keys on your way back?"),
    ("Suspicious link", "u_041", "Your account will be blocked. Send your OTP to renew access."),
    ("Team update", "u_046", "I added the meeting notes to the team folder. No rush."),
]
PROFILES = ["u_001", "u_002"]


def make_input(key, text, user, contact):
    kind, field = {
        "u": ("personal", "sender_user_id"),
        "group": ("group", "group_id"),
        "business": ("business", "business_id"),
    }[contact.split("_")[0]]
    return {
        "message_id": key,
        "conversation_type": kind,
        "user_id": user,
        field: contact,
        "message_text": text,
        "created_at": "2026-08-01 13:00",
    }


def display(data, row, result):
    user, kind, contact = data.key(row)
    name = (
        data.groups.get(contact, {}).get("group_name")
        or data.businesses.get(contact, {}).get("display_name")
        or data.users.get(contact, {}).get("demo_name")
        or "Contact " + contact.removeprefix("u_")
    )
    return {
        **result,
        "name": name,
        "user": user,
        "created": row["created_at"],
        "media": row.get("media_type") or "text",
    }


def snapshot(data):
    rows = data.messages.sort_values("created_at", ascending=False).to_dict("records")
    router = Router(data)
    results = router.run(rows)
    messages = [display(data, row, result) for row, result in zip(rows, results)]
    examples = []
    for name, contact, text in EXAMPLES:
        pair = [make_input(f"sample-{u}", text, u, contact) for u in PROFILES]
        examples.append(
            {
                "name": name,
                "text": text,
                "contact": contact,
                "results": [display(data, m, p) for m, p in zip(pair, router.run(pair))],
            }
        )
    return {"messages": messages, "examples": examples}


if __name__ == "__main__":
    path = ROOT / "frontend" / "public" / "demo.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(
        json.dumps(snapshot(DataLoader()), ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
