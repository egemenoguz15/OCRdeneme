import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "data" / "mvp.db"

def get_connection():
    # Ensure data directory exists
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Receipts table (Bölüm 5)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS receipts (
            id TEXT PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            image_path TEXT,
            phash TEXT,
            logical_hash TEXT,
            status TEXT,
            primary_json TEXT,
            secondary_json TEXT,
            final_json TEXT,
            ocr_accuracy INTEGER,
            quality_score REAL,
            secondary_called BOOLEAN,
            secondary_reason TEXT,
            referee_decision TEXT,
            referee_detail TEXT,
            flags TEXT,
            needs_human BOOLEAN,
            human_decision TEXT,
            latency_ms INTEGER
        )
    """)

    # Corrections table (Bölüm 10 kalibrasyon seti)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS corrections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_id TEXT,
            field_name TEXT,
            old_value TEXT,
            new_value TEXT,
            corrected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            corrected_by TEXT
        )
    """)

    # Hash pool (Bölüm 4.4 - şirket bazlı)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hash_pool (
            phash TEXT PRIMARY KEY,
            receipt_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Events table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_id TEXT,
            level TEXT,
            code TEXT,
            message TEXT,
            payload TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Expense types table (Mock definedExpenseTypes)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expense_types (
            id INTEGER PRIMARY KEY,
            aux_code2 TEXT,
            item_name TEXT
        )
    """)

    conn.commit()
    conn.close()
