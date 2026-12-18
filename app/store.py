import os, sqlite3, threading, uuid
from datetime import datetime, timezone

DB_PATH = os.getenv("DATABASE_PATH", os.path.join(os.path.dirname(__file__), "..", "frontdesk.db"))
# Postgres-ready: swap this module for psycopg/SQLAlchemy using DATABASE_URL; schema mirrors bookings/calls tables.
_lock = threading.Lock()

def _conn():
    c = sqlite3.connect(DB_PATH); c.row_factory = sqlite3.Row; return c

def init_db():
    with _lock, _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS bookings(id TEXT PRIMARY KEY, call_sid TEXT, name TEXT, service TEXT,
          address TEXT, preferred_time TEXT, phone TEXT, status TEXT DEFAULT 'pending', summary TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS calls(call_sid TEXT PRIMARY KEY, phone TEXT, status TEXT, summary TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY, phone TEXT, body TEXT, kind TEXT, created_at TEXT);
        """)

def now(): return datetime.now(timezone.utc).isoformat()

def save_booking(**kw):
    kw.setdefault("id", uuid.uuid4().hex[:12]); kw.setdefault("created_at", now()); kw.setdefault("status","pending")
    cols = ["id","call_sid","name","service","address","preferred_time","phone","status","summary","created_at"]
    with _lock, _conn() as c:
        c.execute(f"INSERT OR REPLACE INTO bookings({','.join(cols)}) VALUES({','.join('?'*len(cols))})",
                  [kw.get(k) for k in cols])
    return kw

def list_bookings():
    with _conn() as c: return [dict(r) for r in c.execute("SELECT * FROM bookings ORDER BY created_at DESC")]

def save_call(call_sid, phone, status, summary=""):
    with _lock, _conn() as c:
        c.execute("INSERT OR REPLACE INTO calls VALUES(?,?,?,?,?)", (call_sid, phone, status, summary, now()))

def list_calls():
    with _conn() as c: return [dict(r) for r in c.execute("SELECT * FROM calls ORDER BY created_at DESC")]

def save_message(phone, body, kind):
    mid = uuid.uuid4().hex[:12]
    with _lock, _conn() as c: c.execute("INSERT INTO messages VALUES(?,?,?,?,?)", (mid, phone, body, kind, now()))
    return {"id": mid, "phone": phone, "body": body, "kind": kind}

def list_messages():
    with _conn() as c: return [dict(r) for r in c.execute("SELECT * FROM messages ORDER BY created_at DESC")]
