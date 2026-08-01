import os
import json
import time
import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted
from .prompts import SYSTEM_PROMPT

class DecisionEngine:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        if self.api_key:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel(
                'gemini-3.5-flash',
                system_instruction=SYSTEM_PROMPT
            )
        else:
            self.model = None

    def decide(self, signal: dict, evidence: list) -> dict:
        """
        Uses LLM to decide routing action.
        """
        payload = {
            "signal": signal,
            "evidence": evidence
        }

        if not self.model:
            action = "digest"
            if signal.get("user_context", {}).get("notifications_today", 0) > 10:
                action = "mute"
            if "urgent" in signal.get("parsed_text", "").lower():
                action = "notify"
                
            return {
                "action": action,
                "message_type": "unknown",
                "reason": "Mocked decision due to missing GEMINI_API_KEY",
                "confidence": 0.8,
                "evidence_message_ids": "none"
            }

        max_retries = 10
        retry_delay = 20  # wait 20s if rate limited

        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(
                    json.dumps(payload, indent=2),
                    generation_config={
                        "response_mime_type": "application/json",
                        "temperature": 0.0
                    }
                )
                
                # Strip markdown json block if present
                raw_text = response.text.strip()
                if raw_text.startswith("```json"):
                    raw_text = raw_text[7:]
                if raw_text.startswith("```"):
                    raw_text = raw_text[3:]
                if raw_text.endswith("```"):
                    raw_text = raw_text[:-3]
                raw_text = raw_text.strip()
                
                result = json.loads(raw_text)
                
                # Ensure strict adherence to output schema
                action = result.get("action")
                if action not in ["notify", "digest", "mute"]:
                    result["action"] = "mute"
                    
                msg_type = result.get("message_type")
                valid_types = ["personal", "urgent", "event", "payment", "business_update", "promotion", "greeting", "forward", "spam", "scam", "unknown"]
                if msg_type not in valid_types:
                    result["message_type"] = "unknown"
                    
                return result
                
            except ResourceExhausted as e:
                print(f"Rate limited by Gemini API. Waiting {retry_delay} seconds... (Attempt {attempt+1}/{max_retries})")
                time.sleep(retry_delay)
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON from LLM: {e}. Raw output: {response.text}")
                return {
                    "action": "mute",
                    "message_type": "unknown",
                    "reason": "Failed to parse JSON",
                    "confidence": 0.5,
                    "evidence_message_ids": "none"
                }
            except Exception as e:
                print(f"Error in LLM decision engine: {e}")
                return {
                    "action": "mute",
                    "message_type": "unknown",
                    "reason": "Error calling LLM",
                    "confidence": 0.5,
                    "evidence_message_ids": "none"
                }
        
        return {
            "action": "mute",
            "message_type": "unknown",
            "reason": "Max retries exceeded for LLM",
            "confidence": 0.0,
            "evidence_message_ids": "none"
        }
