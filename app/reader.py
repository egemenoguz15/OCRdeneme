"""Reads a receipt with Google Gemini."""

import logging
import time
from pathlib import Path

import httpx
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from .schema import Receipt

log = logging.getLogger(__name__)
PROMPT = (Path(__file__).parent / "prompt.txt").read_text(encoding="utf-8")
ATTEMPTS = 3


class ReadingFailed(Exception):
    """The message is shown to the user."""


class GeminiReader:
    def __init__(self, api_key: str, model: str, wait=time.sleep):
        self.model = model
        self.wait = wait
        options = types.HttpOptions(timeout=60_000)  # milliseconds
        self.client = genai.Client(api_key=api_key, http_options=options) if api_key else None

    def read(self, jpeg: bytes) -> Receipt:
        if not self.client:
            raise ReadingFailed("GEMINI_API_KEY ayarlanmamış.")
        reason = ""
        for attempt in range(1, ATTEMPTS + 1):
            try:
                answer = self.client.models.generate_content(
                    model=self.model,
                    contents=[types.Part.from_bytes(data=jpeg, mime_type="image/jpeg"), PROMPT],
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                return Receipt.model_validate_json(answer.text or "")
            except ValidationError as error:
                log.warning("Attempt %d: unexpected answer: %s", attempt, error)
                reason = "Model beklenen biçimde yanıt vermedi."
            except errors.APIError as error:
                log.warning("Attempt %d: Gemini error %s", attempt, error.code)
                if error.code != 429 and error.code < 500:
                    raise ReadingFailed(
                        "Gemini isteği kabul etmedi. API anahtarını ve model adını kontrol edin."
                    ) from error
                reason = "Gemini şu anda yanıt vermiyor veya kota doldu."
            except httpx.HTTPError as error:
                log.warning("Attempt %d: no connection: %r", attempt, error)
                reason = "Gemini'ye ulaşılamadı."
            if attempt < ATTEMPTS:
                self.wait(2**attempt)
        raise ReadingFailed(reason)
