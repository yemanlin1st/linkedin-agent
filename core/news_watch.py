"""Read-only public-source watch; no scraping, drafting or publishing."""
import argparse
import json
import time
from urllib.parse import urlsplit
from urllib.error import URLError, HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler
import feedparser
from core.drafts import session

SOURCES = {
    "nist-cyber": "https://www.nist.gov/news-events/cybersecurity/rss.xml",
    "nist-standards": "https://www.nist.gov/news-events/standards/rss.xml",
    "ncsc-uk": "https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml",
}
SOURCE_DOMAINS = {"nist-cyber": {"www.nist.gov","nist.gov"}, "nist-standards": {"www.nist.gov","nist.gov"}, "ncsc-uk": {"www.ncsc.gov.uk","ncsc.gov.uk"}}
MAX_BYTES=2_000_000
MAX_ITEMS=40

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Unexpected feed redirect; review source configuration")

def fetch(source):
    url=SOURCES[source]
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"PEFY-Editorial-RSS/1.0","Accept":"application/rss+xml, application/xml, text/xml"}),timeout=12) as response:
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError("Feed exceeds size limit")
    return parse(source,raw)

def parse(source,raw):
    if source not in SOURCES or len(raw)>MAX_BYTES:
        raise ValueError("Invalid source or size")
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("XML declarations forbidden")
    feed=feedparser.parse(raw)
    if feed.bozo or not feed.version:
        raise ValueError("Invalid RSS/Atom document")
    rows=[]
    for item in feed.entries[:MAX_ITEMS]:
        title=" ".join(str(item.get("title","")).split())[:300]
        url=str(item.get("link",""))
        parts=urlsplit(url)
        if not title or parts.scheme!="https" or parts.hostname not in SOURCE_DOMAINS[source] or parts.username or parts.password or len(url)>2000:
            continue
        rows.append((source,url,title,str(dict(item).get("published") or dict(item).get("updated") or "")[:100],int(time.time())))
    return rows

def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS news_items (
        source TEXT NOT NULL, url TEXT PRIMARY KEY, title TEXT NOT NULL,
        published TEXT, collected INTEGER NOT NULL)""")

def store(rows,path=None):
    with session(path) as db:
        init(db)
        before=db.total_changes
        db.executemany("INSERT OR IGNORE INTO news_items VALUES(?,?,?,?,?)",rows)
        return db.total_changes-before

def list_items(path=None):
    with session(path) as db:
        init(db)
        return [dict(r) for r in db.execute("SELECT * FROM news_items ORDER BY collected DESC,rowid DESC LIMIT 100")]

def fetch_with_retry(source):
    for attempt in range(2):
        try:
            return fetch(source)
        except HTTPError as exc:
            if attempt or exc.code not in (408,429,500,502,503,504):
                raise
        except (TimeoutError, URLError, ConnectionError):
            if attempt:
                raise
        time.sleep(1)
    raise RuntimeError("Unreachable retry state")

def init_collection_state(db):
    db.execute("""CREATE TABLE IF NOT EXISTS collection_state (
        source TEXT PRIMARY KEY, last_attempt INTEGER NOT NULL,
        last_success INTEGER, status TEXT NOT NULL CHECK(status IN ('ok','empty','error')),
        received INTEGER, new_items INTEGER, error_kind TEXT)""")

def record_collection(source, result, path=None):
    now=int(time.time())
    failed="error" in result
    status="error" if failed else ("ok" if result["received"] else "empty")
    with session(path) as db:
        init_collection_state(db)
        db.execute("""INSERT INTO collection_state VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(source) DO UPDATE SET last_attempt=excluded.last_attempt,
            last_success=COALESCE(excluded.last_success,collection_state.last_success),
            status=excluded.status, received=excluded.received,
            new_items=excluded.new_items,error_kind=excluded.error_kind""",
            (source,now,None if failed else now,status,result.get("received"),
             result.get("new"),result.get("error")))

def collect(path=None):
    results={}
    for source in SOURCES:
        try:
            rows=fetch_with_retry(source)
            results[source]={"received":len(rows),"new":store(rows,path)}
        except Exception as exc:
            results[source]={"error":type(exc).__name__}
        record_collection(source,results[source],path)
    return results

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["collect","list"])
    a=p.parse_args()
    result=collect() if a.action=="collect" else list_items()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if a.action=="collect" and any("error" in r for r in result.values()):
        raise SystemExit(1)
