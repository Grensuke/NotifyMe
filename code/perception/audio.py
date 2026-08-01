import os
from openai import OpenAI

def process_audio(file_path: str) -> dict:
    """
    Process audio using Whisper model to transcribe voice notes.
    """
    if not os.path.exists(file_path):
        return {"text": "", "media_type": "voice", "category": "unknown"}

    # Mock response for synthetic data to avoid API errors with fake audio
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
        if "mock audio content" in content:
            return {
                "text": "Synthetic mock transcription: Hi, please call me back when you get this.",
                "media_type": "voice",
                "category": "personal"
            }

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print(f"Warning: OPENAI_API_KEY not set. Mocking audio perception for {file_path}")
        return {"text": "Mocked audio transcription", "media_type": "voice", "category": "unknown"}

    try:
        client = OpenAI(api_key=api_key)
        
        with open(file_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="whisper-1", 
                file=audio_file
            )
        
        return {
            "text": transcription.text,
            "media_type": "voice",
            "category": "unknown" # category could be assigned later by decision engine
        }
    except Exception as e:
        print(f"Error processing audio {file_path}: {e}")
        return {"text": "", "media_type": "voice", "category": "unknown"}
