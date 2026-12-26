# NotifyMe

[**Try NotifyMe**](https://grensuke.github.io/NotifyMe/) · [28-second walkthrough (MP4)](https://raw.githubusercontent.com/Grensuke/NotifyMe/main/docs/notifyme.mp4) · [How it works](docs/architecture.md) · [Benchmarks](benchmarks/README.md)

**Should a muted group still get your attention when someone asks you to pick up the keys?** NotifyMe checks who was mentioned, how they responded to similar messages and which notifications they opted out of. It decides whether to **notify**, save for a **digest** or **mute** the message.

[![Illustrated preview of the fictional morning brief with three priority messages](docs/briefing.jpg)](https://grensuke.github.io/NotifyMe/)

In the [interactive demo](https://grensuke.github.io/NotifyMe/), choose **Compare → Direct mention**. Only the person asked to pick up the keys gets an alert. Then try **Suspicious link**. Both recipients get the same protection. The demo uses eight fictional messages and recorded offline decisions.

[Quick start](#quick-start) · [Build the demo](#portfolio-demo) · [Walkthrough](docs/demo.md) · [Challenge specification](problem_statement.md)

Built for the HackerRank Orchestrate notification routing challenge and expanded into an interactive project. It works on CSV records and simulated inputs. It does not connect to WhatsApp or change device settings.

## Quick start

**With Docker Compose**, run `docker compose up --build` from the repo root. Visit [the dashboard](http://127.0.0.1:8000) or [the interactive API docs](http://127.0.0.1:8000/docs). The default demo needs no API key.

**With Python 3.13 and Node.js 24**, create a local environment and build the app.

```sh
python -m venv .venv
# PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux instead
# source .venv/bin/activate

python -m pip install -r requirements.txt
python -m backend.demo
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**For a standalone demo**, follow the steps above through the build and open `NotifyMe.html` in a browser. The Python export generates a local snapshot containing message text and historical excerpts. Both the snapshot and the standalone file are excluded from Git. Review them before sharing. The server adds custom text routing, optional uploads and local decision history.

### What to try

- Open **Briefing** and choose **Why now?** to see why a message took priority. Search for **msg_103** and expand **Decision details** to see the reply history.
- Bookmark a message and open **Saved**. The browser remembers saved and read message IDs and your theme choice. The inbox covers multiple recipients in the recorded dataset.
- Select **Compare → Shopping offer** to see the same offer muted for one recipient and queued for the other. On the server, **Custom** compares your text for both recipients. Live attachments are routed for one selected recipient.
- Open **Analytics** with the chart icon to explore 87 text messages, 15 images and 8 voice notes. Offline results use captions and metadata only. Live mode can extract image text and transcribe audio.

## Portfolio demo

For a job application, use the fictional inbox. After installing the Python and frontend dependencies above, run these commands from the project root.

```sh
npm run build:web --prefix frontend
python -m backend.portfolio
```

Open `.runtime/portfolio/index.html` locally or serve that single file on a static host. The build runs the offline router over eight fictional messages, one earlier conversation and four two-recipient comparisons. The page embeds those results and works without FastAPI or a provider account. Custom submissions and uploads require the local server.

Keep `frontend/dist`, `NotifyMe.html` and `frontend/public/demo.json` private when using this export. They can contain challenge messages and history.

### Verify the container

With Docker running and live mode disabled, run `docker compose up --build --wait`, then `python scripts/check_demo.py`. The check loads the frontend assets and 110 records, compares two recipients and verifies that SQLite recorded both synthetic decisions. It adds two history entries. Run `docker compose down` when finished. GitHub Actions runs the same check on pushes and pull requests.

## Evaluation

This is a small project-authored regression suite. The 36 scenarios are synthetic, share the policy's assumptions and have been used during development. They do not estimate performance on real users or the hidden challenge labels.

| Routing strategy | Correct actions | Macro F1 | Scams muted | Reported tokens |
|---|---:|---:|---:|---:|
| Local rules and retrieval | 34/36 | 0.945 | 6/7 | 0 |
| LLM with recipient signals | 28/36 | 0.779 | 6/7 | 15,800 |
| LLM with retrieved history | 31/36 | 0.862 | 7/7 | 15,649 |
| Priority rules, retrieval and LLM | 33/36 | 0.915 | 7/7 | 8,458 |

The hybrid router resolved **18 of 36 messages** before routing-model inference. It used **46.5% fewer reported tokens** than the model-only run. The offline policy scored one more correct action overall but delayed an urgent departure notice and sent a scam to the digest. See [methodology and limitations](benchmarks/README.md) and [saved predictions](benchmarks/comparison/).

## Architecture

```mermaid
flowchart TD
    CLI[CSV pipeline] --> R[Shared Python router]
    UI[React simulator] --> API[FastAPI] --> R
    R --> P[Text, caption, OCR or speech transcript]
    P --> C[Recipient context and conversation history]
    C --> G{Priority rule matched?}
    G -->|Yes| V[Validated decision]
    G -->|No| E[TF-IDF evidence retrieval]
    E --> L[Local policy or structured LLM inference]
    L --> V
    V --> O[CSV or API response]
```

The [router](code/router.py) looks up only earlier messages for the recipient and conversation. [Validation](code/decision/engine.py) matches model responses by ID and rejects invalid actions, confidence scores and evidence references. The original submission contract stays separate from the dashboard's richer decision details.

## Run from the terminal

```sh
python -m pytest code/tests -q
python code/main.py --mode offline --output .runtime/offline.csv
python code/evaluation/main.py
python code/evaluation/retrieval_benchmark.py
python -m backend.demo
```

The last command refreshes the recorded frontend snapshot. Rebuild the frontend to include it. The offline evaluation uses authored scenarios with participant context. For the four-way comparison, see [benchmark commands](benchmarks/README.md).

### Live inference

Copy the settings in [.env.example](.env.example) to a private `.env` and set `GROQ_API_KEY`. To enable custom live requests through the local server, also set `NOTIFYME_LIVE=1` and restart it. The recorded inbox remains offline. Live requests can consume credits and send message text, attachments, signals and selected history to Groq. Use only authorized inputs.

The opt-in smoke check uses the key directly. It tests each configured routing model separately, then uploads a generated PNG and a synthesized English WAV through FastAPI in a separate process with fictional profiles and temporary SQLite storage. It checks the extracted phrases, the expected **Mute** and **Notify** decisions and the metadata-only history. Failures return a nonzero exit code. Speech generation uses Windows PowerShell and System.Speech, macOS `say`, or Linux `espeak-ng` with an English voice. CI uses simulated responses and needs no API key.

```sh
# Generated sample payloads only
python code/evaluation/smoke.py

# Process the supplied challenge data into a separate file
python code/main.py --output .runtime/live.csv

# Produce the official root output.csv, replacing the previous file on success
python code/main.py
```

The original root `output.csv` contains 110 historical predictions. Its IDs have zero overlap with the 30 examples in `dataset/sample_messages.csv`. Those examples are excluded from inference and scoring.

### API

| Endpoint | Purpose |
|---|---|
| `GET /health` | Service status and live-mode availability |
| `GET /api/v1/users` | Demo recipient, group and business IDs |
| `POST /api/v1/route` | Route one text message |
| `POST /api/v1/route/batch` | Route up to ten text messages |
| `POST /api/v1/route/media` | Live JPEG, PNG, MP3 or WAV extraction |
| `GET /api/v1/history` | Recent local decision metadata |
| `GET /api/v1/analytics` | Local request counts and timing |
| `GET /api/v1/demo` | Generate a fresh offline inbox and comparisons |

Try the following JSON body at `POST /api/v1/route`. Change the user to `u_002` to compare results.

```json
{"user":"u_001","contact":"business_003","text":"Save 25% on your next order with this weekend offer."}
```

The service is designed for local demonstration. It has no account authentication. Keep it bound to loopback. See [operating boundaries](docs/architecture.md#operational-boundaries) for privacy, fallback and storage behavior.
