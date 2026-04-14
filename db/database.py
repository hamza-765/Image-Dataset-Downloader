import sqlite3
from pathlib import Path
from ..config import DB_PATH

def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filepath TEXT UNIQUE NOT NULL,
            source_url TEXT,
            width INTEGER,
            height INTEGER,
            phash TEXT,                -- perceptual hash for dedup
            auto_tags TEXT,            -- JSON string of tags
            auto_confidence REAL,      -- max confidence among tags
            status INTEGER DEFAULT 0,  -- 0=unreviewed, 1=keep, 2=discard
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def add_image(filepath, source_url=None, width=None, height=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO images (filepath, source_url, width, height) VALUES (?, ?, ?, ?)",
        (filepath, source_url, width, height)
    )
    conn.commit()
    conn.close()

def update_status(image_id, status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE images SET status = ? WHERE id = ?", (status, image_id))
    conn.commit()
    conn.close()

def update_phash(image_id, phash):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE images SET phash = ? WHERE id = ?", (phash, image_id))
    conn.commit()
    conn.close()

def update_auto_tags(image_id, tags_json, confidence):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE images SET auto_tags = ?, auto_confidence = ? WHERE id = ?",
                   (tags_json, confidence, image_id))
    conn.commit()
    conn.close()

def get_all_unreviewed():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, filepath, width, height, auto_tags FROM images WHERE status = 0 ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_image_by_id(image_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM images WHERE id = ?", (image_id,))
    row = cursor.fetchone()
    conn.close()
    return row