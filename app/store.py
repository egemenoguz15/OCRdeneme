"""Keeps every upload and its outcome in SQLite."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .images import distance


class Store:
    def __init__(self, path: Path):
        self.path = path
        with self._open() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS receipts (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    sharpness REAL NOT NULL,
                    brightness REAL NOT NULL,
                    result TEXT
                )""")

    @contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path)
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, receipt_id: str, status: str, fingerprint: str, sharpness: float,
            brightness: float, result: str | None = None) -> None:
        with self._open() as db:
            db.execute(
                "INSERT INTO receipts (id, status, fingerprint, sharpness, brightness, result)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (receipt_id, status, fingerprint, sharpness, brightness, result),
            )

    def status(self, receipt_id: str) -> str | None:
        with self._open() as db:
            row = db.execute("SELECT status FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
        return row and row[0]

    def find_duplicate(self, fingerprint: str, max_distance: int, days: int) -> str | None:
        """Date of an earlier, successfully read receipt that looks the same."""
        with self._open() as db:
            rows = db.execute(
                "SELECT fingerprint, date(created_at) FROM receipts WHERE status = 'done'"
                " AND created_at >= datetime('now', ?) ORDER BY created_at DESC",
                (f"-{days} days",),
            ).fetchall()
        return next((day for known, day in rows if distance(known, fingerprint) <= max_distance),
                    None)
