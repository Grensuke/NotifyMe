"""Opt-in provider smoke check. All payloads are generated here, outside the dataset."""

import sys
import wave
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_loader import ROOT
from decision import DecisionEngine
from perception import process_audio, process_image


def main():
    load_dotenv(ROOT / ".env")
    client = Groq(timeout=25, max_retries=0)
    engine = DecisionEngine(client)
    batch = [
        {
            "message_id": "test",
            "signal": {"parsed_text": "Notes for next month are available."},
            "evidence": [],
        }
    ]
    for model in engine.models:
        engine.models = (model,)
        results, source = engine.decide_batch(batch)
        print(model, "valid" if source and "test" in results else "unavailable")
    image = Image.new("RGB", (520, 110), "white")
    ImageDraw.Draw(image).text((15, 22), "Meeting at noon", fill="black", font_size=48)
    output = BytesIO()
    image.save(output, format="PNG")
    try:
        result = process_image(client, output.getvalue())
        print("OCR contains meeting", "meeting" in result.text.lower())
    except Exception as exc:
        print("Vision request failed", type(exc).__name__, getattr(exc, "status_code", ""))
    silence = BytesIO()
    with wave.open(silence, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        audio.writeframes(bytes(32000))
    try:
        process_audio(client, silence.getvalue())
        print("Audio endpoint accepted a one-second silent WAV")
    except Exception as exc:
        print("Audio request failed", type(exc).__name__, getattr(exc, "status_code", ""))


if __name__ == "__main__":
    main()
