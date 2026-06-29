import sqlite3
import os
from contextlib import contextmanager
from typing import Optional, Dict, Any
from datetime import datetime


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    name TEXT NOT NULL,
                    contact TEXT NOT NULL,
                    source TEXT NOT NULL,
                    comment TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL
                )
            """)
            conn.commit()
    
    def init_db(self):
        """Public method to initialize database tables."""
        self._init_db()
    
    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        except sqlite3.Error as e:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def insert_lead(self, name: str, contact: str, source: str, comment: Optional[str] = None) -> int:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO leads (name, contact, source, comment) VALUES (?, ?, ?, ?)",
                (name, contact, source, comment)
            )
            conn.commit()
            return cursor.lastrowid
    
    def get_lead(self, lead_id: int) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def log_event(self, event_type: str, message: str) -> int:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO events (event_type, message) VALUES (?, ?)",
                (event_type, message)
            )
            conn.commit()
            return cursor.lastrowid
    
    def get_event_latest(self) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT 1")
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_leads(self, limit: int = 100, offset: int = 0) -> list[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM leads ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_events(self, limit: int = 100, offset: int = 0) -> list[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM events ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
            return [dict(row) for row in cursor.fetchall()]


# Global database instance
_db_instance: Optional[Database] = None

def get_db() -> Database:
    global _db_instance
    if _db_instance is None:
        db_path = os.getenv("DATABASE_PATH", "databaseAVB.db")
        _db_instance = Database(db_path)
    return _db_instance

def init_db():
    get_db()._init_db()