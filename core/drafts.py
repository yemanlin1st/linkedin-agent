"""Durable, local-only editorial queue. No external side effects."""
from contextlib import contextmanager
import hashlib
import os
import sqlite3
import time
import uuid
from pathlib import Path

def connect(path=None):
    target = Path(path or os.environ.get("AGENT_DB_PATH", str(Path.home()/".local/share/pefy-linkedin/drafts.sqlite3"))).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(target, os.O_CREAT | os.O_RDWR, 0o600)
    os.close(fd)
    db = sqlite3.connect(target, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS drafts (
        id TEXT PRIMARY KEY, body TEXT NOT NULL, digest TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('pending','approved','skipped')),
        created INTEGER NOT NULL, decided INTEGER)""")
    return db

@contextmanager
def session(path=None):
    db = connect(path)
    try:
        with db:
            yield db
    finally:
        db.close()

def create_draft(body, path=None):
    body = body.strip()
    if not body or len(body)>3000:
        raise ValueError("Draft must contain 1 to 3000 characters")
    item = {"id":str(uuid.uuid4()), "body":body, "digest":hashlib.sha256(body.encode()).hexdigest(),
            "status":"pending", "created":int(time.time())}
    with session(path) as db:
        db.execute("INSERT INTO drafts(id,body,digest,status,created) VALUES(:id,:body,:digest,:status,:created)",item)
    return item

def list_drafts(path=None):
    with session(path) as db:
        return [dict(r) for r in db.execute("SELECT * FROM drafts ORDER BY created DESC LIMIT 100")]

def decide(id, digest, decision, path=None):
    if decision not in ("approved","skipped"):
        raise ValueError("Invalid decision")
    with session(path) as db:
        cur=db.execute("UPDATE drafts SET status=?,decided=? WHERE id=? AND digest=? AND status='pending'",
                       (decision,int(time.time()),id,digest))
        if cur.rowcount!=1:
            raise ValueError("Draft not found, changed or already decided")
        return dict(db.execute("SELECT * FROM drafts WHERE id=?",(id,)).fetchone())
