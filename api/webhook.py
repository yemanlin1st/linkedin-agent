import json
import asyncio
import redis
from fastapi import APIRouter, Form
from mcp_tools.linkedin_poster import post_to_linkedin
from core.config import get_settings
from twilio.rest import Client

settings = get_settings()
r = redis.from_url(settings.redis_url, protocol=2)
router = APIRouter()

@router.post("/webhook/whatsapp")
async def whatsapp_webhook(
    Body: str = Form(...),
    From: str = Form(...),
):
    text = Body.strip()

    keys = r.keys("session:*")
    if not keys:
        return {"status": "no active session"}

    session_key = keys[-1]
    raw = r.get(session_key)
    if not raw:
        return {"status": "session expired"}

    state = json.loads(raw)
    draft = state.get("draft_post", "")

    if text.upper() == "Y":
        r.delete(session_key)
        try:
            post_url = post_to_linkedin(draft)
            client = Client(
                settings.twilio_account_sid,
                settings.twilio_auth_token
            )
            client.messages.create(
                from_=settings.twilio_whatsapp_from,
                to=settings.your_whatsapp_number,
                body=f"✅ Posted!\n{post_url}",
            )
            return {"status": "posted"}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    elif text.upper().startswith("E:"):
        r.delete(session_key)
        edit_instruction = text[2:].strip()

        async def run_with_edit():
            from agent.graph import agent_graph
            new_state = {
                **state,
                "edit_instruction": edit_instruction,
                "approval_status":  "pending",
                "verify_passed":    False,
                "verify_feedback":  None,
                "retry_count":      0,
                "draft_post":       None,
                "posted_url":       None,
                "scraped_articles": [],
            }
            await asyncio.to_thread(agent_graph.invoke, new_state)

        asyncio.create_task(run_with_edit())
        return {"status": "regenerating"}

    elif text.upper() == "S":
        r.delete(session_key)
        return {"status": "skipped"}

    return {"status": "unrecognised reply"}