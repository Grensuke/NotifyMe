import re
from datetime import datetime, time


def quiet_hours(timestamp, window):
    if not window:
        return False
    start, end = map(time.fromisoformat, window.split("-"))
    now = datetime.fromisoformat(timestamp).time()
    return start <= now < end if start <= end else now >= start or now < end


class SignalExtractor:
    def __init__(self, loader):
        self.data = loader

    def extract(self, message, text, category="unknown"):
        data = self.data
        user, kind, contact = data.key(message)
        timestamp = message["created_at"]
        date = timestamp[:10]
        profile = data.users[user]
        past = data.previous(message)
        behavior = {"count": len(past)}
        for name, field in [
            ("open", "message_opened"),
            ("reply", "message_replied"),
            ("dismiss", "notification_dismissed"),
            ("mute", "muted_after_message"),
            ("report", "message_reported"),
        ]:
            behavior[name + "_rate"] = (
                round(sum(int(r[field]) for r in past) / len(past), 3) if past else None
            )

        member = data.members.get((user, contact), {}) if kind == "group" else {}
        business = data.businesses.get(contact, {}) if kind == "business" else {}
        rel = data.relationships.get((user, contact), {}) if business else {}
        if rel.get("last_activity_at", "") > timestamp:
            rel = {}
        opted_out = rel.get("promotions_opted_out_at", "")
        return {
            "parsed_text": text,
            "category": category,
            "conversation": kind,
            "direct": bool(re.search(rf"(?<!\w)@{re.escape(user)}(?!\w)", text, re.I)),
            "quiet": quiet_hours(timestamp, profile["do_not_disturb_window"]),
            "notifications_today": data.daily.get((user, date), {}).get("notifications_sent"),
            "forwarded": int(message.get("forwarded_count", 0)),
            "group_muted": bool(member.get("group_muted_by_user", 0)),
            "verified": bool(business.get("verified", 0)),
            "domain_mismatch": bool(
                business
                and business["official_domain"].lower() != business["domain_used_by_sender"].lower()
            ),
            "reports": business.get("user_reports_30d", 0),
            "allows_promotions": (
                bool(rel["allows_promotions"]) and not (opted_out and opted_out <= timestamp)
            )
            if rel
            else None,
            "activity": rel.get("activity_count_180d", 0),
            "relationship": rel.get("why_user_knows_account", ""),
            "behavior": behavior,
        }
