import os
import json
import google.generativeai as genai
from PIL import Image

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
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-3.5-flash')
        
        img = Image.open(file_path)
        prompt = "Extract any text from this image (OCR) and categorize it as one of: payment, event, promotion, scam, meme, unknown. Output exactly in JSON format: {\"text\": \"extracted text\", \"category\": \"chosen category\"}"
        
        response = model.generate_content(
            [prompt, img],
            generation_config={"response_mime_type": "application/json", "temperature": 0.0}
        )
        
        result = json.loads(response.text)
        result["media_type"] = "image"
        return result
    except Exception as e:
        print(f"Error processing image {file_path}: {e}")
        return {"text": "", "media_type": "image", "category": "unknown"}
