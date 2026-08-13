import os
import json
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
import io

from app.models.base import PrimaryModelAdapter

load_dotenv()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

class GeminiPrimaryAdapter(PrimaryModelAdapter):
    def __init__(self):
        # Yeni google-genai SDK. Ücretsiz kullanıcı hesabında çalışan model: gemini-flash-lite-latest
        # (gemini-2.5-flash/lite yeni kullanıcılara kapalı — bkz. scratch/test_models.py)
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model_name = "gemini-flash-lite-latest"
        
        # PRD Bölüm 16 prompt'unu yükle — prompt metnini kod içine gömme
        prompt_path = os.path.join(os.path.dirname(__file__), "..", "..", "prompts", "primary_v1.txt")
        with open(prompt_path, "r", encoding="utf-8") as f:
            self.base_prompt = f.read()

    def extract(self, image_path: str, defined_expense_types: list) -> dict:
        """
        PRD Bölüm 11 - Hata Yönetimi: 3 deneme + exponential backoff.
        Geçersiz JSON'da 1 kez retry, ardından insan onayına düşür.
        """
        # Görseli bayt olarak oku
        with open(image_path, "rb") as f:
            image_bytes = f.read()

        # Dosya uzantısına göre MIME tipi belirle
        ext = os.path.splitext(image_path)[1].lower()
        mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
        mime_type = mime_map.get(ext, "image/jpeg")

        prompt = self.base_prompt
        if defined_expense_types:
            prompt += f"\n\nBackend'den gelen definedExpenseTypes (öncelikli): {json.dumps(defined_expense_types, ensure_ascii=False)}"

        max_retries = 3
        backoff_factor = 2
        last_error = None

        for attempt in range(1, max_retries + 1):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                        prompt,
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                    )
                )

                raw_text = response.text.strip()
                # Bazen model ``` json ``` bloğu içinde dönebilir, temizle
                if raw_text.startswith("```"):
                    raw_text = raw_text.split("```")[-2] if "```" in raw_text else raw_text
                    raw_text = raw_text.replace("json", "").strip()

                return json.loads(raw_text)

            except json.JSONDecodeError as e:
                print(f"[GeminiPrimary] JSON Hatası (Deneme {attempt}): {e}")
                last_error = e
                if attempt == max_retries:
                    raise ValueError(f"Geçersiz JSON döndü: {raw_text[:200]}")

            except Exception as e:
                print(f"[GeminiPrimary] API Hatası (Deneme {attempt}): {e}")
                last_error = e
                if attempt == max_retries:
                    raise Exception(f"Birincil model timeout/hata: {str(e)}")

            time.sleep(backoff_factor ** attempt)

        return {}
