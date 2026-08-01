def apply_guardrails(signal: dict) -> dict:
    """
    Applies deterministic safety/urgency overrides.
    Returns a dict with {"action": ..., "message_type": ..., "reason": ..., "confidence": ...}
    if a guardrail is triggered, else returns None.
    """
    biz = signal.get("business_context", {})
    text = signal.get("parsed_text", "").lower()
    
    # Rule 1: Scam / Phishing (Domain mismatch + unverified)
    if biz.get("business_id"):
        official = biz.get("official_domain", "")
        sender = biz.get("domain_used_by_sender", "")
        verified = biz.get("verified", False)
        reports = biz.get("user_reports_30d", 0)
        
        # Mismatch + (unverified OR has reports)
        if official and sender and official != sender and (not verified or reports > 0):
            return {
                "action": "mute",
                "message_type": "scam",
                "reason": "Business sending from a domain that does not match its official domain.",
                "confidence": 0.95,
                "evidence_message_ids": "none"
            }

    # Rule 2: Urgency / Direct mention
    # If the text has time-sensitive words and seems like a direct ask
    time_sensitive_words = ["urgent", "asap", "immediately", "now", "emergency"]
    has_urgency = any(word in text for word in time_sensitive_words)
    
    # Since we don't have username, we assume direct ask if it starts with "@" or "hey" or "please"
    is_direct = "@" in text or "hey " in text or "please " in text
    
    if has_urgency and is_direct:
        # Override group mute
        return {
            "action": "notify",
            "message_type": "urgent",
            "reason": "Direct request with time-sensitive language requires immediate attention.",
            "confidence": 0.90,
            "evidence_message_ids": "none" # LLM won't be used, so no historical evidence needed
        }

    return None
