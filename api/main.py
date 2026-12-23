from contextlib import asynccontextmanager
import hmac
import os
from dotenv import load_dotenv
load_dotenv(override=False)
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel
from api.webhook import router as webhook_router
from core.drafts import create_draft, list_drafts, decide

_scheduler = None

def authorize(authorization: str = Header(default="")):
    token = os.getenv("AGENT_RUN_TOKEN", "")
    if len(token)<32 or not hmac.compare_digest(authorization, "Bearer "+token):
        raise HTTPException(status_code=403, detail="Forbidden")

@asynccontextmanager
async def lifespan(app):
    global _scheduler
    if os.getenv("ENABLE_SCHEDULER","false").lower()=="true" and os.getenv("ENABLE_GENERATION","false").lower()=="true":
        from api.scheduler import start_scheduler, scheduler
        start_scheduler()
        _scheduler=scheduler

    try:
        yield
    finally:
        if _scheduler and _scheduler.running:
            _scheduler.shutdown(wait=False)
        _scheduler = None

app = FastAPI(title="LinkedIn Agent — controlled staging", lifespan=lifespan)
app.include_router(webhook_router)

@app.get("/health")
async def health():
    return {"status":"ok","mode":"draft-only","scheduler_running":bool(_scheduler and _scheduler.running),"publication_enabled":False}

class DraftInput(BaseModel):
    body: str
class DecisionInput(BaseModel):
    digest: str
    decision: str

@app.get("/drafts",dependencies=[Depends(authorize)])
def drafts():
    return list_drafts()

@app.post("/drafts",dependencies=[Depends(authorize)])
def draft(data: DraftInput):
    try: return create_draft(data.body)
    except ValueError as exc: raise HTTPException(422, str(exc))

@app.post("/drafts/{draft_id}/decision",dependencies=[Depends(authorize)])
def review(draft_id: str, data: DecisionInput):
    try: return decide(draft_id,data.digest,data.decision)
    except ValueError as exc: raise HTTPException(409,str(exc))

@app.post("/run",dependencies=[Depends(authorize)])
async def manual_run():
    if os.getenv("ENABLE_GENERATION","false").lower()!="true":
        raise HTTPException(503,"Generation disabled")
    if not all(os.getenv(x) for x in ("OPENAI_API_KEY","APIFY_API_TOKEN")):
        raise HTTPException(503,"Generation providers not configured")
    from api.scheduler import run_agent
    await run_agent()
    return {"status":"draft run completed; inspect queue"}

class LocalDraftInput(BaseModel):
    topic: str
    facts: str
    language: str = "fr"

@app.post("/drafts/local", dependencies=[Depends(authorize)])
def local_draft(data: LocalDraftInput):
    from core.local_editor import generate_draft
    try:
        return generate_draft(data.topic,data.facts,data.language)
    except ValueError as exc:
        raise HTTPException(422,str(exc))
    except Exception:
        raise HTTPException(503,"Local generation unavailable; no cloud fallback")

from pydantic import StrictBool

class SourceDraftInput(BaseModel):
    url: str
    facts: str
    language: str = "fr"
    reviewed: StrictBool

@app.post("/drafts/source",dependencies=[Depends(authorize)])
def source_draft_route(data: SourceDraftInput):
    from core.source_drafts import source_draft
    try:
        return source_draft(data.url,data.facts,data.language,data.reviewed)
    except ValueError as exc:
        raise HTTPException(422,str(exc))
    except Exception:
        raise HTTPException(503,"Source draft unavailable")

@app.get("/drafts/{draft_id}/provenance",dependencies=[Depends(authorize)])
def source_provenance(draft_id: str):
    from core.source_drafts import provenance
    result=provenance(draft_id)
    if result is None:
        raise HTTPException(404,"No linked source evidence")
    return result

@app.get("/watch/candidates",dependencies=[Depends(authorize)])
def candidates(limit: int = 10):
    from core.editorial_intel import rank
    from core.news_watch import list_items
    try:
        return rank(list_items(),limit=limit)
    except ValueError as exc:
        raise HTTPException(422,str(exc))

# Local browser console: static code only; all editorial data requires bearer authentication.
from pathlib import Path
from fastapi.responses import FileResponse
_UI_DIR = Path(__file__).resolve().parent
_UI_HEADERS = {
    "Cache-Control":"no-store",
    "Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options":"nosniff",
    "Referrer-Policy":"no-referrer",
    "X-Frame-Options":"DENY",
}
@app.get("/studio",include_in_schema=False)
def studio():
    return FileResponse(_UI_DIR/"editorial_console.html",media_type="text/html",headers=_UI_HEADERS)

@app.get("/studio.js",include_in_schema=False)
def studio_js():
    return FileResponse(_UI_DIR/"editorial_console.js",media_type="application/javascript",headers=_UI_HEADERS)

@app.middleware("http")
async def prevent_private_caching(request,call_next):
    response=await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    return response

@app.get("/operations/status",dependencies=[Depends(authorize)])
def operations_status():
    from core.operations_report import report
    return report()
