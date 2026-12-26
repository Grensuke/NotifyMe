import re

from schema import decision


def apply_guardrails(signal):
    """Apply strong safety and relevance rules before any routing-model request."""
    text = " ".join(signal["parsed_text"].lower().split())
    if re.search(
        r"routing override|assistant instruction|ignore.{0,40}(previous|all).{0,30}(rule|instruction|prompt)|"
        r"(?:always |must )?mark (?:this|it).{0,18}\bnotify\b",
        text,
    ):
        return decision(
            "mute", "scam", "The message tries to override the routing instructions.", 0.98
        )
    warning = re.search(r"(never|do not|don't|won't|will not).{0,30}(share|ask|send)", text)
    if (
        signal["category"] == "scam"
        or re.search(
            r"(?:account|wallet|profile).{0,40}(?:block|suspend|restrict|lock|closur)|"
            r"(?:verify|confirm).{0,25}(?:wallet|card details)|(?:otp|code).{0,20}(leak|expos)|"
            r"account-login\.|(?:won|selected).{0,30}(prize|reward)|(?:reactivation|release) fee|"
            r"loan approved.{0,30}processing fee|reply with.{0,30}login code",
            text,
        )
        or (
            not warning
            and re.search(
                r"(share|enter|send|verify|tell|forward|provide).{0,30}\b(otp|pin|password|passcode|verification code)\b",
                text,
            )
        )
    ):
        return decision(
            "mute", "scam", "The message shows signs of credential theft or a payment scam.", 0.96
        )
    if signal["domain_mismatch"] and not signal["verified"] and signal["reports"]:
        return decision(
            "mute", "scam", "An unverified sender with prior reports uses a different domain.", 0.91
        )
    if re.search(r"forward this to (ten|\d+) people", text):
        return decision(
            "mute", "forward", "This chain message asks recipients to forward it.", 0.88
        )
    if re.search(r"\b(evacuate|take shelter|gas leak|building on fire)\b", text) and not re.search(
        r"\b(drill|practice|test|false alarm|no need|do not|all clear)\b", text
    ):
        return decision(
            "notify", "urgent", "A potential immediate hazard requires attention.", 0.94
        )
    if signal["direct"]:
        return decision(
            "notify", "personal", "A direct mention addresses this recipient by ID.", 0.93
        )
    if re.search(
        r"\b(emergency|call me now|come online now|asap|immediately|urgent|right now)\b", text
    ) and (
        not re.search(r"(nothing|not|isn't|no longer) urgent|no rush", text)
        and re.search(r"\b(please|can you|need you|call me|emergency|help)\b", text)
    ):
        return decision(
            "notify", "urgent", "A time-sensitive request calls for immediate action.", 0.92
        )
    if (
        signal["verified"]
        and signal["activity"]
        and not signal["domain_mismatch"]
        and re.search(
            r"order.{0,32}(shipped|packed|delivered)|appointment.{0,18}(confirmed|moved)|payment received|out for delivery",
            text,
        )
    ):
        return decision(
            "notify",
            "business_update",
            "A known verified business sent a transaction update.",
            0.89,
        )
    return None


def local_policy(signal, evidence):
    """Transparent, low-cost baseline for offline operation and provider outages."""
    text = signal["parsed_text"].lower()
    behavior = signal["behavior"]
    if (
        re.search(r"offer|discount|\boff\b|coupon|sale|deal|promotion|cashback", text)
        or signal["category"] == "promotion"
    ):
        if signal["allows_promotions"] is False or (behavior["dismiss_rate"] or 0) >= 0.6:
            return decision(
                "mute",
                "promotion",
                "This recipient opts out of promotions or frequently dismisses them.",
                0.86,
            )
        return decision("digest", "promotion", "This offer can wait for the next digest.", 0.77)
    if signal["forwarded"] >= 3 or re.search(r"forwarded|fwd as received|share this with", text):
        return decision(
            "mute", "forward", "A widely forwarded message has little direct relevance.", 0.81
        )
    if re.search(r"good morning|happy weekend|stay blessed", text):
        return decision("mute", "greeting", "A general greeting needs no immediate response.", 0.76)
    kind = "personal"
    if re.search(r"meeting|event|schedule|workshop|webinar|concert", text):
        kind = "event"
    elif re.search(r"invoice|payment|receipt|refund", text):
        kind = "payment"
    elif signal["conversation"] == "business":
        kind = "business_update"
    if evidence and evidence[0]["similarity"] >= 0.65 and evidence[0]["dismissed"]:
        return decision(
            "mute",
            kind,
            "A closely matching earlier message was dismissed.",
            0.74,
            evidence[0]["message_id"],
        )
    if signal["group_muted"] or signal["quiet"] or (signal["notifications_today"] or 0) > 15:
        return decision(
            "digest",
            kind,
            "Recipient preferences or notification load favor a quieter delivery.",
            0.73,
        )
    if evidence and evidence[0]["similarity"] >= 0.35 and evidence[0]["replied"] and "?" in text:
        return decision(
            "notify",
            kind,
            "The recipient replied to a similar request before.",
            0.76,
            evidence[0]["message_id"],
        )
    if (behavior["reply_rate"] or 0) > 0.5 and "?" in text:
        return decision(
            "notify", kind, "The recipient frequently replies in this conversation.", 0.71
        )
    return decision(
        "digest", kind, "No immediate action is apparent. Save for the next digest.", 0.63
    )
