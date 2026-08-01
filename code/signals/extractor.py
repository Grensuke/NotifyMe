import pandas as pd

class SignalExtractor:
    def __init__(self, data_loader):
        self.data_loader = data_loader

    def extract(self, message: dict, parsed_text: str, category: str) -> dict:
        """
        Builds one structured signal object per message by joining contextual data.
        """
        user_id = message.get("user_id")
        signal = {
            "message_id": message.get("message_id"),
            "conversation_type": message.get("conversation_type"),
            "parsed_text": parsed_text,
            "media_category": category,
            "forwarded_count": message.get("forwarded_count", 0),
            "user_context": {},
            "group_context": {},
            "business_context": {}
        }

        # 1. User Context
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

        # 2. Group Context
        group_id = message.get("group_id")
        if group_id and pd.notna(group_id) and group_id != "":
            signal["group_context"]["group_id"] = group_id
            groups_df = self.data_loader.groups
            if group_id in groups_df.index:
                group = groups_df.loc[group_id]
                signal["group_context"]["type"] = group.get("group_type")
            
            # User-specific group mute state and role
            gm = self.data_loader.get_user_group_membership(user_id, group_id)
            if gm:
                signal["group_context"]["user_role"] = gm.get("role")
                signal["group_context"]["group_muted_by_user"] = gm.get("group_muted_by_user", False)
            else:
                signal["group_context"]["group_muted_by_user"] = False

        # 3. Business Context
        business_id = message.get("business_id")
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

            # User-specific business history
            ubh = self.data_loader.get_user_business_history(user_id, business_id)
            if ubh:
                signal["business_context"]["allows_promotions"] = bool(ubh.get("allows_promotions", True))
                signal["business_context"]["past_interaction"] = True
            else:
                signal["business_context"]["allows_promotions"] = True
                signal["business_context"]["past_interaction"] = False

        return signal
