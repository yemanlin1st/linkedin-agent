"""Human-attested source notes and atomic provenance binding; draft-only."""
import hashlib
import json
import time
import uuid
from core.drafts import session
from core.news_watch import init as init_news
from core.local_editor import compose

def source_draft(url, facts, language, reviewed, path=None):
    if reviewed is not True:
        raise ValueError("Explicit human source review required")
    if language not in ("fr","en"):
        raise ValueError("Unsupported language")
    if not isinstance(facts,str) or not 1<=len(facts.strip())<=1400:
        raise ValueError("Provide 1–1400 characters of reviewed notes")
    with session(path) as db:
        init_news(db)
        source=db.execute("SELECT * FROM news_items WHERE url=?",(url,)).fetchone()
        if source is None:
            raise ValueError("Unknown collected source")
        source=dict(source)
    notes=facts.strip()
    proof=json.dumps({"source":source,"notes":notes,"language":language},sort_keys=True,ensure_ascii=False)
    evidence=hashlib.sha256(proof.encode()).hexdigest()
    # Preflight before expensive inference; final check below is transactional.
    with session(path) as db:
        exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='draft_provenance'").fetchone()
        if exists and db.execute("SELECT 1 FROM draft_provenance WHERE evidence_sha256=?",(evidence,)).fetchone():
            raise ValueError("A draft already exists for these source notes and language")
    body=compose(source["title"][:160],notes,language).strip()
    if not body or len(body)>3000:
        raise ValueError("Invalid generated draft")
    item={"id":str(uuid.uuid4()),"body":body,"digest":hashlib.sha256(body.encode()).hexdigest(),"status":"pending","created":int(time.time())}
    with session(path) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS draft_provenance (
            draft_id TEXT PRIMARY KEY REFERENCES drafts(id),
            evidence_sha256 TEXT UNIQUE NOT NULL, evidence_json TEXT NOT NULL,
            review_kind TEXT NOT NULL, reviewed_at INTEGER NOT NULL)""")
        old=db.execute("SELECT draft_id FROM draft_provenance WHERE evidence_sha256=?",(evidence,)).fetchone()
        if old:
            raise ValueError("A draft already exists for these source notes and language")
        db.execute("INSERT INTO drafts(id,body,digest,status,created) VALUES(:id,:body,:digest,:status,:created)",item)
        db.execute("INSERT INTO draft_provenance VALUES(?,?,?,?,?)",(item["id"],evidence,proof,"human_attested",int(time.time())))
    return {**item,"source_url":url,"evidence_sha256":evidence,"review_kind":"human_attested"}

def provenance(draft_id,path=None):
    with session(path) as db:
        exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='draft_provenance'").fetchone()
        if not exists: return None
        row=db.execute("SELECT * FROM draft_provenance WHERE draft_id=?",(draft_id,)).fetchone()
        return dict(row) if row else None
