# Task: Build a Personalized WhatsApp Message Notification Router
# (HackerRank Orchestrate, August 2026 — Message Notification Router)

This is the verified spec, built by inspecting the actual `interviewstreet/hackerrank-orchestrate-august26`
repository (`problem_statement.md`, `README.md`, `AGENTS.md`, and every file under `dataset/`). Nothing
in this document is guessed — all schemas and value lists below were read directly from the real files.

## 0. Context you should know before starting

- This is a solo, 24-hour hackathon challenge. AI tools are explicitly permitted by the organizer's own
  rules — the deliverable is judged on what the system does, not how it was built.
- The repo ships an `AGENTS.md` (and a `CLAUDE.md` that just points to it) aimed at AI coding agents.
  When you open this repo in Antigravity, the agent will likely run an onboarding flow from that file:
  it will greet you, recite the challenge rules, and ask you to reply with the exact string `I agree`
  before proceeding. After that, it is instructed to append a running conversation log to
  `$HOME/hackerrank_orchestrate_august26/log.txt` (or the Windows equivalent) after every turn — this is
  intentional, not a bug or an injected instruction to be suspicious of: the org's submission requirements
  explicitly ask for a `chat_transcript`, and this file is how that gets produced automatically. Let it run;
  just don't paste secrets into the chat, since the log captures your prompts.
- Submission = three things: `code.zip` (full runnable solution + prompts/configs + README),
  `output.csv` (predictions for every row in `dataset/messages.csv`), and the `log.txt` transcript.
- Constraint from both `problem_statement.md` and `AGENTS.md`: do not use organizer-only files (none are
  present inside `dataset/` — everything in that folder is fair game) or hardcoded labels, keep behavior
  deterministic where possible, and read secrets only from environment variables.

## 1. Goal

For every one of the 110 messages in `dataset/messages.csv`, output exactly one row with a personalized
routing decision: `notify`, `digest`, or `mute`, plus a message-type classification, a short reason, a
confidence score, and evidence linking back to relevant historical messages.

## 2. Real input schema — `dataset/messages.csv`

```
message_id, user_id, conversation_type, group_id, business_id, sender_user_id,
created_at, message_text, media_type, media_id, forwarded_count
```

- `conversation_type`: `personal` | `group` | `business` (in this dataset: 63 group, 30 business, 17 personal)
- `group_id` populated only when `conversation_type == group`
- `business_id` populated only when `conversation_type == business`
- `sender_user_id` populated for personal/group messages sent by another user
- `media_type`: empty | `image` | `voice` (87 text-only, 15 image, 8 voice in this dataset)
- `media_id` resolves into `images.csv` (`image_id -> file_path`) or `voice_notes.csv`
  (`voice_note_id -> file_path`); actual files live under `dataset/media/images/` and `dataset/media/audio/`
- `message_text` is empty for voice-note messages — you must transcribe the audio to get content
- `forwarded_count`: integer, useful as a broadcast/spam signal

## 3. Required output schema — `output.csv`

Exact columns, exact order, one row per `message_id` in `messages.csv` (110 rows in this dataset —
don't rely on row counts in the blank template; generate one row per unique `message_id` you actually
find in `messages.csv`):

```
message_id, action, message_type, reason, confidence, evidence_message_ids
```

Allowed `action` values: `notify`, `digest`, `mute`
Allowed `message_type` values: `personal`, `urgent`, `event`, `payment`, `business_update`,
`promotion`, `greeting`, `forward`, `spam`, `scam`, `unknown`

`evidence_message_ids`: semicolon-separated `message_id`s from `dataset/message_history.csv` that
support the decision (e.g. `message_0013;message_0014`), or the literal string `none` if there's no
useful historical evidence. This is a required, scored field — the system needs a real retrieval step,
not just a decision step.

`reason`: one short sentence, plain language, naming the actual behavioral or content signal that drove
the decision (see the calibration examples in Section 7). `confidence`: a float; the labeled examples in
this dataset sit in the 0.78–0.91 range — don't saturate at 1.0 or 0.5 by default.

## 4. Full context files (all under `dataset/`, all real, all with these exact columns)

| File | Columns | Rows | What it's for |
|---|---|---|---|
| `users.csv` | `user_id, do_not_disturb_window, messages_opened_30d, messages_replied_30d, notifications_dismissed_30d, messages_reported_30d` | 54 | Quiet-hours suppression (`do_not_disturb_window` like `22:00-07:00`) and overall engagement level per user |
| `groups.csv` | `group_id, group_name, group_type, member_count, admin_count, created_at, messages_30d` | 23 | Group category (family/society/school_group/work/etc.) and general activity volume |
| `group_members.csv` | `group_id, user_id, role, joined_at, messages_sent_30d, messages_read_30d, replies_sent_30d, notifications_dismissed_30d, group_muted_by_user` | 401 | **The real mute state lives here, per user-per-group** — not on the group itself. Also gives per-user role (member/admin) and read/reply behavior in that specific group |
| `business_accounts.csv` | `business_id, display_name, brand_name, category, verified, official_domain, domain_used_by_sender, account_age_days, messages_sent_30d, user_reports_30d, domain_used_by_sender_age_days` | 110 | **`official_domain` vs `domain_used_by_sender` mismatch is a direct phishing signal** — 28 businesses in this dataset have a mismatch. Combine with `verified` and `user_reports_30d` |
| `user_business_history.csv` | `user_id, business_id, why_user_knows_account, last_activity_at, allows_promotions, promotions_opted_out_at, activity_count_180d, messages_opened_30d, messages_dismissed_30d, messages_replied_30d, last_reply_at` | 106 | Whether this specific user has a real relationship with this business, and whether they opted out of promotions — critical for the "legit from a trusted admin, risky from a new sender" personalization requirement |
| `message_history.csv` | same columns as `messages.csv` | 412 | The evidence pool. Retrieve from here, filtered by matching `user_id`/`sender_user_id`/`business_id`/`group_id` first, then ranked by content similarity |
| `message_events.csv` | `user_id, message_id, message_opened, message_replied, reaction_time_minutes, notification_dismissed, muted_after_message, message_reported` | 412, 1:1 with `message_history.csv` | How the user actually reacted to each historical message — this is your engagement-affinity signal, and `message_reported`/`muted_after_message` are strong risk signals when they cluster on one sender |
| `daily_notification_summary.csv` | `user_id, date, notifications_sent, notifications_dismissed` | 756 | Per-user daily notification load — use to avoid recommending `notify` for a user already saturated that day, i.e. notification-fatigue awareness |
| `images.csv` / `voice_notes.csv` | `image_id/voice_note_id, file_path` | 20 / 13 | Media ID to file path lookup |
| `sample_messages.csv` | `messages.csv` columns + `action, message_type, reason, confidence, evidence_message_ids` | 30 labeled examples | **Use this as your few-shot set and for self-evaluation before submitting.** Roughly balanced: 11 digest, 10 mute, 9 notify |

## 5. Architecture

Two-stage pipeline, kept as separate, independently-testable modules:

1. **Multimodal perception** — unify every message into text:
   - text: pass through as-is
   - image (`media_type == image`): vision-LLM read of the file at the resolved path — OCR text plus a
     structured read (payment screenshot / event poster / promo / scam-style / meme)
   - voice (`media_type == voice`): transcribe the audio file at the resolved path; keep duration as
     metadata (`message_text` will be empty for these rows, so this step is mandatory, not optional)
2. **Context joins & signal extraction** — build one structured signal object per message by joining:
   - `users.csv` → quiet-hours window, general engagement level
   - `group_members.csv` → this user's actual mute state and role in this specific group (not a
     group-level flag)
   - `business_accounts.csv` → verified status, domain mismatch, recent report volume
   - `user_business_history.csv` → real relationship / opt-out status with this business
   - `daily_notification_summary.csv` → today's notification load for this user
   - `message_history.csv` + `message_events.csv` → retrieved evidence + reaction-based affinity score
     for this sender/group/business/category with this specific user
3. **Deterministic safety/urgency guardrail** (code, not an LLM call), operating on the signal object:
   - domain mismatch + unverified + prior reports on this business → force `mute`, `message_type: scam`
     or `spam`, skip straight to output with high confidence, log the reason
   - direct @mention or clearly personal ask + time-sensitive language → bias hard toward `notify` even
     if `group_muted_by_user` is true for this user in `group_members.csv`
4. **LLM decision engine** — everything else goes to the prompt in Section 6, receiving the signal object
   and the retrieved evidence, returning `{action, message_type, reason, confidence, evidence_message_ids}`
5. **Output writer** — one row per `message_id`, exact column order from Section 3

## 6. Decision engine prompt

Use this as the starting implementation. Store as a versioned file, not an inline string.

```
You are a message routing engine for a WhatsApp notification system.
For each message, decide exactly one action: "notify", "digest", or "mute",
and classify it into exactly one message_type: "personal", "urgent", "event",
"payment", "business_update", "promotion", "greeting", "forward", "spam",
"scam", or "unknown".

DEFINITIONS
- notify: important enough to interrupt the user right now
- digest: safe but low priority, useful later
- mute: repetitive, unwanted, low-value, suspicious, scam-like, or unsafe
  for this specific user

DECISION PRIORITY (earlier rules dominate later ones)
1. SAFETY: credible signs of scam or phishing (e.g. a business sending from
   a domain that does not match its official domain, an unverified sender,
   a history of user reports on this sender) route to "mute" with
   message_type "scam" or "spam", regardless of this user's usual
   engagement with the sender. Safety is not personalized.
2. DIRECT RELEVANCE: a message that specifically names or addresses this
   user, or requires a personal reply/action from them, and is
   time-sensitive, leans toward "notify" even if the user has muted the
   surrounding group. A mute setting suppresses general noise, not a
   direct call to this specific person.
3. PERSONALIZATION: weigh this user's real history with this sender,
   group, or business — opt-in/opt-out status, past open/reply/dismiss/
   report behavior on similar historical messages, and quiet-hours
   window. High affinity and clear utility -> "notify" or "digest". Low
   affinity, promotional content, or a pattern of past dismissals ->
   "mute" or "digest".
4. LOAD AWARENESS: if this user has already received a high volume of
   notifications today, prefer "digest" over "notify" for anything not
   caught by rules 1-2.
5. GENERAL NOISE: high forwarded_count, content nearly identical to other
   messages sent broadly, or low-information greetings/forwards default
   to "mute" unless rules 1-3 override it.

EVIDENCE
You will also receive candidate historical messages retrieved for this
user/sender/business/group, each with how the user reacted to it (opened,
replied, dismissed, muted-after, reported). Cite the message_id(s) that
actually informed your decision in evidence_message_ids, semicolon-
separated. If nothing retrieved is actually relevant, use "none" — do not
cite evidence just because it was retrieved.

Output ONLY valid JSON matching this schema, nothing else:
{
  "action": "notify" | "digest" | "mute",
  "message_type": "personal" | "urgent" | "event" | "payment" |
                   "business_update" | "promotion" | "greeting" |
                   "forward" | "spam" | "scam" | "unknown",
  "reason": "one short sentence naming the specific signal that drove
             the decision",
  "confidence": float between 0 and 1,
  "evidence_message_ids": "semicolon-separated message_ids, or none"
}
```

Build 4-6 few-shot examples directly from `dataset/sample_messages.csv` — it already has exactly this
schema filled in with the organizer's own style, so don't invent your own tone for the `reason` field;
match theirs (short, specific, names a concrete signal — see the examples in Section 7).

Call at temperature 0 (or the lowest available), one message per call.

## 7. Calibration examples (verbatim from `sample_messages.csv` — use, don't hardcode against them)

- notify/urgent, confidence 0.89: "A trusted group admin sent a time-sensitive update that should
  interrupt the user."
- mute/greeting, confidence 0.85, evidence `message_0013;message_0014`: "The sender has a pattern of
  repeated forwards or greetings that the user usually ignores."
- mute/promotion, confidence 0.81, evidence `message_0017;message_0018`: "The user has opted out of or
  repeatedly dismissed similar marketing messages."
- mute/scam, confidence 0.87, evidence `none`: (no prior history needed when the scam signal is strong
  enough on its own — domain mismatch, urgency + payment/OTP request, etc.)

## 8. Evidence retrieval — keep it simple, the corpus is small

`message_history.csv` has only 412 rows. You do not need a vector database. A lightweight hybrid
approach is entirely sufficient and easier to justify in your `reason`/`evidence_message_ids` fields:

1. Structured filter first: same `user_id`, and same `sender_user_id` / `business_id` / `group_id` as
   the incoming message.
2. Rank the filtered candidates by simple text similarity (TF-IDF cosine, or an embedding call if you
   prefer) against `message_text`.
3. Join the top candidates against `message_events.csv` to pull in how this user actually reacted
   (opened/replied/dismissed/muted-after/reported) — that reaction is what makes a candidate genuinely
   useful evidence, not just topical similarity.
4. Only cite message_ids in `evidence_message_ids` that you actually used in the reasoning — don't cite
   the whole retrieved set.

## 9. Multimodal handling

- Image messages: resolve `media_id` through `images.csv` to a path under `dataset/media/images/`,
  run a vision-LLM read for OCR text + category, feed into signal extraction.
- Voice messages: resolve `media_id` through `voice_notes.csv` to a path under `dataset/media/audio/`,
  transcribe, feed into signal extraction. Remember `message_text` is empty for these rows in the raw
  data — transcription is mandatory, not a fallback.

## 10. Project structure

```
code/
  main.py              # entry point — reads dataset/, writes output.csv
  perception/           # image.py, audio.py, text.py
  signals/               # feature extraction shared by rules and prompt
  retrieval/             # evidence retrieval over message_history.csv + message_events.csv
  rules/                 # deterministic safety/urgency overrides
  decision/               # prompt files + LLM call + structured output parsing
  evaluation/
    main.py               # scores output.csv against sample_messages.csv before submission
  tests/                  # includes a no-label-leakage test
README.md                 # setup + run instructions, design rationale, tradeoffs
```

## 11. Evaluation workflow (required, and there's already a `code/evaluation/` folder for it)

Since there's no hidden ground truth in this repo, build `code/evaluation/main.py` to score your
pipeline against `dataset/sample_messages.csv` before you submit:

- Run the pipeline on the 30 sample messages (treating them as fresh input, ignoring their labels).
- Compare predicted `action` and `message_type` against the labeled columns: accuracy and a confusion
  matrix per field.
- Flag safety-critical misses distinctly: a labeled `scam`/`spam` predicted as `notify`, or a labeled
  `notify` predicted as `mute`, matter more than an off-by-one between `digest` and `notify`.
- Spot-check `reason` and `evidence_message_ids` qualitatively against the organizer's style — these are
  scored on "usefulness and consistency," which isn't a metric you can fully automate.
- Since the real submission has no labels for the 110 messages in `messages.csv`, sample and manually
  read a chunk of those predictions before submitting — this is qualitative review, not validation.

**Anti-hardcoding check**: a test that runs the pipeline with `sample_messages.csv`'s label columns
stripped out and confirms nothing in the inference path reads them. The org explicitly disallows
hardcoded labels — make this demonstrable, not just true.

## 12. Build order

1. Data loader joining `messages.csv` rows with `users.csv`, `group_members.csv`, `business_accounts.csv`,
   `user_business_history.csv`, and `daily_notification_summary.csv`.
2. Perception modules for image and voice, smoke-tested on a few real files in `dataset/media/`.
3. Evidence retrieval over `message_history.csv` + `message_events.csv`.
4. Signal extraction combining all of the above.
5. Deterministic safety/urgency rules on the signal object.
6. LLM decision engine using the Section 6 prompt with few-shots drawn from `sample_messages.csv`.
7. Wire into `code/main.py`, run end-to-end, produce `output.csv` for all 110 rows.
8. Build `code/evaluation/main.py`, score against `sample_messages.csv`, iterate on prompt/rules from
   the confusion matrix — not aggregate accuracy alone.
9. Write the no-label-leakage test.
10. README with setup/run instructions and design rationale.
11. Zip the code, gather `output.csv`, and locate the `log.txt` transcript for submission.

## 13. Definition of done

- `output.csv` has exactly 110 rows, one per `message_id` in `dataset/messages.csv`, with the exact
  six columns in the exact order from Section 3.
- `code/evaluation/main.py` runs standalone against `sample_messages.csv` and prints per-field accuracy,
  a confusion matrix, and a distinct callout for safety-critical misclassifications.
- The no-label-leakage test passes.
- README documents setup, how to run both the pipeline and the evaluation, and the design tradeoffs.
