from typing import Optional
from .db import get_connection

def insert_receipt(receipt_id: str, image_path: str) -> None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO receipts (id, image_path, status)
        VALUES (?, ?, 'uploaded')
        """,
        (receipt_id, image_path)
    )
    conn.commit()
    conn.close()

def get_receipt_status(receipt_id: str) -> Optional[str]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT status FROM receipts WHERE id = ?", (receipt_id,))
    row = cursor.fetchone()
    conn.close()
    return row['status'] if row else None

def update_receipt_status(receipt_id: str, status: str) -> None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE receipts SET status = ? WHERE id = ?", (status, receipt_id))
    conn.commit()
    conn.close()

def update_receipt_preprocessing(receipt_id: str, norm_path: str, phash: str, quality_score: float) -> None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE receipts 
        SET image_path = ?, phash = ?, quality_score = ?
        WHERE id = ?
        """,
        (norm_path, phash, quality_score, receipt_id)
    )
    conn.commit()
    conn.close()

def update_receipt_primary(receipt_id: str, primary_json: str, ocr_accuracy: int) -> None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE receipts 
        SET primary_json = ?, ocr_accuracy = ?
        WHERE id = ?
        """,
        (primary_json, ocr_accuracy, receipt_id)
    )
    conn.commit()
    conn.close()


