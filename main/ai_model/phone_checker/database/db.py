# database/db.py — SQLite setup for community reports
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "../data/community.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # dict-like rows
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS reports (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            phone       TEXT NOT NULL,
            report_type TEXT NOT NULL,
            description TEXT,
            ip_hash     TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_reports_phone ON reports(phone);

        CREATE TABLE IF NOT EXISTS phone_cache (
            phone      TEXT PRIMARY KEY,
            data       TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    """)

    conn.commit()
    conn.close()
    print("[DB] Initialized SQLite database.")
