# Fiş Okuyucu (receipt reader)

Upload a photo or PDF of a Turkish receipt or invoice and get the seller, date, total, VAT and expense type as checked, structured data. Built with FastAPI and Google Gemini.

![A made-up market receipt next to the values read from it](docs/result.jpg)

*The receipt is made up, and the values in the screenshot come from a stand-in for the model.*

## What happens to an upload

1. **Prepare.** Photos (including HEIC) and the first page of a PDF are turned upright and shrunk.
2. **Check the picture.** Blurry, dark or overexposed photos get a warning. A photo with several receipts is refused.
3. **Look for duplicates.** An image fingerprint finds a receipt that was already read, even after resizing. You can choose to read it anyway.
4. **Read.** Gemini answers in a fixed JSON format, following the rules in [`app/prompt.txt`](app/prompt.txt).
5. **Validate.** Missing fields and ambiguous numbers such as `1.234,56` are rejected and asked for again, up to three times.
6. **Mark doubts.** Fields the model is unsure about are shown as "Kontrol edin" (please check).

If reading fails, the receipt is kept and marked for a person to handle.

## Run it

Needs Python 3.11 or newer and a [Gemini API key](https://aistudio.google.com/app/apikey).

```bash
git clone https://github.com/egemenoguz15/OCRdeneme.git
cd OCRdeneme
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then add your key to .env
uvicorn --factory app.main:create_app
```

Open http://localhost:8000 and try [`samples/receipt.jpg`](samples/receipt.jpg).

**Privacy:** pictures are sent to Google to be read. The prepared picture and the result are also kept in `data/` on your computer. The server has no login, so do not open it to the internet.

## Settings

Limits, the model name and the duplicate window are in [`config.yaml`](config.yaml). The limits are starting values that have not been tuned on real receipts.

## Known limits

- Reading accuracy has not been measured. Check the values before you use them.
- Only the first page of a PDF is read.
- Two different receipts with nearly the same look can be taken for duplicates.

## Tests

The tests use drawn receipts and a stand-in for Gemini, so they need no key.

```bash
pip install pytest ruff
pytest
ruff check .
```

## Türkçe özet

Türkçe fiş ve faturaların fotoğrafından veya PDF'inden satıcı, tarih, tutar, KDV ve masraf türünü çıkaran bir web uygulaması. Bulanık fotoğrafları, birden fazla fişi ve daha önce yüklenen fişleri fark eder; emin olmadığı alanları kontrol için işaretler. Okuma için Google Gemini kullanır ve ücretsiz alınabilen bir API anahtarı gerektirir.
