from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import shutil
from pathlib import Path
import uuid
import os
import json

from app.storage.db import init_db
from app.storage.repo import insert_receipt, update_receipt_status, update_receipt_preprocessing, update_receipt_primary
from app.config import cfg

from app.preprocess.normalize import normalize_image
from app.preprocess.quality import check_quality
from app.preprocess.phash import calculate_phash, check_duplicate, add_to_hash_pool
from app.preprocess.multi_receipt import detect_multi_receipt
from app.models.gemini_primary import GeminiPrimaryAdapter

app = FastAPI(title="Mars Expense OCR MVP")

# Statik dosyalar için klasör
STATIC_DIR = Path("static")
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def get_index():
    return FileResponse("static/index.html")

UPLOAD_DIR = Path("data/uploads")

@app.on_event("startup")
def on_startup():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    init_db()

@app.post("/upload")
async def upload_receipt(file: UploadFile = File(...), skip_duplicate: bool = Form(False)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Dosya adı yok")
    
    receipt_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename)[1]
    saved_filename = f"{receipt_id}{ext}"
    file_path = UPLOAD_DIR / saved_filename
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    insert_receipt(receipt_id=receipt_id, image_path=str(file_path))
    
    # --- Faz 2: Ön İşleme ---
    norm_path = normalize_image(str(file_path))
    
    quality_result = check_quality(norm_path)
    if not quality_result["passed"]:
        update_receipt_status(receipt_id, "rejected_quality")
        return {"receipt_id": receipt_id, "status": "rejected", "reason": quality_result["reason"]}
        
    if detect_multi_receipt(norm_path):
        if not cfg["preprocessing"]["multi_receipt_split"]:
            update_receipt_status(receipt_id, "rejected_multi_receipt")
            return {"receipt_id": receipt_id, "status": "rejected", "reason": "Birden fazla fiş tespit edildi, ayrı ayrı yükleyin"}
    
    phash_val = calculate_phash(norm_path)
    
    if not skip_duplicate:
        dup_check = check_duplicate(phash_val)
        if dup_check["is_duplicate"]:
            update_receipt_status(receipt_id, "stopped_duplicate")
            return {"receipt_id": receipt_id, "status": "stopped", "reason": f"Olası mükerrer yükleme (Ref: {dup_check['duplicate_of']})"}

    
    add_to_hash_pool(phash_val, receipt_id)
    update_receipt_preprocessing(receipt_id, norm_path, phash_val, quality_result["score"])
    update_receipt_status(receipt_id, "preprocessed")
    
    # --- Faz 3: Birincil Model (Gemini) ---
    try:
        primary_adapter = GeminiPrimaryAdapter()
        # Mock definedExpenseTypes (örnek liste gönderebiliriz, boş da olabilir)
        primary_result = primary_adapter.extract(norm_path, defined_expense_types=[])
        
        # OCRAccuracy'yi int olarak al (boşsa/okunamıyorsa 0)
        ocr_accuracy = 0
        try:
            ocr_accuracy = int(primary_result.get("OCRAccuracy", 0))
        except ValueError:
            pass
            
        update_receipt_primary(receipt_id, json.dumps(primary_result, ensure_ascii=False), ocr_accuracy)
        update_receipt_status(receipt_id, "primary_done")
        
        return {
            "receipt_id": receipt_id,
            "status": "primary_done",
            "quality_score": quality_result["score"],
            "phash": phash_val,
            "primary_output": primary_result
        }
        
    except Exception as e:
        # PRD Bölüm 11: 3 deneme başarısız olursa kayıt kuyruğa alınır (veya insan onayına düşer)
        update_receipt_status(receipt_id, "pending_human")
        return {
            "receipt_id": receipt_id, 
            "status": "pending_human", 
            "reason": f"Birincil model hatası: {str(e)}"
        }

@app.get("/config")
async def get_config():
    return cfg


