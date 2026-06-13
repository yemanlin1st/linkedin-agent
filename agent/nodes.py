import uuid
import json
import redis
from agent.state import AgentState
from mcp_tools.apify_scraper import scrape_ai_news
from mcp_tools.post_generator import generate_post
from mcp_tools.content_verifier import verify_post
from mcp_tools.linkedin_poster import post_to_linkedin
from core.config import get_settings
from twilio.rest import Client

settings = get_settings()
r = redis.from_url(settings.redis_url, protocol=2)


def scrape_node(state: AgentState) -> AgentState:
    if state.get("ranked_articles"):
        return state
    try:
        articles = scrape_ai_news(topic=state.get("topic"))
        return {**state, "scraped_articles": articles, "error": None}
    except Exception as e:
        return {**state, "scraped_articles": [], "error": str(e)}
    
def filter_node(state: AgentState) -> AgentState:
    if state.get("ranked_articles") and not state.get("scraped_articles"):
        return state

    articles = state.get("scraped_articles", [])
    scored = [] 
    for a in articles:
        score = 0
        content = (a.get("title", "") + a.get("content", "")).lower()
        keywords = [
            "ai", "llm", "machine learning", "agent",
            "openai", "model", "prompt", "rag", "fine-tun"
        ]
        for kw in keywords:
            if kw in content:
                score += 1
        scored.append({**a, "score": score})

    ranked = sorted(scored, key=lambda x: x["score"], reverse=True)
    return {**state, "ranked_articles": ranked[:3]}

def generate_node(state: AgentState) -> AgentState:
    articles = state.get("ranked_articles", [])

    if not articles:
        print(">>> generate_node: NO ARTICLES - returning early")
        return {**state, "error": "no articles to generate from"}

    top = articles[0]
    content = f"Title: {top['title']}\n\n{top['content']}"
    
    # pass previous feedback as instruction so it self-corrects
    feedback = state.get("verify_feedback", "")
    instruction = state.get("edit_instruction", "")
    if feedback and feedback != "looks good" and not instruction:
        instruction = f"Previous attempt failed because: {feedback}. Fix this."

    post, cost = generate_post(content, instruction)

    return {
        **state,
        "draft_post":       post,
        "token_cost":       state.get("token_cost", 0) + cost,
        "retry_count":      state.get("retry_count", 0),
        "edit_instruction": None,
    }

def verify_node(state: AgentState) -> AgentState:
    post = state.get("draft_post", "")
    passed, feedback = verify_post(post)
    return {
        **state,
        "verify_passed":   passed,
        "verify_feedback": feedback,
        "retry_count":     state.get("retry_count", 0) + (0 if passed else 1),
    }


def human_approval_node(state: AgentState) -> AgentState:
    session_id = str(uuid.uuid4())
    draft      = state.get("draft_post", "")

    save_state = {**state, "session_id": session_id}
    r.setex(f"session:{session_id}", 3600, json.dumps(save_state))

    client = Client(
        settings.twilio_account_sid,
        settings.twilio_auth_token
    )

    message = (
        f"*LinkedIn post ready*\n\n"
        f"{draft}\n\n"
        f"---\n"
        f"Reply:\n"
        f"*Y* — post it\n"
        f"*E: your instruction* — edit it\n"
        f"*S* — skip\n\n"
        f"Session: {session_id[:8]}"
    )

    client.messages.create(
        from_=settings.twilio_whatsapp_from,
        to=settings.your_whatsapp_number,
        body=message,
    )

    return {**state, "session_id": session_id, "approval_status": "pending"}


def post_node(state: AgentState) -> AgentState:

    try:
        post_url = post_to_linkedin(state.get("draft_post", ""))
        client = Client(
            settings.twilio_account_sid,
            settings.twilio_auth_token
        )
        client.messages.create(
            from_=settings.twilio_whatsapp_from,
            to=settings.your_whatsapp_number,
            body=f"Posted! {post_url}",
        )

        return {**state, "posted_url": post_url, "error": None}
    except Exception as e:
        return {**state, "error": str(e)}


def end_node(state: AgentState) -> AgentState:
    # only delete session if already posted or skipped, NOT if pending
    if state.get("approval_status") not in ("pending",):
        session_id = state.get("session_id")
        if session_id:
            r.delete(f"session:{session_id}")

    print(f"Run complete — cost: ${state.get('token_cost', 0):.4f} | posted: {state.get('posted_url', 'not posted')}")
    return state