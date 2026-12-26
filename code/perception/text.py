def process_text(message_text: str) -> dict:
    """
    Passthrough for text messages.
    Returns the text and any extracted structured data (none for simple text).
    """
    return {
        "text": message_text,
        "media_type": "text",
        "category": "unknown",  # default
    }
