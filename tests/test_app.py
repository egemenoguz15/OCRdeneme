import io
import json
from types import SimpleNamespace

import pytest
from drawing import MARKET, TAXI, draw
from fastapi.testclient import TestClient
from google.genai import errors
from PIL import Image
from pydantic import ValidationError

from app.config import load_config
from app.images import has_several_receipts, load_image, measure_quality
from app.main import create_app
from app.reader import PROMPT, GeminiReader, ReadingFailed
from app.schema import Receipt

ANSWER = {
    "expenseIsValid": True, "ExpenseDocumentType": "Receipt", "CompanyName": "Örnek Market",
    "ReceiptDate": "2026-03-14", "Currency": "TRY", "TaxBase": "Bilinmiyor",
    "TotalAmountWithVAT": "440.00", "AverageVATPercentage": 10,
    "ExpenseType": "Sarf Malzeme Giderleri", "ClosestExpenseTypeName": "Mutfak",
    "Items": [{"ItemIndex": 1, "ProductName": "Ekmek", "VATCost": "0.15", "VATPercentage": "1",
               "AmountWithVAT_TL": "15.00"}],
    "OCRAccuracy": "92",
    "FieldConfidence": {"TotalAmountWithVAT": 95, "TaxBase": 0, "AverageVATPercentage": 80,
                        "ReceiptDate": 96, "Currency": 99},
}


class FakeReader:
    failing = False

    def read(self, jpeg):
        assert jpeg.startswith(b"\xff\xd8")
        if self.failing:
            raise ReadingFailed("Kota doldu.")
        return Receipt.model_validate(ANSWER)


def encode(image, kind="PNG", **options):
    buffer = io.BytesIO()
    image.save(buffer, kind, **options)
    return buffer.getvalue()


@pytest.fixture
def reader():
    return FakeReader()


@pytest.fixture
def upload(tmp_path, reader):
    client = TestClient(create_app(tmp_path, reader))

    def send(data, **form):
        return client.post("/upload", files={"file": ("../fis.png", data)}, data=form)
    send.client, send.folder = client, tmp_path
    return send


def test_receipt_is_read_and_uncertain_fields_are_marked(upload):
    answer = upload(encode(draw(MARKET))).json()
    assert answer["status"] == "done"
    assert answer["result"]["TotalAmountWithVAT"] == "440.00"
    assert answer["check"] == ["TaxBase"]
    assert [f.name for f in (upload.folder / "uploads").iterdir()] == [
        f"{answer['receipt_id']}.jpg"]


def test_same_receipt_is_stopped_once_read(upload):
    upload(encode(draw(MARKET)))
    smaller = encode(draw(MARKET).resize((465, 645)), "JPEG", quality=60)
    assert upload(smaller).json()["status"] == "duplicate"
    assert upload(smaller, skip_duplicate="true").json()["status"] == "done"
    assert upload(encode(draw(TAXI))).json()["status"] == "done"


def test_failed_reading_can_be_tried_again(upload, reader):
    reader.failing = True
    answer = upload(encode(draw(MARKET))).json()
    assert answer["status"] == "needs_person" and "Kota doldu." in answer["message"]
    reader.failing = False
    assert upload(encode(draw(MARKET))).json()["status"] == "done"


def test_two_receipts_in_one_photo_are_refused(upload):
    assert upload(encode(draw(MARKET, TAXI))).json()["status"] == "rejected_multiple"
    assert not has_several_receipts(draw(MARKET))


@pytest.mark.parametrize("data", [b"", b"hello", b"%PDF-1.7 broken", encode(draw(TAXI))[:2000]])
def test_broken_files_get_a_clear_answer(upload, data):
    response = upload(data)
    assert response.status_code in (415, 422)
    assert response.status_code == 422 or "açılamadı" in response.json()["detail"]


def test_large_files_are_refused(upload):
    assert upload(b"0" * (15 * 1024 * 1024 + 1)).status_code == 413


def test_page_is_served(upload):
    assert "Fiş Okuyucu" in upload.client.get("/").text


def test_pdf_and_heic_are_opened():
    pdf = load_image(encode(draw(MARKET), "PDF"), 1000)
    heic = load_image(encode(draw(MARKET), "HEIF"), 1000)
    assert max(pdf.size) == 1000 and heic.size == (620, 860)
    assert measure_quality(pdf, load_config().images).brightness > 100


def test_sideways_photo_is_turned_and_shrunk():
    exif = Image.Exif()
    exif[0x0112] = 6  # Turn 90 degrees clockwise.
    photo = encode(draw(MARKET).rotate(90, expand=True), "JPEG", exif=exif)
    assert load_image(photo, 430).size == (310, 430)


@pytest.mark.parametrize(("image", "word"), [
    (draw(MARKET), None), (Image.new("RGB", (300, 300), "gray"), "bulanık"),
    (draw(MARKET).point(lambda v: v // 8), "karanlık"),
])
def test_quality(image, word):
    limits = load_config().images.model_copy(update={"sharpness_min": 5})
    problem = measure_quality(image, limits).problem
    assert problem is None if word is None else word in problem


def test_answer_rejects_ambiguous_numbers():
    with pytest.raises(ValidationError):
        Receipt.model_validate(ANSWER | {"TotalAmountWithVAT": "1.234,56"})


def test_prompt_asks_for_every_field():
    shape = json.loads(PROMPT.split("<cikti_semasi>")[-1].split("</cikti_semasi>")[0])
    assert set(shape) == set(Receipt.model_fields)


def gemini(*answers):
    waits, queue = [], list(answers)

    def generate_content(**_):
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return SimpleNamespace(text=answer)
    reader = GeminiReader("", "any", wait=waits.append)
    reader.client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    return reader, waits


def test_gemini_is_retried_when_busy_or_unclear():
    reader, waits = gemini(errors.ServerError(503, {}), "not json", json.dumps(ANSWER))
    assert reader.read(b"").CompanyName == "Örnek Market"
    assert waits == [2, 4]


def test_gemini_is_not_retried_for_a_bad_key():
    reader, waits = gemini(errors.ClientError(403, {}))
    with pytest.raises(ReadingFailed, match="API anahtarını"):
        reader.read(b"")
    assert waits == []


def test_missing_key_is_explained():
    with pytest.raises(ReadingFailed, match="GEMINI_API_KEY"):
        GeminiReader("", "any").read(b"")
