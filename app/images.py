"""Prepares an upload and measures it before it is sent to the model."""

import io
from dataclasses import dataclass
from threading import Lock

import cv2
import imagehash
import numpy as np
import pillow_heif
import pypdfium2
from PIL import Image, ImageOps

from .config import Images

pillow_heif.register_heif_opener()
_pdf_lock = Lock()  # PDFium must not be used by two threads at once.


class UnreadableFile(Exception):
    pass


def load_image(data: bytes, max_long_edge: int) -> Image.Image:
    """Open a photo or the first page of a PDF, upright and no larger than needed."""
    try:
        if data.startswith(b"%PDF-"):
            with _pdf_lock:
                document = pypdfium2.PdfDocument(data)
                try:
                    page = document[0]
                    image = page.render(scale=max_long_edge / max(page.get_size())).to_pil()
                finally:
                    document.close()
        else:
            image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        image = image.convert("RGB")
    except (OSError, ValueError, IndexError, SyntaxError, ZeroDivisionError,
            pypdfium2.PdfiumError, Image.DecompressionBombError) as error:
        raise UnreadableFile from error
    image.thumbnail((max_long_edge, max_long_edge), Image.Resampling.LANCZOS)
    return image


def _gray(image: Image.Image) -> np.ndarray:
    return np.asarray(image.convert("L"))


@dataclass(frozen=True)
class Quality:
    sharpness: float
    brightness: float
    problem: str | None


def measure_quality(image: Image.Image, limits: Images) -> Quality:
    gray = _gray(image)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    problem = None
    if sharpness < limits.sharpness_min:
        problem = "Fotoğraf bulanık görünüyor."
    elif brightness < limits.brightness_min:
        problem = "Fotoğraf çok karanlık."
    elif brightness > limits.brightness_max:
        problem = "Fotoğraf çok parlak."
    return Quality(round(sharpness, 1), round(brightness, 1), problem)


def has_several_receipts(image: Image.Image) -> bool:
    """True when at least two separate shapes each cover a tenth of the picture."""
    gray = _gray(image)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    joined = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    shapes, _ = cv2.findContours(joined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return sum(cv2.contourArea(shape) > gray.size * 0.1 for shape in shapes) > 1


def fingerprint(image: Image.Image) -> str:
    """A hash that stays almost the same when a picture is resized or saved again."""
    return str(imagehash.phash(image))


def distance(first: str, second: str) -> int:
    return imagehash.hex_to_hash(first) - imagehash.hex_to_hash(second)
