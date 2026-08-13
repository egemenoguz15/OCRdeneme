import cv2
import numpy as np
from pathlib import Path
from app.config import cfg

def check_quality(image_path: str) -> dict:
    """
    PRD Bölüm 4.1 - Görüntü Kalite Skoru
    Bulanıklık (Laplacian varyansı) ve parlaklık histogramı kontrolü.
    Gölge modunda çalışır (mode=shadow), yani sadece ölçer ve loglar, reddetmez.
    """
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return {"passed": False, "score": 0, "reason": "Görüntü okunamadı", "shadow_mode": True}

    # Bulanıklık
    laplacian_var = cv2.Laplacian(img, cv2.CV_64F).var()
    
    # Parlaklık
    brightness = np.mean(img)
    
    min_laplacian = cfg["preprocessing"]["laplacian_variance_min"]
    min_bright = cfg["preprocessing"]["brightness_min"]
    max_bright = cfg["preprocessing"]["brightness_max"]
    
    passed = True
    reason = "OK"
    
    if laplacian_var < min_laplacian:
        passed = False
        reason = "Bulanık"
    elif brightness < min_bright:
        passed = False
        reason = "Karanlık"
    elif brightness > max_bright:
        passed = False
        reason = "Çok aydınlık/Parlama"

    # Gölge mod kontrolü
    is_shadow = cfg["preprocessing"]["mode"] == "shadow"
    
    # Skor olarak varyansı dönüyoruz
    return {
        "passed": passed or is_shadow, # Gölge moddaysa her zaman geçer
        "actual_passed": passed,
        "score": float(laplacian_var),
        "brightness": float(brightness),
        "reason": reason if not passed else "OK",
        "shadow_mode": is_shadow
    }
