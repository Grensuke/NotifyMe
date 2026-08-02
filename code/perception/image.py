import os
import json
import base64
import time
from groq import Groq

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def process_image(file_path: str) -> dict:
    return process_images_batch([file_path])[0]

def process_images_batch(file_paths: list[str]) -> list[dict]:
    """
    Process multiple images. Groq's vision model does not currently support multiple images in one prompt reliably for JSON array output,
    so we process them sequentially but extremely fast (Groq is very fast).
    """
    if not file_paths:
        return []

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("Warning: GROQ_API_KEY not set. Mocking image perception.")
        return [{"text": "Mocked image OCR", "media_type": "image", "category": "unknown"} for _ in file_paths]

    client = Groq(api_key=api_key)
    results = []

    for file_path in file_paths:
        if not os.path.exists(file_path):
            results.append({"text": "", "media_type": "image", "category": "unknown"})
            continue
            
        try:
            base64_image = encode_image(file_path)
            
            prompt = (
                "Extract any text from this image (OCR) and categorize it as one of: payment, event, promotion, scam, meme, unknown. "
                "Output exactly in JSON format: {\"text\": \"extracted text\", \"category\": \"chosen category\"}"
            )
            
            completion = client.chat.completions.create(
                model="llama-3.2-11b-vision-preview",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                }
                            }
                        ]
                    }
                ],
                temperature=0.0,
                response_format={"type": "json_object"}
            )
            
            raw_text = completion.choices[0].message.content
            result = json.loads(raw_text)
            result["media_type"] = "image"
            results.append(result)
            
        except Exception as e:
            print(f"Error processing image {file_path}: {e}")
            results.append({"text": "", "media_type": "image", "category": "unknown"})
            
    return results
