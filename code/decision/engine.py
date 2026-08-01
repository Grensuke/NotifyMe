import os
import json
from openai import OpenAI
from .prompts import SYSTEM_PROMPT

class DecisionEngine:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        else:
            self.client = None

    def decide(self, signal: dict, evidence: list) -> dict:
        """
        Uses LLM to decide routing action.
        """
        # Prepare input payload for LLM
        payload = {
            "signal": signal,
            "evidence": evidence
        }

        if not self.client:
            # Fallback for synthetic/local testing without API key
            action = "digest"
            if signal.get("user_context", {}).get("notifications_today", 0) > 10:
                action = "mute"
            if "urgent" in signal.get("parsed_text", "").lower():
                action = "notify"
                
            return {
                "action": action,
                "message_type": "unknown",
                "reason": "Mocked decision due to missing OPENAI_API_KEY",
                "confidence": 0.8,
                "evidence_message_ids": "none"
            }

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(payload, indent=2)}
                ],
                response_format={ "type": "json_object" },
                temperature=0
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Ensure strict adherence to output schema
            action = result.get("action")
            if action not in ["notify", "digest", "mute"]:
                result["action"] = "mute" # safe default
                
            msg_type = result.get("message_type")
            valid_types = ["personal", "urgent", "event", "payment", "business_update", "promotion", "greeting", "forward", "spam", "scam", "unknown"]
            if msg_type not in valid_types:
                result["message_type"] = "unknown"
                
            return result
        except Exception as e:
            print(f"Error in LLM decision engine: {e}")
            return {
                "action": "mute",
                "message_type": "unknown",
                "reason": "Error calling LLM",
                "confidence": 0.5,
                "evidence_message_ids": "none"
            }
