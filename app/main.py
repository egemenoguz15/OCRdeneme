"""The web server: one page and one upload address."""

import io
import os
import uuid
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import images
from .config import ROOT, load_config
from .reader import GeminiReader, ReadingFailed
from .store import Store

MAX_BYTES = 15 * 1024 * 1024


def create_app(data_dir: Path = ROOT / "data", reader=None) -> FastAPI:
    load_dotenv(ROOT / ".env")
    config = load_config()
    reader = reader or GeminiReader(os.environ.get("GEMINI_API_KEY", ""), config.reading.model)
    pictures = data_dir / "uploads"
    pictures.mkdir(parents=True, exist_ok=True)
    store = Store(data_dir / "receipts.db")

    app = FastAPI(title="Fiş Okuyucu")
    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

    @app.get("/", include_in_schema=False)
    def page() -> FileResponse:
        return FileResponse(ROOT / "static" / "index.html")

    @app.post("/upload")
    def upload(
        file: Annotated[UploadFile, File()], skip_duplicate: Annotated[bool, Form()] = False
    ) -> dict:
        data = file.file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "Dosya 15 MB'tan büyük olamaz.")
        try:
            image = images.load_image(data, config.images.max_long_edge)
        except images.UnreadableFile:
            raise HTTPException(415, "Bu dosya açılamadı. Fotoğraf veya PDF yükleyin.") from None

        receipt_id = str(uuid.uuid4())
        quality = images.measure_quality(image, config.images)
        mark = images.fingerprint(image)

        def finish(status: str, message: str | None = None, result=None) -> dict:
            store.add(receipt_id, status, mark, quality.sharpness, quality.brightness,
                      result and result.model_dump_json())
            return {
                "receipt_id": receipt_id, "status": status, "message": message,
                "warning": quality.problem, "result": result,
                "check": result.fields_to_check(config.reading.confidence_min) if result else [],
            }

        if quality.problem and config.images.reject_poor_quality:
            return finish("rejected_quality", f"{quality.problem} Yeniden çekip yükleyin.")
        if images.has_several_receipts(image):
            return finish("rejected_multiple", "Birden fazla fiş görünüyor. Tek tek yükleyin.")
        if not skip_duplicate:
            day = store.find_duplicate(mark, config.duplicates.max_distance,
                                       config.duplicates.days)
            if day:
                return finish("duplicate", f"Bu fiş daha önce yüklenmiş olabilir ({day}).")

        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=90)
        (pictures / f"{receipt_id}.jpg").write_bytes(buffer.getvalue())
        try:
            return finish("done", result=reader.read(buffer.getvalue()))
        except ReadingFailed as error:
            return finish("needs_person", f"{error} Fiş, elle kontrol için kaydedildi.")

    return app
