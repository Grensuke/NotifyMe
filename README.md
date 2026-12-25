# NotifyMe

**Which messages deserve an interruption?** NotifyMe reads a dataset of WhatsApp-style messages and chooses whether to notify the recipient now, save a message for a digest or mute it. It runs on CSV files and uses Groq for model inference. It does not connect to a live WhatsApp account or change notification settings.

[Run the pipeline](#run-the-pipeline) · [Evaluate 30 examples](#evaluate-the-labelled-sample) · [Decision rules](code/rules/guardrails.py) · [Problem statement](problem_statement.md)

## Three possible decisions

| Action | Example | Reason |
| --- | --- | --- |
| `notify` | “The interview starts in ten minutes.” | The recipient may need to act immediately. |
| `digest` | “Here are the notes from yesterday’s meeting.” | Useful information can wait. |
| `mute` | A repeated promotion from an ignored sender | Previous interactions suggest little value. |

These examples illustrate the policy. The actual decision depends on message content, sender history and the recipient’s preferences.

## How a message moves through the system

```mermaid
flowchart TD
    A[Text, image or voice note] --> B[Extract content and sender signals]
    B --> C{Does a rule decide?}
    C -->|Yes| D[Record the decision]
    C -->|No| E[Retrieve up to three related messages]
    E --> F[Ask the routing model]
    F --> D
    D --> G[Write output.csv]
```

The [signal extractor](code/signals/extractor.py) aggregates interactions such as opens and replies. [Guardrails](code/rules/guardrails.py) check patterns before the routing model runs. Media processing can already involve external inference. For unresolved cases, the [retriever](code/retrieval/evidence_retriever.py) uses TF-IDF to find relevant history. The [decision engine](code/decision/engine.py) supports a fallback model.

## Run the pipeline

Use Python 3.10+ and a [Groq API key](https://console.groq.com). Run these commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell alternative
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a local `.env` containing `GROQ_API_KEY=your_key_here`. Keep the key private. Only process data you are permitted to send to the model provider.

```bash
python -m pytest code/tests/
python code/main.py
```

The [pipeline](code/main.py) reads `dataset/messages.csv` and replaces the root `output.csv`. Save any previous results first. Each row includes the message ID, action, message type, reason, confidence and evidence IDs. The [test](code/tests/test_no_label_leakage.py) checks that extracted signals exclude target columns. Run it in a clean checkout because it creates and removes a directory named `test_dataset`.

## Evaluate the labelled sample

The [evaluator](code/evaluation/main.py) joins predictions and labels on `message_id`. The 110 full-run predictions use different IDs from the 30 labelled examples in `dataset/sample_messages.csv`. Evaluating the full run against those labels yields **zero matching rows**.

**Previously reported sample results** were 28/30 correct actions, 70% correct message types and zero safety-critical misses. The repository does not include the matching sample predictions needed to verify those numbers. Treat them as historical results.

### Run an isolated sample evaluation

Save the following as `evaluate_sample.py` in the repository root and run `python evaluate_sample.py` in the activated environment. It copies the dataset to a temporary directory, removes target columns from the inference input and checks the ID set before scoring. This uses the configured API and can consume quota. The full-run output stays untouched.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

import pandas as pd
from dotenv import load_dotenv

root = Path(__file__).resolve().parent
load_dotenv(root / ".env")
targets = ["action", "message_type", "reason", "confidence", "evidence_message_ids"]

with TemporaryDirectory() as tmp:
    work = Path(tmp)
    data = work / "dataset"
    shutil.copytree(root / "dataset", data)
    labels = pd.read_csv(data / "sample_messages.csv")
    labels.drop(columns=targets).to_csv(data / "messages.csv", index=False)

    def run(script):
        subprocess.run([sys.executable, str(root / "code" / script)], cwd=work, check=True)

    run("main.py")
    predictions = pd.read_csv(work / "output.csv")
    expected = labels["message_id"]
    actual = predictions["message_id"]
    if not (expected.is_unique and actual.is_unique and set(actual) == set(expected)):
        raise ValueError("Expected exactly one prediction per labelled message")
    run("evaluation/main.py")
    predictions.to_csv(root / "sample_predictions.csv", index=False)
```

Check that the evaluator prints **30 matched messages**. Inspect the confusion matrix for urgent notifications muted by mistake and scams sent as notifications. Record the model, dataset version and per-class counts alongside any new accuracy claim. A 30-message sample gives limited evidence about performance on other users.
