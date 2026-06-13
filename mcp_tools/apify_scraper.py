from apify_client import ApifyClient
from core.config import get_settings
import json

settings = get_settings()

SOURCES = [
    "https://tldr.tech/ai",
    "https://huggingface.co/blog",
    "https://www.deeplearning.ai/the-batch/",
    "https://simonwillison.net",
]
def scrape_ai_news(topic: str = None) -> list[dict]:
    client = ApifyClient(settings.apify_api_token)

    run_input = {
        "startUrls": [{"url": url} for url in SOURCES],
        "maxCrawlDepth": 1,
        "maxCrawlPages": 10,
        "crawlerType": "playwright:firefox",
        "useSitemaps": False,
        "saveMarkdown": True,
    }

    run = client.actor("apify/website-content-crawler").call(run_input=run_input)
    dataset_id = run.default_dataset_id
    dataset = client.dataset(dataset_id)
    items = dataset.list_items(clean=True).items

    print(">>> APIFY ITEM COUNT:", len(items))

    articles = []

    for item in items:
        print(">>> APIFY ITEM KEYS:", item.keys())

        text = (
            item.get("markdown")
            or item.get("text")
            or item.get("content")
            or item.get("body")
            or ""
        )

        url = (
            item.get("url")
            or item.get("loadedUrl")
            or item.get("requestedUrl")
            or item.get("pageUrl")
            or ""
        )

        title = (
            item.get("title")
            or item.get("pageTitle")
            or item.get("metadata", {}).get("title")
            or ""
        )

        if isinstance(text, dict):
            text = json.dumps(text)

        text = text.strip()

        print(">>> url:", url)
        print(">>> title:", title)
        print(">>> text length:", len(text))

        if url and len(text) > 200:
            articles.append({
                "url": url,
                "title": title,
                "content": text[:3000],
            })

    print(">>> SCRAPED ARTICLES COUNT:", len(articles))
    return articles[:10]