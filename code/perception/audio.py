import os
from groq import Groq

def process_audio(file_path: str) -> dict:
    return process_audios_batch([file_path])[0]

def process_audios_batch(file_paths: list[str]) -> list[dict]:
    """
    Process multiple audios using Groq's Whisper API.
    """
    if not file_paths:
        return []

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("Warning: GROQ_API_KEY not set. Mocking audio perception.")
        return [{"text": "Mocked audio transcription", "media_type": "voice", "category": "unknown"} for _ in file_paths]

    client = Groq(api_key=api_key)
    results = []
    
    for file_path in file_paths:
        if not os.path.exists(file_path):
            results.append({"text": "", "media_type": "voice", "category": "unknown"})
            continue
            
        try:
            with open(file_path, "rb") as file:
                transcription = client.audio.transcriptions.create(
                  file=(os.path.basename(file_path), file.read()),
                  model="whisper-large-v3",
                )
            
            results.append({
                "text": transcription.text.strip(),
                "media_type": "voice",
                "category": "unknown"
            })
        except Exception as e:
            print(f"Error processing audio {file_path}: {e}")
            results.append({"text": "", "media_type": "voice", "category": "unknown"})
                
    return results
