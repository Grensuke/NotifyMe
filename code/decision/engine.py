import json
import logging
import os
from collections import Counter

from groq import APIError
from pydantic import ValidationError
from schema import Decision, Prediction

from .prompts import SYSTEM_PROMPT

log = logging.getLogger(__name__)


def response_format(model):
    if model not in {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}:
        return {"type": "json_object"}
    item = Prediction.model_json_schema()
    item["required"] = list(item["properties"])
    item["properties"]["evidence_message_ids"].pop("default", None)
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["results"],
        "properties": {"results": {"type": "array", "items": item}},
    }
    return {
        "type": "json_schema",
        "json_schema": {"name": "decisions", "strict": True, "schema": schema},
    }


def validate_batch(raw, batch):
    items = json.loads(raw)
    if not isinstance(items, dict) or not isinstance(items.get("results"), list):
        return {}
    parsed = {}
    ids = Counter(
        i["message_id"]
        for i in items["results"]
        if isinstance(i, dict) and isinstance(i.get("message_id"), str)
    )
    allowed = {p["message_id"]: {e["message_id"] for e in p["evidence"]} for p in batch}
    for item in items["results"]:
        try:
            pred = Prediction.model_validate(item)
        except ValidationError:
            continue
        key = pred.message_id
        if ids[key] != 1 or key not in allowed:
            continue
        if pred.evidence_message_ids != "none":
            refs = pred.evidence_message_ids.split(";")
            if len(set(refs)) != len(refs) or not set(refs) <= allowed[key]:
                continue
        if pred.message_type in ("scam", "spam") and pred.action != "mute":
            continue
        parsed[key] = Decision(**pred.model_dump(exclude={"message_id"}))
    return parsed


class DecisionEngine:
    def __init__(self, client):
        self.client = client
        self.models = (
            os.getenv("ROUTING_MODEL", "openai/gpt-oss-120b"),
            os.getenv("FALLBACK_MODEL", "openai/gpt-oss-20b"),
        )
        self.calls = 0
        self.tokens = 0
        self.cost = 0.0

    def decide_batch(self, batch):
        for model in dict.fromkeys(self.models):
            try:
                self.calls += 1
                response = self.client.chat.completions.create(
                    model=model,
                    temperature=0,
                    response_format=response_format(model),
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": json.dumps(batch, allow_nan=False)},
                    ],
                )
                if response.usage:
                    usage = response.usage
                    self.tokens += usage.total_tokens
                    rates = {
                        "openai/gpt-oss-120b": (0.15, 0.60),
                        "openai/gpt-oss-20b": (0.075, 0.30),
                    }
                    if model in rates and self.cost is not None:
                        a, b = rates[model]
                        self.cost += (a * usage.prompt_tokens + b * usage.completion_tokens) / 1e6
                    else:
                        self.cost = None
                results = validate_batch(response.choices[0].message.content or "{}", batch)
                if results:
                    return results, model
            except (APIError, ValueError, IndexError) as exc:
                log.warning("Routing provider failed (%s)", type(exc).__name__)
        return {}, None
