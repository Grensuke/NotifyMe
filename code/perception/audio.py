import os
import time
import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted

def process_audio(file_path: str) -> dict:
    """
    Process audio using Gemini 1.5 Flash to transcribe voice notes.
    """
    if not os.path.exists(file_path):
        return {"text": "", "media_type": "voice", "category": "unknown"}

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print(f"Warning: GEMINI_API_KEY not set. Mocking audio perception for {file_path}")
        return {"text": "Mocked audio transcription", "media_type": "voice", "category": "unknown"}

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-3.5-flash')
    
    max_retries = 10
    retry_delay = 20

    for attempt in range(max_retries):
        try:
            # Upload the audio file to the Gemini File API
            audio_file = genai.upload_file(file_path)
            
            prompt = "Transcribe this audio file."
            response = model.generate_content([prompt, audio_file])
            
            # Clean up the file from Google's servers
            genai.delete_file(audio_file.name)
            
            return {
                "text": response.text.strip(),
                "media_type": "voice",
                "category": "unknown"
            }
        except ResourceExhausted as e:
            print(f"Rate limited processing audio. Waiting {retry_delay} seconds... (Attempt {attempt+1}/{max_retries})")
            time.sleep(retry_delay)
        except Exception as e:
            print(f"Error processing audio {file_path}: {e}")
            return {"text": "", "media_type": "voice", "category": "unknown"}

    return {"text": "", "media_type": "voice", "category": "unknown"}
