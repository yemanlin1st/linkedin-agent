# LinkedIn AI Agent 🤖

An autonomous AI agent that scrapes the latest AI news, generates professional LinkedIn posts in your personal voice, sends them to you for approval via WhatsApp, and publishes directly to LinkedIn — fully automated, twice a week.

LinkedIn AI Agent is a production-grade agentic pipeline built with LangGraph and FastAPI. It runs on a schedule, finds relevant AI content from trusted sources, uses OpenAI to write posts that sound like you (not like AI), and waits for your WhatsApp approval before publishing. You stay in control with a single reply.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent Framework | LangGraph, LangChain |
| LLM | OpenAI GPT-4o-mini |
| Web Scraping | Apify (website-content-crawler) |
| Backend API | FastAPI, Uvicorn |
| Task Scheduling | APScheduler |
| Human Approval | Twilio WhatsApp API |
| State Storage | Redis |
| LinkedIn Publishing | LinkedIn UGC Posts API (OAuth2) |
| Deployment | Render |

---

## Workflow

```
Scheduler triggers (Mon & Thu 8AM)
        │
        ▼
┌─────────────────┐
│   scrape_node   │  Apify crawls 4 AI news sources
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   filter_node   │  Scores & ranks articles by AI relevance keywords
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  generate_node  │  OpenAI writes a LinkedIn post in Vetri's voice
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   verify_node   │  LLM checks word count, tone, structure, hashtags
└────────┬────────┘
         │ passed
         ▼
┌──────────────────────┐
│  human_approval_node │  Saves state to Redis, sends WhatsApp preview
└────────┬─────────────┘
         │
         ▼
    You reply on WhatsApp
    Y  → post it
    E: instruction → regenerate with edits
    S  → skip
         │
         ▼
┌─────────────────┐
│    post_node    │  Publishes to LinkedIn via API, confirms on WhatsApp
└─────────────────┘
```

---

## How to Use

### 1. Clone & Install

```bash
git clone https://github.com/Vetrivel07/linkedin-agent
cd linkedin-agent
uv venv && uv sync
```

### 2. Configure Environment

Create a `.env` file in the root:

```dotenv
OPENAI_API_KEY=sk-proj-...
APIFY_API_TOKEN=apify_api_...
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_WHATSAPP_FROM=whatsapp:+1xxxxxxxxxx
YOUR_WHATSAPP_NUMBER=whatsapp:+1xxxxxxxxxx
LINKEDIN_ACCESS_TOKEN=AQ...
LINKEDIN_URN=urn:li:person:xxxxxxxx
REDIS_URL=redis://localhost:6379
WEBHOOK_BASE_URL=https://your-app.onrender.com
APP_ENV=development
```

### 3. Run Locally

Start Redis:
```bash
redis-server
```

Start the API:
```bash
uvicorn api.main:app --port 8000
```

Expose webhook (for local testing):
```bash
lt --port 8000
```

Trigger a manual run:
```bash
curl -X POST http://127.0.0.1:8000/run
```

---

## Challenges Faced

**1. Apify Dataset Parsing**
The Apify client's `run` object is not subscriptable — using `run["defaultDatasetId"]` raises a `TypeError`. The fix was using the attribute accessor `run.default_dataset_id` instead.

**2. Redis Version Compatibility**
The `redis-py` client sends a `HELLO` command on connection that older Redis versions (3.x) don't support. Fixed by passing `protocol=2` when initializing the Redis client: `redis.from_url(url, protocol=2)`.

**3. LangGraph Human-in-the-Loop**
Resuming a LangGraph graph mid-execution via a webhook requires a persistent checkpointer. The simpler and more reliable solution was to end the graph after sending the WhatsApp message and store full state in Redis, then handle the approval response directly in the webhook without resuming the graph.

**4. Prompt vs Verifier Conflict**
The post generator and quality verifier had conflicting rules — the generator was told to end with hashtags while the verifier required the post to end with a question. This caused every generated post to fail verification in a loop, consuming API tokens. Fixed by aligning both prompts to the same rules.

**5. WatchFiles Interrupting Agent Runs**
Running uvicorn with `--reload` caused WatchFiles to restart the server mid-agent-run, killing the Apify crawl before results could be processed. Fixed by running without `--reload` in production mode.

---

## License

MIT