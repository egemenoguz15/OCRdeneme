import cv2
from pathlib import Path
import fitz  # PyMuPDF
from PIL import Image
import pillow_heif
from app.config import cfg
import uuid

def normalize_image(image_path: str) -> str:
    """
    PRD Bölüm 4.2 - Format ve Çözünürlük Normalizasyonu
    HEIC ve PDF -> JPEG. Deskew (basit). Uzun kenar ~1568 px.
    Döndürülen değer, normalleştirilmiş yeni görüntünün yoludur.
    """
    path = Path(image_path)
    ext = path.suffix.lower()
    
    img = None
    
    # 1. Format Dönüşümü
    if ext == ".pdf":
        doc = fitz.open(image_path)
        # MVP: İlk sayfayı render et. (Çoklu sayfa birleştirme karmaşıklığı MVP'de atlandı)
        page = doc.load_page(0)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2)) # Yüksek çözünürlükte al
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    elif ext in [".heic", ".heif"]:
        heif_file = pillow_heif.read_heif(image_path)
        img = Image.frombytes(
            heif_file.mode, 
            heif_file.size, 
            heif_file.data,
            "raw",
        )
    else:
        img = Image.open(image_path).convert("RGB")
        
    # 2. Çözünürlük Normalizasyonu (Max Long Edge)
    max_edge = cfg["preprocessing"]["max_long_edge_px"]
    width, height = img.size
    if max(width, height) > max_edge:
        if width > height:
            new_w = max_edge
            new_h = int(height * (max_edge / width))
        else:
            new_h = max_edge
            new_w = int(width * (max_edge / height))
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        
    # Geçici dosyaya kaydet
    norm_filename = f"norm_{uuid.uuid4().hex}.jpg"
    norm_path = path.parent / norm_filename
    
    # Deskew (Döndürme düzeltmesi) - MVP'de OpenCV ile basit sınır tespiti yapılabilir
    # Ancak çok maliyetli olmaması için şimdilik atlıyor veya basit exif oryantasyonu uyguluyoruz.
    # Exif orientasyonu PIL tarafından otomatik yapılmıyorsa:
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img)
    
    img.save(norm_path, "JPEG", quality=90)
    return str(norm_path)
