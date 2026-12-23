import asyncio
import os
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from agent.graph import agent_graph
from agent.state import AgentState

scheduler = AsyncIOScheduler(timezone="Africa/Abidjan")

async def run_agent():
    if os.getenv("ENABLE_GENERATION", "false").lower() != "true":
        return
    initial_state: AgentState = {
        "topic":            None,
        "schedule_run":     True,
        "scraped_articles": [],
        "ranked_articles":  [],
        "draft_post":       None,
        "retry_count":      0,
        "verify_passed":    False,
        "verify_feedback":  None,
        "session_id":       None,
        "approval_status":  "pending",
        "edit_instruction": None,
        "posted_url":       None,
        "token_cost":       0.0,
        "error":            None,
    }
    await asyncio.to_thread(agent_graph.invoke, initial_state)

def start_scheduler():
    scheduler.add_job(
        run_agent,
        trigger="cron",
        day_of_week="mon,thu",
        hour=8,
        minute=0,
        id="editorial_draft",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()