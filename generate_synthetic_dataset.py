import os
import csv
import random
from datetime import datetime, timedelta

def generate():
    dataset_dir = "dataset"
    os.makedirs(dataset_dir, exist_ok=True)
    os.makedirs(os.path.join(dataset_dir, "media", "images"), exist_ok=True)
    os.makedirs(os.path.join(dataset_dir, "media", "audio"), exist_ok=True)

    # 1. users.csv
    with open(os.path.join(dataset_dir, "users.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "do_not_disturb_window", "messages_opened_30d", "messages_replied_30d", "notifications_dismissed_30d", "messages_reported_30d"])
        for i in range(1, 55):
            writer.writerow([f"user_{i:03d}", "22:00-07:00" if random.random() > 0.5 else "", random.randint(10, 100), random.randint(5, 50), random.randint(0, 20), random.randint(0, 5)])

    # 2. groups.csv
    with open(os.path.join(dataset_dir, "groups.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["group_id", "group_name", "group_type", "member_count", "admin_count", "created_at", "messages_30d"])
        for i in range(1, 24):
            writer.writerow([f"group_{i:03d}", f"Group {i}", random.choice(["family", "work", "school", "society"]), random.randint(5, 50), random.randint(1, 3), "2024-01-01T00:00:00Z", random.randint(50, 500)])

    # 3. group_members.csv
    with open(os.path.join(dataset_dir, "group_members.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["group_id", "user_id", "role", "joined_at", "messages_sent_30d", "messages_read_30d", "replies_sent_30d", "notifications_dismissed_30d", "group_muted_by_user"])
        for g in range(1, 24):
            for u in random.sample(range(1, 55), k=random.randint(5, 15)):
                writer.writerow([f"group_{g:03d}", f"user_{u:03d}", "member" if random.random() > 0.1 else "admin", "2024-01-01T00:00:00Z", random.randint(0, 50), random.randint(0, 100), random.randint(0, 20), random.randint(0, 10), "true" if random.random() > 0.7 else "false"])

    # 4. business_accounts.csv
    with open(os.path.join(dataset_dir, "business_accounts.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["business_id", "display_name", "brand_name", "category", "verified", "official_domain", "domain_used_by_sender", "account_age_days", "messages_sent_30d", "user_reports_30d", "domain_used_by_sender_age_days"])
        for i in range(1, 111):
            is_scam = random.random() > 0.8
            domain = f"business{i}.com"
            sender_domain = f"business{i}-secure.com" if is_scam else domain
            writer.writerow([f"biz_{i:03d}", f"Biz {i}", f"Brand {i}", "Retail", "true" if not is_scam else "false", domain, sender_domain, random.randint(100, 1000), random.randint(10, 1000), random.randint(10, 50) if is_scam else random.randint(0, 2), random.randint(5, 500)])

    # 5. user_business_history.csv
    with open(os.path.join(dataset_dir, "user_business_history.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "business_id", "why_user_knows_account", "last_activity_at", "allows_promotions", "promotions_opted_out_at", "activity_count_180d", "messages_opened_30d", "messages_dismissed_30d", "messages_replied_30d", "last_reply_at"])
        for _ in range(106):
            u = f"user_{random.randint(1, 54):03d}"
            b = f"biz_{random.randint(1, 110):03d}"
            allows = "true" if random.random() > 0.5 else "false"
            writer.writerow([u, b, "purchase", "2026-07-01T00:00:00Z", allows, "2026-06-01T00:00:00Z" if allows == "false" else "", random.randint(1, 50), random.randint(0, 20), random.randint(0, 10), random.randint(0, 5), "2026-07-01T00:00:00Z"])

    # 6. daily_notification_summary.csv
    with open(os.path.join(dataset_dir, "daily_notification_summary.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "date", "notifications_sent", "notifications_dismissed"])
        for u in range(1, 55):
            writer.writerow([f"user_{u:03d}", "2026-08-01", random.randint(0, 50), random.randint(0, 20)])

    # 7. images.csv & voice_notes.csv & sample media files
    with open(os.path.join(dataset_dir, "images.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["image_id", "file_path"])
        for i in range(1, 21):
            path = f"dataset/media/images/img_{i:03d}.jpg"
            writer.writerow([f"img_{i:03d}", path])
            with open(path, "w") as img_f:
                img_f.write("mock image content")

    with open(os.path.join(dataset_dir, "voice_notes.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["voice_note_id", "file_path"])
        for i in range(1, 14):
            path = f"dataset/media/audio/voice_{i:03d}.mp3"
            writer.writerow([f"vn_{i:03d}", path])
            with open(path, "w") as vn_f:
                vn_f.write("mock audio content")

    # 8. messages.csv
    messages = []
    with open(os.path.join(dataset_dir, "messages.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["message_id", "user_id", "conversation_type", "group_id", "business_id", "sender_user_id", "created_at", "message_text", "media_type", "media_id", "forwarded_count"])
        for i in range(1, 111):
            msg_id = f"message_{i:04d}"
            user_id = f"user_{random.randint(1, 54):03d}"
            ctype = random.choices(["personal", "group", "business"], weights=[17, 63, 30])[0]
            group_id = f"group_{random.randint(1, 23):03d}" if ctype == "group" else ""
            business_id = f"biz_{random.randint(1, 110):03d}" if ctype == "business" else ""
            sender_id = f"user_{random.randint(1, 54):03d}" if ctype in ["personal", "group"] else ""
            mtype = random.choices(["", "image", "voice"], weights=[87, 15, 8])[0]
            mid = ""
            text = f"Test message {i} content"
            if mtype == "image":
                mid = f"img_{random.randint(1, 20):03d}"
            elif mtype == "voice":
                mid = f"vn_{random.randint(1, 13):03d}"
                text = ""
            fcount = random.randint(0, 5) if random.random() > 0.8 else 0
            row = [msg_id, user_id, ctype, group_id, business_id, sender_id, "2026-08-01T12:00:00Z", text, mtype, mid, fcount]
            writer.writerow(row)
            messages.append(row)

    # 9. message_history.csv & message_events.csv
    with open(os.path.join(dataset_dir, "message_history.csv"), "w", newline="") as f, open(os.path.join(dataset_dir, "message_events.csv"), "w", newline="") as ef:
        writer = csv.writer(f)
        ewriter = csv.writer(ef)
        writer.writerow(["message_id", "user_id", "conversation_type", "group_id", "business_id", "sender_user_id", "created_at", "message_text", "media_type", "media_id", "forwarded_count"])
        ewriter.writerow(["user_id", "message_id", "message_opened", "message_replied", "reaction_time_minutes", "notification_dismissed", "muted_after_message", "message_reported"])
        for i in range(1, 413):
            msg_id = f"hist_{i:04d}"
            user_id = f"user_{random.randint(1, 54):03d}"
            ctype = random.choices(["personal", "group", "business"], weights=[17, 63, 30])[0]
            group_id = f"group_{random.randint(1, 23):03d}" if ctype == "group" else ""
            business_id = f"biz_{random.randint(1, 110):03d}" if ctype == "business" else ""
            sender_id = f"user_{random.randint(1, 54):03d}" if ctype in ["personal", "group"] else ""
            writer.writerow([msg_id, user_id, ctype, group_id, business_id, sender_id, "2026-07-01T12:00:00Z", f"Hist message {i}", "", "", 0])
            ewriter.writerow([user_id, msg_id, "true" if random.random() > 0.5 else "false", "true" if random.random() > 0.8 else "false", random.randint(1, 60), "true" if random.random() > 0.7 else "false", "true" if random.random() > 0.9 else "false", "true" if random.random() > 0.95 else "false"])

    # 10. sample_messages.csv
    with open(os.path.join(dataset_dir, "sample_messages.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["message_id", "user_id", "conversation_type", "group_id", "business_id", "sender_user_id", "created_at", "message_text", "media_type", "media_id", "forwarded_count", "action", "message_type", "reason", "confidence", "evidence_message_ids"])
        for i in range(30):
            msg = messages[i]
            action = random.choice(["notify", "digest", "mute"])
            mtype = random.choice(["personal", "urgent", "event", "payment", "business_update", "promotion", "greeting", "forward", "spam", "scam", "unknown"])
            writer.writerow(msg + [action, mtype, "Synthetic reason.", round(random.uniform(0.78, 0.91), 2), "none"])

    print("Synthetic dataset generated.")

if __name__ == "__main__":
    generate()
