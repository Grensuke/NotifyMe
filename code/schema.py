from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    action: Literal["notify", "digest", "mute"]
    message_type: Literal[
        "personal",
        "urgent",
        "event",
        "payment",
        "business_update",
        "promotion",
        "greeting",
        "forward",
        "spam",
        "scam",
        "unknown",
    ]
    reason: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    evidence_message_ids: str = "none"


class Prediction(Decision):
    message_id: str


def decision(action, kind, reason, confidence, evidence="none"):
    return Decision(
        action=action,
        message_type=kind,
        reason=reason,
        confidence=confidence,
        evidence_message_ids=evidence,
    )
