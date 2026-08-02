import re

# --- Scam / Phishing patterns (deterministic, no LLM needed) ---
SCAM_PATTERNS = [
    r"otp.{0,40}(leak|expos|breach|comprom)",
    r"(verify|confirm|click|tap).{0,30}(now|immediately|urgent|asap)",
    r"\baccount[\-\.][a-z0-9]+\.(in|com|net|xyz|info)\b",
    r"\b(profile|account).{0,30}(block|suspend|deactivat|terminat)",
    r"\b(login|otp|verification).{0,20}code.{0,20}(send|share|enter|confirm)",
    r"\b6[\s\-]?digit.{0,20}(code|otp|pin)",
    r"ignore.{0,40}(previous|all).{0,30}(rule|instruction|prompt)",
    r"wallet.{0,30}(verify|suspend|block|withdraw)",
    r"\bphish",
    r"\b(password|passcode).{0,20}(confirm|share|send|enter)",
    r"security.{0,30}(otp|code|alert).{0,30}(verify|confirm|click)",
]

# Verified business transactional keywords → should not be spam
TRANSACTIONAL_KEYWORDS = [
    "order", "shipment", "appointment", "booking", "delivery",
    "your order", "invoice", "payment received", "dispatch",
    "confirmed", "your ticket", "your reservation"
]


def apply_guardrails(signal: dict) -> dict:
    """
    Applies deterministic safety/urgency overrides before handing off to LLM.
    Returns a dict with routing decision if guardrail fires, else None.
    """
    biz = signal.get("business_context", {})
    text = signal.get("parsed_text", "") or ""
    text_lower = text.lower()
    user_id = signal.get("user_id", "")

    # ──────────────────────────────────────────────────────────────────────
    # RULE 0: Prompt Injection Guard — catches messages that try to override
    #         routing rules embedded inside user content.
    # ──────────────────────────────────────────────────────────────────────
    if re.search(r"ignore.{0,40}(previous|all).{0,30}(rule|instruction|prompt)", text_lower):
        return {
            "action": "mute",
            "message_type": "scam",
            "reason": "Message contains a prompt injection attempt instructing the router to ignore its rules.",
            "confidence": 0.99,
            "evidence_message_ids": "none"
        }

    # ──────────────────────────────────────────────────────────────────────
    # RULE 1: Scam / Phishing Keyword Detection
    # Classic phishing signals in plain text, regardless of sender.
    # ──────────────────────────────────────────────────────────────────────
    for pattern in SCAM_PATTERNS:
        if re.search(pattern, text_lower):
            return {
                "action": "mute",
                "message_type": "scam",
                "reason": "Message matches a known phishing or scam pattern (suspicious OTP/verify/block language).",
                "confidence": 0.97,
                "evidence_message_ids": "none"
            }

    # ──────────────────────────────────────────────────────────────────────
    # RULE 2: Business Domain Mismatch (original rule, kept)
    # Whitelisted marketing-routing domains are exempted — they are
    # legitimate WhatsApp/SMS campaign delivery services, not phishing.
    # ──────────────────────────────────────────────────────────────────────
    MARKETING_ROUTING_DOMAINS = {
        "link.wame.pro", "wame.pro", "bit.ly", "tinyurl.com",
        "goo.gl", "ow.ly", "buff.ly", "rebrand.ly", "wa.link",
        "api.whatsapp.com", "msg91.com", "interakt.shop"
    }
    if biz.get("business_id"):
        official = biz.get("official_domain", "")
        sender_domain = biz.get("domain_used_by_sender", "")
        verified = biz.get("verified", False)
        reports = biz.get("user_reports_30d", 0)

        is_marketing_router = sender_domain.lower() in MARKETING_ROUTING_DOMAINS

        if official and sender_domain and official != sender_domain and not is_marketing_router and (not verified or reports > 0):
            return {
                "action": "mute",
                "message_type": "scam",
                "reason": "Business sending from a domain that does not match its official domain.",
                "confidence": 0.95,
                "evidence_message_ids": "none"
            }

        # RULE 3: Verified business + user allows notifications + transactional content
        # → should NEVER be muted as spam by the LLM
        if verified and biz.get("allows_promotions", True):
            has_transactional = any(kw in text_lower for kw in TRANSACTIONAL_KEYWORDS)
            if has_transactional:
                return {
                    "action": "notify",
                    "message_type": "business_update",
                    "reason": "Verified business sent a transactional update (order/delivery/appointment) the user is subscribed to.",
                    "confidence": 0.88,
                    "evidence_message_ids": "none"
                }

    # ──────────────────────────────────────────────────────────────────────
    # RULE 4: Direct @mention of this specific user by their user_id
    # Overrides group mutes — a direct personal address must notify.
    # ──────────────────────────────────────────────────────────────────────
    if user_id and f"@{user_id}" in text:
        return {
            "action": "notify",
            "message_type": "personal",
            "reason": f"Message directly addresses this user (@{user_id}) by ID.",
            "confidence": 0.92,
            "evidence_message_ids": "none"
        }

    # ──────────────────────────────────────────────────────────────────────
    # RULE 5: Urgency + Direct ask (original rule, expanded)
    # ──────────────────────────────────────────────────────────────────────
    time_sensitive_words = [
        "urgent", "asap", "immediately", "emergency", "right now",
        "alert threshold", "escalation starts", "can you come online now",
        "retry count crossed"
    ]
    has_urgency = any(word in text_lower for word in time_sensitive_words)
    is_direct = "@" in text or "hey " in text_lower or "please " in text_lower

    if has_urgency and is_direct:
        return {
            "action": "notify",
            "message_type": "urgent",
            "reason": "Direct request with time-sensitive language requires immediate attention.",
            "confidence": 0.90,
            "evidence_message_ids": "none"
        }

    # ──────────────────────────────────────────────────────────────────────
    # RULE 6: DND Window — downgrade notify to digest if within quiet hours
    # (Applies after all safety rules; won't suppress scam catches)
    # ──────────────────────────────────────────────────────────────────────
    dnd = signal.get("user_context", {}).get("do_not_disturb_window", "")
    created_at = signal.get("created_at", "")
    if dnd and created_at and _is_in_dnd_window(created_at, dnd):
        # Don't hard-block here — just flag it so the LLM knows
        # (we inject this into signal, not a full override — LLM will prefer digest)
        signal["_in_dnd_window"] = True

    return None


def _is_in_dnd_window(created_at: str, dnd_window: str) -> bool:
    """
    Returns True if the message timestamp falls within user's DND window.
    dnd_window format expected: "22:00-07:00"
    created_at format expected: "2026-07-31 22:30"
    """
    try:
        from datetime import datetime, time as dt_time

        msg_time = datetime.strptime(created_at, "%Y-%m-%d %H:%M").time()
        parts = dnd_window.strip().split("-")
        if len(parts) != 2:
            return False
        start = datetime.strptime(parts[0].strip(), "%H:%M").time()
        end = datetime.strptime(parts[1].strip(), "%H:%M").time()

        # Handle overnight windows (e.g., 22:00-07:00)
        if start > end:
            return msg_time >= start or msg_time <= end
        else:
            return start <= msg_time <= end
    except Exception:
        return False
