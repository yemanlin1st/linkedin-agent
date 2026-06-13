import requests
from core.config import get_settings

settings = get_settings()

def post_to_linkedin(text: str) -> str:
    url = "https://api.linkedin.com/v2/ugcPosts"

    headers = {
        "Authorization": f"Bearer {settings.linkedin_access_token}",
        "Content-Type":  "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    payload = {
        "author": settings.linkedin_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": text
                },
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        },
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()

    post_id  = response.headers.get("x-restli-id", "unknown")
    post_url = f"https://www.linkedin.com/feed/update/{post_id}"

    return post_url