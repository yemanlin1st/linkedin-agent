import asyncio
import hmac
import os
from dotenv import load_dotenv
load_dotenv(override=False)
from fastapi import FastAPI, Header, HTTPException
from api.webhook import router as webhook_router
from api.scheduler import start_scheduler, scheduler

app = FastAPI(title="LinkedIn Agent — controlled staging")
app.include_router(webhook_router)

@app.on_event("startup")
async def startup():
    if os.getenv("ENABLE_SCHEDULER", "false").lower() == "true":
        start_scheduler()

@app.on_event("shutdown")
async def shutdown():
    if scheduler.running:
        scheduler.shutdown(wait=False)

@app.get("/health")
async def health():
    return {"status": "ok", "mode": "draft-only", "scheduler_running": scheduler.running}

@app.post("/run")
async def manual_run(authorization: str = Header(default="")):
    token = os.getenv("AGENT_RUN_TOKEN", "")
    if len(token) < 32 or not hmac.compare_digest(authorization, "Bearer " + token):
        raise HTTPException(status_code=403, detail="Forbidden")
    if os.getenv("ENABLE_GENERATION", "false").lower() != "true":
        raise HTTPException(status_code=503, detail="Generation disabled")
    from api.scheduler import run_agent
    await run_agent()
    return {"status": "draft run completed"}
