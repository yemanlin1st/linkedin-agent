"""Read-only editorial prioritization. Titles are leads, not verified facts."""
import argparse
import json
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from core.news_watch import list_items

TOPICS={
    "cybersecurity":("cyber","security","ransomware","vulnerability","incident","threat","phishing"),
    "ai":("artificial intelligence","machine learning","ai","llm","model"),
    "standards":("standard","standards","measurement","metrology","conformity","quality","calibration"),
    "engineering":("engineering","software","technology","infrastructure","research"),
    "governance":("governance","risk","compliance","resilience","policy"),
}

def date_of(value):
    try:
        result=parsedate_to_datetime(value)
    except (TypeError,ValueError,OverflowError):
        try: result=datetime.fromisoformat(value.replace("Z","+00:00"))
        except (TypeError,ValueError,AttributeError): return None
    if result.tzinfo is None: return None
    return result.astimezone(timezone.utc)

def rank(rows,now=None,limit=10):
    now=now or datetime.now(timezone.utc)
    if not 1<=limit<=50: raise ValueError("Limit 1–50")
    ranked=[]
    for row in rows:
        title=row["title"].casefold()
        topics=[topic for topic,terms in TOPICS.items() if any(re.search(r"\b"+re.escape(term)+r"\b",title) for term in terms)]
        if not topics: continue
        date=date_of(row.get("published",""))
        days=(now-date).total_seconds()/86400 if date else None
        if days is not None and days < -1: continue
        freshness=3 if days is not None and days<=7 else 2 if days is not None and days<=30 else 0
        ranked.append({**row,"topics":topics,"score":2*len(topics)+freshness,
                       "published_verified":False,"source_review_required":True,
                       "age_days":round(days,1) if days is not None else None})
    return sorted(ranked,key=lambda r:(-r["score"],r["age_days"] if r["age_days"] is not None else float("inf"),r["url"]))[:limit]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit",type=int,default=10)
    args=p.parse_args()
    print(json.dumps(rank(list_items(),limit=args.limit),ensure_ascii=False,indent=2))
