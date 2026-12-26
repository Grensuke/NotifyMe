import logging
import os
from time import perf_counter

from decision import DecisionEngine
from groq import APIError, Groq
from perception import process_audio, process_image, process_text
from PIL import Image
from retrieval import EvidenceRetriever
from rules import apply_guardrails
from rules.guardrails import local_policy
from schema import decision
from signals import SignalExtractor

log = logging.getLogger(__name__)


class Router:
    def __init__(self, data, mode="offline", client=None):
        self.data = data
        self.mode = mode
        self.extractor = SignalExtractor(data)
        self.retriever = EvidenceRetriever(data)
        self.client = client
        if mode != "offline" and client is None:
            if not os.getenv("GROQ_API_KEY"):
                raise ValueError("Set GROQ_API_KEY for live inference or choose offline mode")
            self.client = Groq(max_retries=1, timeout=25)
        self.engine = DecisionEngine(self.client)

    def run(self, messages):
        if len({m["message_id"] for m in messages}) != len(messages):
            raise ValueError("Duplicate message IDs")
        output, pending, cache = {}, [], {}
        for row in messages:
            start = perf_counter()
            key = row["message_id"]
            text = process_text(row.get("message_text", ""))["text"].strip()
            category, media_status = "unknown", "text"
            media = row.get("media_type")
            if media:
                media_status = "offline"
                if self.client:
                    try:
                        data = row.get("upload") or self.data.media_path(row).read_bytes()
                        if (media, data) not in cache:
                            process = process_image if media == "image" else process_audio
                            cache[media, data] = process(self.client, data)
                        extraction = cache[media, data]
                        category = extraction.category
                        text = (text + "\n" + extraction.text).strip()
                        media_status = "extracted" if extraction.text else "empty"
                    except (
                        OSError,
                        APIError,
                        ValueError,
                        IndexError,
                        Image.DecompressionBombError,
                    ) as exc:
                        log.warning("Media unavailable (%s)", type(exc).__name__)
                        media_status = "failed"
            signal = self.extractor.extract(row, text, category)
            result = apply_guardrails(signal) if self.mode in ("hybrid", "offline") else None
            source = "rule"
            if not text and not result:
                result = decision(
                    "digest", "unknown", "Media content unavailable. Keep for manual review.", 0
                )
                source = "unavailable"
            evidence = [] if result or self.mode == "llm" else self.retriever.retrieve(row, text)
            payload = {"message_id": key, "signal": signal, "evidence": evidence}
            if not result and self.mode == "offline":
                result = local_policy(signal, evidence)
                source = "local"
            if not result:
                pending.append(payload)
            output[key] = {
                **payload,
                "media_status": media_status,
                "source": source,
                "latency_ms": round((perf_counter() - start) * 1000, 3),
            }
            if result:
                output[key].update(result.model_dump())

        for offset in range(0, len(pending), 5):
            batch = pending[offset : offset + 5]
            start = perf_counter()
            results, model = self.engine.decide_batch(batch)
            elapsed = (perf_counter() - start) * 1000
            for item in batch:
                key = item["message_id"]
                entry = output[key]
                entry["latency_ms"] = round(entry["latency_ms"] + elapsed, 3)
                choice = results.get(key)
                entry["source"] = model if choice else "fallback"
                if not choice:
                    choice = apply_guardrails(item["signal"]) or local_policy(
                        item["signal"], item["evidence"]
                    )
                entry.update(choice.model_dump())
        return list(output.values())
