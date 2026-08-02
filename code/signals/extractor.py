import pandas as pd

class SignalExtractor:
    def __init__(self, data_loader):
        self.data_loader = data_loader

    def extract(self, message: dict, parsed_text: str, category: str) -> dict:
        """
        Builds one structured signal object per message by joining contextual data.
        """
        user_id = message.get("user_id")
        sender_id = message.get("sender_user_id")
        group_id = message.get("group_id")
        business_id = message.get("business_id")

        signal = {
            "message_id": message.get("message_id"),
            "user_id": user_id,                         # Expose for @mention guardrail
            "created_at": message.get("created_at", ""),
            "conversation_type": message.get("conversation_type"),
            "parsed_text": parsed_text,
            "media_category": category,
            "forwarded_count": message.get("forwarded_count", 0),
            "user_context": {},
            "group_context": {},
            "business_context": {},
            "sender_behavior": {}
        }

        # ── 1. User Context ──────────────────────────────────────────────
        users_df = self.data_loader.users
        if user_id in users_df.index:
            user = users_df.loc[user_id]
            signal["user_context"] = {
                "do_not_disturb_window": user.get("do_not_disturb_window"),
                "engagement_level": {
                    "opened_30d": int(user.get("messages_opened_30d", 0)),
                    "replied_30d": int(user.get("messages_replied_30d", 0)),
                    "dismissed_30d": int(user.get("notifications_dismissed_30d", 0)),
                    "reported_30d": int(user.get("messages_reported_30d", 0))
                }
            }

        # Notification load today
        dns_df = self.data_loader.daily_notification_summary
        today_dns = dns_df[dns_df['user_id'] == user_id]
        if not today_dns.empty:
            today_dns = today_dns.iloc[0]
            signal["user_context"]["notifications_today"] = int(today_dns.get("notifications_sent", 0))
        else:
            signal["user_context"]["notifications_today"] = 0

        # ── 2. Group Context ─────────────────────────────────────────────
        if group_id and pd.notna(group_id) and group_id != "":
            signal["group_context"]["group_id"] = group_id
            groups_df = self.data_loader.groups
            if group_id in groups_df.index:
                group = groups_df.loc[group_id]
                signal["group_context"]["type"] = group.get("group_type")

            gm = self.data_loader.get_user_group_membership(user_id, group_id)
            if gm:
                signal["group_context"]["user_role"] = gm.get("role")
                signal["group_context"]["group_muted_by_user"] = gm.get("group_muted_by_user", False)
            else:
                signal["group_context"]["group_muted_by_user"] = False

        # ── 3. Business Context ──────────────────────────────────────────
        if business_id and pd.notna(business_id) and business_id != "":
            signal["business_context"]["business_id"] = business_id
            biz_df = self.data_loader.business_accounts
            if business_id in biz_df.index:
                biz = biz_df.loc[business_id]
                signal["business_context"].update({
                    "verified": bool(biz.get("verified", False)),
                    "official_domain": str(biz.get("official_domain", "")),
                    "domain_used_by_sender": str(biz.get("domain_used_by_sender", "")),
                    "user_reports_30d": int(biz.get("user_reports_30d", 0))
                })

            ubh = self.data_loader.get_user_business_history(user_id, business_id)
            if ubh:
                signal["business_context"]["allows_promotions"] = bool(ubh.get("allows_promotions", True))
                signal["business_context"]["past_interaction"] = True
                signal["business_context"]["interaction_count"] = int(ubh.get("interaction_count", 0)) if "interaction_count" in ubh else 1
            else:
                signal["business_context"]["allows_promotions"] = True
                signal["business_context"]["past_interaction"] = False
                signal["business_context"]["interaction_count"] = 0

        # ── 4. Sender Behavior Aggregation (NEW) ─────────────────────────
        # Gives LLM real statistics about how this user typically reacts
        # to this exact sender — critical for audio/image with no text.
        events_df = self.data_loader.message_events
        history_df = self.data_loader.message_history

        try:
            if sender_id and pd.notna(sender_id) and sender_id != "" and not history_df.empty:
                sender_msgs = history_df[
                    (history_df['user_id'] == user_id) &
                    (history_df['sender_user_id'] == sender_id)
                ]
                if not sender_msgs.empty:
                    sender_ids = sender_msgs.index.tolist()
                    sender_events = events_df[events_df['message_id'].isin(sender_ids)]
                    n = len(sender_msgs)
                    signal["sender_behavior"] = {
                        "total_messages_from_sender": n,
                        "open_rate": round(float(sender_events['message_opened'].mean()), 2) if not sender_events.empty else 0.0,
                        "reply_rate": round(float(sender_events['message_replied'].mean()), 2) if not sender_events.empty else 0.0,
                        "mute_rate": round(float(sender_events['muted_after_message'].mean()), 2) if not sender_events.empty else 0.0,
                        "report_rate": round(float(sender_events['message_reported'].mean()), 2) if not sender_events.empty else 0.0,
                    }

            elif group_id and pd.notna(group_id) and group_id != "" and not history_df.empty:
                group_msgs = history_df[
                    (history_df['user_id'] == user_id) &
                    (history_df['group_id'] == group_id)
                ]
                if not group_msgs.empty:
                    group_ids = group_msgs.index.tolist()
                    group_events = events_df[events_df['message_id'].isin(group_ids)]
                    n = len(group_msgs)
                    signal["sender_behavior"] = {
                        "total_messages_from_group": n,
                        "open_rate": round(float(group_events['message_opened'].mean()), 2) if not group_events.empty else 0.0,
                        "reply_rate": round(float(group_events['message_replied'].mean()), 2) if not group_events.empty else 0.0,
                        "mute_rate": round(float(group_events['muted_after_message'].mean()), 2) if not group_events.empty else 0.0,
                        "report_rate": round(float(group_events['message_reported'].mean()), 2) if not group_events.empty else 0.0,
                    }
        except Exception:
            pass  # Graceful fallback — sender_behavior stays {}

        return signal
