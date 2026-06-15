import asyncio
from fastapi import FastAPI
from api.webhook import router as webhook_router
from api.scheduler import start_scheduler

app = FastAPI(title="LinkedIn Agent")

app.include_router(webhook_router)

@app.on_event("startup")
async def startup():
    start_scheduler()

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/run")
async def manual_run():
    from api.scheduler import run_agent
    # asyncio.create_task(run_agent())
    await run_agent()
    return {"status": "agent started"}