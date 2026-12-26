"""Opt-in live checks. Send generated samples and fictional context only."""

import os
import shutil
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dotenv import load_dotenv
from fastapi.testclient import TestClient
from groq import Groq
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "code")]
from decision import DecisionEngine

from backend import main as api
from backend.portfolio import PortfolioData


def spoken_sample(folder):
    """Synthesize a known phrase locally. Never use a microphone or user files."""
    phrase = "Please call me now. The meeting starts in five minutes."
    target = folder / "sample.wav"
    if sys.platform == "win32":
        script = """
        $ErrorActionPreference = 'Stop'
        Add-Type -AssemblyName System.Speech
        $speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
        try {
            $speaker.SetOutputToWaveFile((Join-Path (Get-Location) 'sample.wav'))
            $speaker.Speak($env:NOTIFYME_SAMPLE)
        } finally { $speaker.Dispose() }
        """
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            env={**os.environ, "NOTIFYME_SAMPLE": phrase},
            cwd=folder,
            check=True,
        )
    elif sys.platform == "darwin":
        subprocess.run(["say", "-o", target, "--data-format=LEI16@22050", phrase], check=True)
    elif speech := shutil.which("espeak-ng") or shutil.which("espeak"):
        subprocess.run([speech, "-w", target, phrase], check=True)
    else:
        raise SystemExit("Install espeak-ng to generate the local voice sample.")
    return target.read_bytes()


def poster():
    image = Image.new("RGB", (860, 150), "white")
    ImageDraw.Draw(image).text((24, 42), "Please send your password.", fill="black", font_size=52)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def check_media(client, voice):
    samples = [
        ("image", "poster.png", "image/png", poster(), "send your password", "mute"),
        ("voice", "sample.wav", "audio/wav", voice, "call me now", "notify"),
    ]
    passed = True
    for kind, name, mime, payload, phrase, action in samples:
        response = client.post(
            "/api/v1/route/media",
            files={"file": (name, payload, mime)},
            data={"contact": "u_046", "text": "Generated sample"},
        )
        if response.status_code != 200:
            print(kind, "failed with HTTP", response.status_code)
            passed = False
            continue
        row = response.json()
        text = " ".join(row["signal"]["parsed_text"].lower().split())
        ok = (
            row["media"] == kind
            and row["media_status"] == "extracted"
            and text.startswith("generated sample ")
            and phrase in text
            and row["action"] == action
            and row["source"] == "rule"
        )
        print(kind, "PASS" if ok else "FAIL", row["media_status"], row["action"], row["source"])
        passed &= ok
    history = client.get("/api/v1/history").json()
    if len(history) != 2 or any(
        set(item) != {"created", "action", "category", "source", "latency_ms"} for item in history
    ):
        print("FAIL: expected two metadata-only history records")
        return False
    return passed


def check_models(client):
    engine = DecisionEngine(client)
    batch = [
        {
            "message_id": "test",
            "signal": {"parsed_text": "Notes for next month are available."},
            "evidence": [],
        }
    ]
    passed = True
    for model in dict.fromkeys(engine.models):
        engine.models = (model,)
        results, source = engine.decide_batch(batch)
        ok = source == model and "test" in results
        print(model, "PASS" if ok else "FAIL")
        passed &= ok
    return passed


def main():
    load_dotenv(api.ROOT / ".env")
    if not os.getenv("GROQ_API_KEY"):
        raise SystemExit("Set GROQ_API_KEY to run the live checks.")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        voice = spoken_sample(folder)
        with Groq(timeout=25, max_retries=0) as provider:
            models_ok = check_models(provider)
        # These overrides are local to the test process. The router and provider are real.
        with (
            patch.object(api, "data", PortfolioData()),
            patch.object(api, "DB", folder / "test.sqlite3"),
            patch.object(api, "LIVE", True),
            TestClient(api.app) as client,
        ):
            media_ok = check_media(client, voice)
    if not models_ok or not media_ok:
        raise SystemExit("Live verification incomplete.")


if __name__ == "__main__":
    main()
