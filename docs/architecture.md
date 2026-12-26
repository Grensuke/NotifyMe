# Routing and failure handling

The [CLI](../code/main.py), [HTTP service](../backend/main.py) and [snapshot generator](../backend/demo.py) share a [Router](../code/router.py). The dashboard uses a recorded offline inbox so a demo does not spend API credits on page load.

## One message through the engine

1. **Read and validate input.** The loader selects eleven inference fields. It rejects empty or repeated message IDs. It never opens the organizer's sample labels. File paths must stay under the dataset media directory.
2. **Extract content.** In live mode the engine reads each distinct attachment once per run. A vision model extracts text from JPEG or PNG images and Whisper transcribes voice notes. Captions and extractions stay together for rules, retrieval and model input. Offline mode uses the caption alone.
3. **Build recipient context.** The conversation key includes recipient ID, conversation type and the relevant group, business or sender. Historical events join on both recipient and message. The router filters out messages at or after the incoming timestamp. It checks exact-date load and overnight quiet hours. The supplied activity summaries end before the incoming period, so the load signal is missing for all 110 rows. Profile aggregates are dataset snapshots.
4. **Apply priority rules.** Check injection patterns and credential requests before mentions, urgent asks and verified transactions. Promotional opt-out is separate from transaction eligibility. Direct mentions can override group silence.
5. **Retrieve evidence.** For unresolved items, rank earlier messages using TF-IDF and cosine similarity, keeping up to three with scores of at least 0.08. A bounded cache reuses historical vectorizers. A local policy handles offline text decisions using preferences, prior reactions and keywords.
6. **Validate live decisions.** Send up to five unresolved messages per request. The default models use strict JSON schemas. Validate the action, type, confidence, explanation and evidence. Match results by ID even when reordered. Discard duplicate and out-of-context references. On failure try a second model. If an item is missing, label its local fallback explicitly.
7. **Export.** An incomplete live CLI run exits before replacing the output. The API surfaces fallback and extraction status. A message with no usable content goes to manual review in the digest unless an earlier rule resolved it.

## Operational boundaries

- The dashboard simulates recipient profiles at 13:00 on 1 August 2026. The CSV runner uses the supplied timestamps. All timestamps use the dataset's local wall time.
- The service is a loopback demo with no authentication. It exposes sample history and is unsuitable for private accounts or public API access. It accepts up to ten text items in one request and 20 POST requests per client IP per minute per process. Live media uploads are capped at 4 MiB.
- The local SQLite store keeps the most recent 1,000 custom decisions as timestamps, actions, types, sources and latencies. The API returns up to 100 recent records. Message bodies and uploaded media are excluded from that store. The snapshot includes dataset text and historical excerpts.
- Live runs transmit signals and selected history to Groq, plus any attached media. Use only data you have permission to process. The frontend carries no API key. The demo uses the [Groq model catalog](https://console.groq.com/docs/models), [vision API](https://console.groq.com/docs/vision) and [structured outputs](https://console.groq.com/docs/structured-outputs).
- Running an LLM on multiple items is a throughput trade-off. Schema checks protect output integrity but cannot rule out prompt injection or incorrect interpretation. The displayed confidence is a heuristic or model estimate, not a calibrated probability.
