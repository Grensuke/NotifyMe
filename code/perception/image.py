import os
import json
import time
import google.generativeai as genai
from PIL import Image, UnidentifiedImageError
from google.api_core.exceptions import ResourceExhausted

def process_image(file_path: str) -> dict:
    """
    Process image using Gemini Vision to extract OCR text and categorize.
    Returns dictionary with extracted text and structured category.
    """
    if not os.path.exists(file_path):
        return {"text": "", "media_type": "image", "category": "unknown"}

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print(f"Warning: GEMINI_API_KEY not set. Mocking image perception for {file_path}")
        return {"text": "Mocked image OCR", "media_type": "image", "category": "unknown"}

    try:
        img = Image.open(file_path)
    except UnidentifiedImageError:
        print(f"Warning: {file_path} is not a valid image file. Treating as empty image.")
        return {"text": "", "media_type": "image", "category": "unknown"}
    except Exception as e:
        print(f"Error opening image {file_path}: {e}")
        return {"text": "", "media_type": "image", "category": "unknown"}

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-3.5-flash')
    prompt = "Extract any text from this image (OCR) and categorize it as one of: payment, event, promotion, scam, meme, unknown. Output exactly in JSON format: {\"text\": \"extracted text\", \"category\": \"chosen category\"}"
    
    max_retries = 10
    retry_delay = 20

    for attempt in range(max_retries):
        try:
            response = model.generate_content(
                [prompt, img],
                generation_config={"response_mime_type": "application/json", "temperature": 0.0}
            )
            
            raw_text = response.text.strip()
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:]
            if raw_text.startswith("```"):
                raw_text = raw_text[3:]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]
            raw_text = raw_text.strip()
            
            result = json.loads(raw_text)
            result["media_type"] = "image"
            return result
        except ResourceExhausted as e:
            print(f"Rate limited processing image. Waiting {retry_delay} seconds... (Attempt {attempt+1}/{max_retries})")
            time.sleep(retry_delay)
        except Exception as e:
            print(f"Error processing image {file_path}: {e}")
            return {"text": "", "media_type": "image", "category": "unknown"}

    return {"text": "", "media_type": "image", "category": "unknown"}
