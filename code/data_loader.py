from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUTS = "message_id user_id conversation_type group_id business_id sender_user_id created_at message_text media_type media_id forwarded_count".split()


class DataLoader:
    """Read only participant inputs. Sample labels never enter this class."""

    def __init__(self, dataset_dir=ROOT / "dataset"):
        self.root = Path(dataset_dir).resolve()

        def read(name):
            return pd.read_csv(self.root / f"{name}.csv", keep_default_na=False)

        def keyed(name, *keys):
            frame = read(name)
            indexed = frame.set_index(list(keys))
            if not indexed.index.is_unique:
                raise ValueError(f"Duplicate key in {name}")
            return indexed.to_dict("index")

        self.users = keyed("users", "user_id")
        self.groups = keyed("groups", "group_id")
        self.members = keyed("group_members", "user_id", "group_id")
        self.businesses = keyed("business_accounts", "business_id")
        self.relationships = keyed("user_business_history", "user_id", "business_id")
        self.daily = keyed("daily_notification_summary", "user_id", "date")
        self.files = {
            "image": keyed("images", "image_id"),
            "voice": keyed("voice_notes", "voice_note_id"),
        }
        self.messages = read("messages")[INPUTS]
        if not self.messages.message_id.is_unique or (self.messages.message_id == "").any():
            raise ValueError("Missing or duplicate input IDs")
        history = (
            read("message_history")
            .merge(read("message_events"), on=["user_id", "message_id"], how="left", validate="1:1")
            .fillna(0)
        )
        self.history = {}
        for row in history.sort_values("created_at", ascending=False).to_dict("records"):
            self.history.setdefault(self.key(row), []).append(row)

    @staticmethod
    def key(row):
        field = {"personal": "sender_user_id", "group": "group_id", "business": "business_id"}
        kind = row["conversation_type"]
        return row["user_id"], kind, row.get(field[kind], "")

    def previous(self, row):
        key = self.key(row)
        if not key[-1]:
            return []
        return [r for r in self.history.get(key, []) if r["created_at"] < row["created_at"]]

    def media_path(self, row):
        entry = self.files[row["media_type"]].get(row["media_id"])
        if not entry:
            raise FileNotFoundError("Unknown media ID")
        path = (self.root / entry["file_path"]).resolve()
        if not path.is_relative_to(self.root / "media") or not path.is_file():
            raise FileNotFoundError("Missing media")
        return path
