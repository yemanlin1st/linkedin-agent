"""Read-only operational report for an authorized local orchestrator. No content or secrets."""
import json
from core.drafts import session
from core.news_watch import init as init_news, init_collection_state, SOURCES
from datetime import datetime,timezone

def report(path=None):
    with session(path) as db:
        init_news(db)
        drafts={r[0]:r[1] for r in db.execute("SELECT status,COUNT(*) FROM drafts GROUP BY status")}
        sources={r[0]:r[1] for r in db.execute("SELECT source,COUNT(*) FROM news_items GROUP BY source")}
        last=db.execute("SELECT MAX(collected) FROM news_items").fetchone()[0]
        init_collection_state(db)
        observed={r["source"]:dict(r) for r in db.execute("SELECT * FROM collection_state")}
        collection={name:observed.get(name,{"source":name,"status":"unknown","last_attempt":None,"last_success":None}) for name in SOURCES}
        linked=0
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='draft_provenance'").fetchone():
            linked=db.execute("SELECT COUNT(*) FROM draft_provenance").fetchone()[0]
    return {"schema":"pefy.linkedin.status.v1","observed_at":datetime.now(timezone.utc).isoformat(),
            "mode":"draft-only","publication_enabled":False,"draft_counts":drafts,
            "reference_counts":sources,"last_new_reference_unix":last,
            "source_bound_drafts":linked,"collection_status":collection,
            "limitations":["last_new_reference_is_not_last_collection","oauth_not_qualified","no_external_publication"]}

if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,indent=2))
