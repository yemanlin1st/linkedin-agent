"""Private CLI for the local editorial queue; never publishes."""
import argparse
import http.client
import json
import os
import stat
import sys
import uuid
from pathlib import Path

def get_token():
    path = Path.home()/".config/pefy-linkedin/runtime.env"
    if not path.is_file() or path.is_symlink():
        raise RuntimeError("Private configuration missing or invalid")
    info=path.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode)&0o077:
        raise RuntimeError("Private configuration permissions unsafe")
    for line in path.read_text().splitlines():
        if line.startswith("AGENT_RUN_TOKEN="):
            token=line.split("=",1)[1].strip()
            if len(token)>=32:
                return token
    raise RuntimeError("Runtime token missing")

def call(path, payload=None, auth=True):
    headers={"Accept":"application/json"}
    if auth: headers["Authorization"]="Bearer "+get_token()
    body=None
    if payload is not None:
        body=json.dumps(payload,ensure_ascii=False).encode()
        headers["Content-Type"]="application/json"
    connection=http.client.HTTPConnection("127.0.0.1",8765,timeout=100)
    try:
        connection.request("GET" if body is None else "POST",path,body,headers)
        response=connection.getresponse()
        raw=response.read(1048577)
        if len(raw)>1048576:
            raise RuntimeError("Response exceeds limit")
        if response.status!=200:
            raise RuntimeError(f"Local API returned HTTP {response.status}")
        return json.loads(raw)
    finally:
        connection.close()

def main():
    p=argparse.ArgumentParser(description="Private editorial drafts only; no publication")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("status"); sub.add_parser("list"); sub.add_parser("candidates")
    source=sub.add_parser("source"); source.add_argument("--url",required=True); source.add_argument("--language",choices=["fr","en"],default="fr"); source.add_argument("--reviewed",action="store_true",required=True)
    proof=sub.add_parser("provenance"); proof.add_argument("id")
    g=sub.add_parser("generate")
    g.add_argument("--topic",required=True)
    g.add_argument("--language",choices=["fr","en"],default="fr")
    sub.add_parser("create")
    for command in ("approve","skip"):
        r=sub.add_parser(command); r.add_argument("id")
    a=p.parse_args()
    try:
        if a.command=="status": result=call("/health",auth=False)
        elif a.command=="list": result=call("/drafts")
        elif a.command=="candidates": result=call("/watch/candidates")
        elif a.command=="provenance": result=call("/drafts/"+str(uuid.UUID(a.id))+"/provenance")
        elif a.command=="source": result=call("/drafts/source",{"url":a.url,"facts":sys.stdin.read(1401),"language":a.language,"reviewed":a.reviewed})
        elif a.command=="create": result=call("/drafts",{"body":sys.stdin.read(3001)})
        elif a.command=="generate": result=call("/drafts/local",{"topic":a.topic,"facts":sys.stdin.read(1401),"language":a.language})
        else:
            ident=str(uuid.UUID(a.id))
            row=next((r for r in call("/drafts") if r["id"]==ident),None)
            if not row or row["status"]!="pending":
                raise RuntimeError("Pending draft not found")
            print(json.dumps(row,ensure_ascii=False,indent=2))
            if input("Confirm this exact draft (YES): ").strip()!="YES":
                print("Cancelled"); return 1
            result=call("/drafts/"+ident+"/decision",{"digest":row["digest"],"decision":"approved" if a.command=="approve" else "skipped"})
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,RuntimeError,EOFError) as exc:
        print("Error:",str(exc),file=sys.stderr); return 1

if __name__=="__main__":
    sys.exit(main())
