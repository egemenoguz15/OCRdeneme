import imagehash
from PIL import Image
from app.config import cfg
from app.storage.db import get_connection

def calculate_phash(image_path: str) -> str:
    """Görüntünün perceptual hash'ini hesaplar."""
    img = Image.open(image_path)
    return str(imagehash.phash(img))

def check_duplicate(phash: str) -> dict:
    """
    PRD Bölüm 4.4 & 8.1 - Görsel Mükerrer Ön-Kontrolü
    Havuzdaki pHash değerleriyle Hamming mesafesini karşılaştırır.
    """
    max_hamming = cfg["preprocessing"]["phash_hamming_max"]
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT phash, receipt_id FROM hash_pool")
    rows = cursor.fetchall()
    conn.close()
    
    target_hash = imagehash.hex_to_hash(phash)
    
    for row in rows:
        pool_hash = imagehash.hex_to_hash(row['phash'])
        if target_hash - pool_hash <= max_hamming:
            return {"is_duplicate": True, "duplicate_of": row['receipt_id']}
            
    return {"is_duplicate": False}

def add_to_hash_pool(phash: str, receipt_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO hash_pool (phash, receipt_id) VALUES (?, ?)",
            (phash, receipt_id)
        )
        conn.commit()
    except Exception:
        pass # Ignore duplicates in pool
    finally:
        conn.close()
