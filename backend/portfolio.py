"""Build a self-contained portfolio page using only fictional input records."""

import json
import subprocess

import pandas as pd
from data_loader import ROOT, DataLoader

from .demo import PROFILES, make_input, snapshot


class PortfolioData(DataLoader):
    """Use the loader's conversation lookup without opening any participant files."""

    def __init__(self):
        self.users = {user: {"do_not_disturb_window": "22:00-06:00"} for user in PROFILES}
        self.users.update(
            {
                "u_041": {"demo_name": "Unknown sender"},
                "u_046": {"demo_name": "Nina Shah"},
                "u_047": {"demo_name": "Kabir Joshi"},
            }
        )
        self.groups = {
            "group_001": {"group_name": "Family group"},
            "group_002": {"group_name": "The Reading Room"},
        }
        self.businesses = {
            "business_003": {
                "display_name": "Harbor Books",
                "verified": 1,
                "official_domain": "books.example",
                "domain_used_by_sender": "books.example",
            }
        }
        self.relationships = {
            (user, "business_003"): {"allows_promotions": i, "activity_count_180d": 3}
            for i, user in enumerate(PROFILES)
        }
        self.daily = {}
        self.members = {("u_001", "group_001"): {"group_muted_by_user": 1}}
        self.history = {
            ("u_001", "personal", "u_047"): [
                {
                    "message_id": "prior_pickup",
                    "message_text": "Can you pick up the prints from the studio on Friday?",
                    "created_at": "2026-07-10 09:30",
                    "message_opened": 1,
                    "message_replied": 1,
                    "notification_dismissed": 0,
                    "muted_after_message": 0,
                    "message_reported": 0,
                }
            ]
        }
        entries = [
            (
                "31 09:24",
                "group_001",
                "@u_001 can you pick up the spare keys on your way back?",
            ),
            (
                "31 09:16",
                "u_046",
                "Can you call me now? The interview panel is ready early.",
            ),
            (
                "30 17:12",
                "u_047",
                "Can you pick up the prints from the studio on Monday?",
            ),
            ("29 12:30", "group_002", "Sunday’s book club is moving to the courtyard."),
            (
                "28 10:45",
                "u_046",
                "I added the meeting notes to the team folder. No rush.",
            ),
            ("26 18:15", "u_047", "The photos from our hike are in the shared album."),
            (
                "25 13:40",
                "business_003",
                "Save 25% on your next order with this weekend offer.",
            ),
            (
                "22 07:52",
                "u_041",
                "Your account will be blocked. Send your OTP to renew access.",
            ),
        ]
        self.messages = pd.DataFrame(
            [
                {
                    **make_input(f"story_{i}", text, "u_001", contact),
                    "created_at": "2026-07-" + date,
                }
                for i, (date, contact, text) in enumerate(entries)
            ]
        ).fillna("")


def portfolio():
    return {**snapshot(PortfolioData()), "fictional": True}


if __name__ == "__main__":
    subprocess.run(
        ["node", "standalone.mjs", "--portfolio"],
        cwd=ROOT / "frontend",
        input=json.dumps(portfolio()).encode(),
        check=True,
    )
