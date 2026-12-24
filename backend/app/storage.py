import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

@contextmanager
def db():
    path = Path(os.getenv("HIRELENS_DB","data/history.sqlite3"))
    path.parent.mkdir(parents=True,exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, summary TEXT NOT NULL)")
        yield conn
        conn.commit()
    finally:
        conn.close()

def save(result):
    # No filenames, role, raw resume, job description or external AI output.
    summary = {k:result[k] for k in ("score","similarity","coverage","method","matched","missing")}
    with db() as conn:
        conn.execute("INSERT INTO history (created_at,summary) VALUES (?,?)",(datetime.now(timezone.utc).isoformat(),json.dumps(summary)))

def history():
    with db() as conn:
        return [{"id":r["id"],"created_at":r["created_at"],**json.loads(r["summary"])} for r in conn.execute("SELECT * FROM history ORDER BY id DESC LIMIT 50")]

def clear():
    with db() as conn:
        conn.execute("PRAGMA secure_delete=ON")
        conn.execute("DELETE FROM history")
