import os
import pandas as pd

class DataLoader:
    def __init__(self, dataset_dir: str = "dataset"):
        self.dataset_dir = dataset_dir
        self.users = self._load_csv("users.csv", index_col="user_id")
        self.groups = self._load_csv("groups.csv", index_col="group_id")
        self.group_members = self._load_csv("group_members.csv")
        self.business_accounts = self._load_csv("business_accounts.csv", index_col="business_id")
        self.user_business_history = self._load_csv("user_business_history.csv")
        self.daily_notification_summary = self._load_csv("daily_notification_summary.csv")
        self.message_history = self._load_csv("message_history.csv", index_col="message_id")
        self.message_events = self._load_csv("message_events.csv")
        self.images = self._load_csv("images.csv", index_col="image_id")
        self.voice_notes = self._load_csv("voice_notes.csv", index_col="voice_note_id")
        self.sample_messages = self._load_csv("sample_messages.csv")
        self.messages = self._load_csv("messages.csv")

    def _load_csv(self, filename: str, index_col=None) -> pd.DataFrame:
        path = os.path.join(self.dataset_dir, filename)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing required dataset file: {path}")
        df = pd.read_csv(path)
        
        # Convert true/false strings to boolean
        for col in df.columns:
            if df[col].dtype == object:
                # Need to fillna so lower() doesn't fail on numeric or nan
                mask = df[col].notna() & df[col].apply(lambda x: isinstance(x, str))
                if mask.any():
                    str_vals = df.loc[mask, col].str.lower()
                    if (str_vals.isin(['true', 'false'])).all():
                        df[col] = df[col].map({'true': True, 'false': False, 'True': True, 'False': False})

        if index_col:
            df.set_index(index_col, inplace=True)
        return df

    def get_user_group_membership(self, user_id: str, group_id: str) -> dict:
        if self.group_members.empty:
            return {}
        subset = self.group_members[(self.group_members['user_id'] == user_id) & (self.group_members['group_id'] == group_id)]
        if not subset.empty:
            return subset.iloc[0].to_dict()
        return {}

    def get_user_business_history(self, user_id: str, business_id: str) -> dict:
        if self.user_business_history.empty:
            return {}
        subset = self.user_business_history[(self.user_business_history['user_id'] == user_id) & (self.user_business_history['business_id'] == business_id)]
        if not subset.empty:
            return subset.iloc[0].to_dict()
        return {}
