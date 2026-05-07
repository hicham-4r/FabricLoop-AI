import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path("fabricloop.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS inspections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        saved_path TEXT,
        source TEXT DEFAULT 'unknown',
        captured_at TEXT NOT NULL,
        top_class TEXT,
        confidence REAL,
        score INTEGER,
        decision TEXT,
        recommendation TEXT,
        detections_json TEXT
    )
    """)

    conn.commit()
    conn.close()


def save_inspection(result: dict, source: str = "unknown"):
    detections = result.get("detections", [])

    top_class = None
    confidence = None

    if detections:
        top = max(detections, key=lambda d: d.get("confidence", 0))
        top_class = top.get("class")
        confidence = float(top.get("confidence", 0))

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO inspections (
        filename,
        saved_path,
        source,
        captured_at,
        top_class,
        confidence,
        score,
        decision,
        recommendation,
        detections_json
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        result.get("filename", ""),
        result.get("saved_path", ""),
        source,
        datetime.now().isoformat(timespec="seconds"),
        top_class,
        confidence,
        result.get("score", 0),
        result.get("decision", ""),
        result.get("recommendation", ""),
        json.dumps(detections, ensure_ascii=False)
    ))

    conn.commit()
    conn.close()


def get_latest_inspection():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT *
    FROM inspections
    ORDER BY id DESC
    LIMIT 1
    """)

    row = cur.fetchone()
    conn.close()

    if row is None:
        return None

    result = dict(row)
    try:
        result["detections"] = json.loads(result["detections_json"] or "[]")
    except Exception:
        result["detections"] = []

    return result