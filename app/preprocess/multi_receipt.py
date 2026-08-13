import cv2
import numpy as np

def detect_multi_receipt(image_path: str) -> bool:
    """
    PRD Bölüm 4.3 - Çoklu Fiş Tespiti
    MVP'de bölme yapılmaz, yalnızca birden fazla belirgin dikdörtgen/fiş alanı 
    varsa tespit edilir ve reddedilmek üzere işaretlenir.
    """
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return False
        
    # Basit kenar bulma ve kontur tespiti
    blurred = cv2.GaussianBlur(img, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)
    
    # Morfolojik işlemlerle konturları birleştir
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
    closed = cv2.morphologyEx(edged, cv2.MORPH_CLOSE, kernel)
    
    contours, _ = cv2.findContours(closed.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Belirli bir alanın üzerindeki konturları say (örneğin toplam alanın %10'undan büyük)
    total_area = img.shape[0] * img.shape[1]
    min_area_threshold = total_area * 0.10
    
    significant_contours = 0
    for c in contours:
        if cv2.contourArea(c) > min_area_threshold:
            significant_contours += 1
            
    # Eğer 1'den fazla belirgin büyük alan varsa çoklu fiş kabul et
    return significant_contours > 1
