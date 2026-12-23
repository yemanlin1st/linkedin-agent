"""Consistent private SQLite backup and isolated restore verification."""
import argparse
import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path

def snapshot(source,directory,max_copies=52,max_bytes=256*1024*1024):
    source=Path(source).resolve(strict=True)
    directory=Path(directory)
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    if directory.is_symlink() or directory.stat().st_mode & 0o077:
        raise ValueError("Backup directory must be private")
    copies=list(directory.glob("drafts-*.sqlite3"))
    if len(copies)>=max_copies or sum(p.stat().st_size for p in copies)+source.stat().st_size>max_bytes:
        raise RuntimeError("Backup budget reached; archive existing snapshots before continuing")
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    final=directory/("drafts-"+stamp+".sqlite3")
    fd,tmp=tempfile.mkstemp(dir=directory,prefix=".snapshot-")
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True,timeout=10)) as src, closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst)
            if dst.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise RuntimeError("Backup integrity failed")
        if sum(p.stat().st_size for p in copies)+os.stat(tmp).st_size>max_bytes:
            raise RuntimeError("Backup byte budget exceeded")
        with open(tmp,"rb") as handle:
            os.fsync(handle.fileno())
        os.link(tmp,final)
        return final
    finally:
        os.unlink(tmp)

def verify_restore(backup):
    backup=Path(backup).resolve(strict=True)
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/"restored.sqlite3"
        with closing(sqlite3.connect(backup.as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(target)) as dst:
            src.backup(dst)
            if dst.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise RuntimeError("Restore integrity failed")
            source_dump=hashlib.sha256("\n".join(src.iterdump()).encode()).hexdigest()
            restored_dump=hashlib.sha256("\n".join(dst.iterdump()).encode()).hexdigest()
            if source_dump!=restored_dump: raise RuntimeError("Restore content mismatch")
            counts={}
            for name in ("drafts","news_items","draft_provenance"):
                if dst.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(name,)).fetchone():
                    counts[name]=dst.execute("SELECT COUNT(*) FROM "+name).fetchone()[0]
            return {"integrity":"ok","logical_sha256":restored_dump,"counts":counts}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source");p.add_argument("directory")
    a=p.parse_args()
    b=snapshot(a.source,a.directory)
    print(json.dumps({"backup":str(b),**verify_restore(b)},indent=2))
