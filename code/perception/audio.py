import os
import google.generativeai as genai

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

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-3.5-flash')
        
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
    except Exception as e:
        print(f"Error processing audio {file_path}: {e}")
        return {"text": "", "media_type": "voice", "category": "unknown"}
