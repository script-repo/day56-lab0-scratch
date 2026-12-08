import os, sqlite3
from contextlib import contextmanager
@contextmanager
def db():
    with sqlite3.connect(os.getenv("DB_PATH","/tmp/day56.db")) as conn:
        conn.row_factory=sqlite3.Row
        conn.execute("CREATE TABLE IF NOT EXISTS complaints(id INTEGER PRIMARY KEY, text TEXT NOT NULL, received_date TEXT NOT NULL, channel TEXT NOT NULL, classification TEXT, draft TEXT, status TEXT DEFAULT 'pending')")
        conn.execute("CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, complaint_id INTEGER, actor TEXT, ts TEXT, action TEXT, before TEXT, after TEXT)")
        yield conn
