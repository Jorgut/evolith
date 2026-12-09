#!/usr/bin/env python3
"""Local, explicitly reviewed instinct store. POSIX only; trusted private parent."""
import argparse
import contextlib
import datetime
import fcntl
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata
from privacy_filter import reject_sensitive

MAX = 1024 * 1024
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
FIELDS = {"id", "trigger", "action", "domain", "confidence"}
def identifier(s):
    if not isinstance(s, str) or not IDENT.fullmatch(s):
        raise ValueError("invalid identifier")
    return s
def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result
def decode(raw):
    if len(raw) > MAX:
        raise ValueError("input too large")
    return json.loads(raw, object_pairs_hook=unique)
def validate(item, screen=False):
    if not isinstance(item, dict) or set(item) != FIELDS:
        raise ValueError("unexpected record fields")
    identifier(item["id"])
    identifier(item["domain"])
    for k in ("trigger", "action"):
        s = item[k]
        if not isinstance(s, str) or not s.strip() or len(s) > 2000 or any(unicodedata.category(c).startswith("C") for c in s):
            raise ValueError("invalid text")
    if screen:
        for k in ("id", "domain", "trigger", "action"):
            reject_sensitive(item[k])
    c = item["confidence"]
    if type(c) not in (int, float) or not 0 <= c <= 1:
        raise ValueError("invalid confidence")
    return dict(item)
def signature(item):
    return tuple(" ".join(unicodedata.normalize("NFKC", item[k]).casefold().split()) for k in ("trigger","action","domain"))
def read_fd(fd):
    with os.fdopen(fd, "rb") as f:
        return decode(f.read(MAX+1))
def private(fd, directory=False):
    s = os.fstat(fd)
    if s.st_uid != os.getuid() or s.st_mode & 0o077 or not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink == 1):
        raise ValueError("unsafe state permissions or type")
@contextlib.contextmanager
def store(root, project):
    identifier(project)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    rd = os.open(root, flags)
    try:
        private(rd, True)
        try: os.mkdir(project, mode=0o700, dir_fd=rd)
        except FileExistsError: pass
        pd = os.open(project, flags, dir_fd=rd)
        try:
            private(pd, True)
            lock = os.open(".lock", os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK, 0o600, dir_fd=pd)
            try:
                private(lock)
                fcntl.flock(lock, fcntl.LOCK_EX)
                yield pd
            finally: os.close(lock)
        finally: os.close(pd)
    finally: os.close(rd)
def load(pd):
    try: fd = os.open("instincts.json", os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK, dir_fd=pd)
    except FileNotFoundError: return []
    try: private(fd)
    except Exception:
        os.close(fd)
        raise
    data = read_fd(fd)
    if not isinstance(data, list) or len(data)>500: raise ValueError("invalid store")
    for i in data:
        if not isinstance(i,dict) or set(i) not in (FIELDS|{"review"}, FIELDS|{"review","review_history"}) or i["review"] not in ("pending","approved","rejected"):
            raise ValueError("invalid stored record")
        validate({k:i[k] for k in FIELDS})
        if "review_history" in i:
            validate_history(i["review_history"], i["review"])
    if len({i["id"] for i in data})!=len(data) or len({signature(i) for i in data})!=len(data): raise ValueError("duplicate store records")
    return data
def validate_history(history, current):
    if not isinstance(history, list) or not 1 <= len(history) <= 100:
        raise ValueError("invalid review history")
    for entry in history:
        if not isinstance(entry, dict) or set(entry) != {"decision","previous","timestamp","local_uid"}:
            raise ValueError("invalid review entry")
        if entry["decision"] not in ("approved","rejected") or entry["previous"] not in ("pending","approved","rejected"):
            raise ValueError("invalid decision")
        if type(entry["local_uid"]) is not int or entry["local_uid"] < 0 or not isinstance(entry["timestamp"],str):
            raise ValueError("invalid audit metadata")
        if datetime.datetime.fromisoformat(entry["timestamp"]).tzinfo is None:
            raise ValueError("invalid timestamp")
    if history[-1]["decision"] != current or any(a["decision"] != b["previous"] for a,b in zip(history,history[1:])):
        raise ValueError("inconsistent review history")

def save(pd, data):
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
    if len(raw)>MAX or len(data)>500: raise ValueError("store limit")
    name = ".tmp-"+os.urandom(16).hex()
    fd = os.open(name, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600, dir_fd=pd)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,"instincts.json",src_dir_fd=pd,dst_dir_fd=pd)
        os.fsync(pd)
    finally:
        try: os.unlink(name,dir_fd=pd)
        except FileNotFoundError: pass
def incoming(path):
    # No URLs, pipes, devices or symlinks.
    if "://" in path: raise ValueError("local file only")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode): raise ValueError("regular file required")
    except Exception:
        os.close(fd)
        raise
    data=read_fd(fd)
    if not isinstance(data,list) or len(data)>500: raise ValueError("expected bounded array")
    return [validate(i, screen=True) for i in data]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--state-dir",required=True,type=Path)
    p.add_argument("--project",required=True)
    sub=p.add_subparsers(dest="cmd",required=True)
    imp=sub.add_parser("import")
    imp.add_argument("file")
    imp.add_argument("--apply",action="store_true")
    sub.add_parser("status")
    ex=sub.add_parser("export")
    ex.add_argument("--approved-only",action="store_true")
    rev=sub.add_parser("review")
    rev.add_argument("id")
    rev.add_argument("decision",choices=["approved","rejected"])
    rev.add_argument("--confirm",action="store_true",required=True)
    sub.add_parser("evolve")
    a=p.parse_args()
    try:
        candidates=incoming(a.file) if a.cmd=="import" else []
        with store(a.state_dir,a.project) as pd:
            data=load(pd)
            if a.cmd=="import":
                ids={i["id"] for i in data}
                sigs={signature(i) for i in data}
                for i in candidates:
                    if i["id"] in ids or signature(i) in sigs: raise ValueError("duplicate or conflicting candidate")
                    ids.add(i["id"]); sigs.add(signature(i))
                if a.apply: save(pd,data+[dict(i,review="pending") for i in candidates])
                output={"candidates":len(candidates),"applied":a.apply}
            elif a.cmd=="review":
                identifier(a.id)
                match=next((i for i in data if i["id"]==a.id),None)
                if match is None: raise ValueError("unknown id")
                if a.decision == "approved":
                    validate({k:match[k] for k in FIELDS}, screen=True)
                history=match.setdefault("review_history",[])
                if len(history)>=100: raise ValueError("review history limit")
                history.append({"previous":match["review"],"decision":a.decision,"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"local_uid":os.getuid()})
                match["review"]=a.decision
                save(pd,data)
                output={"id":a.id,"review":a.decision}
            elif a.cmd=="export":
                selected=[i for i in data if not a.approved_only or i["review"]=="approved"]
                output=[validate({k:i[k] for k in FIELDS}, screen=True) for i in selected]
            elif a.cmd=="evolve":
                groups={}
                for i in data:
                    if i["review"]=="approved" and i["confidence"]>=0.8:
                        validate({k:i[k] for k in FIELDS}, screen=True)
                        groups.setdefault(i["domain"],[]).append(i["id"])
                output=[{"domain":k,"ids":sorted(v),"status":"proposal_only"} for k,v in sorted(groups.items()) if len(v)>=3]
            else: output=data
            print(json.dumps(output,ensure_ascii=True,allow_nan=False))
        return 0
    except (ValueError,OSError,RecursionError,UnicodeError):
        print("Rejected: invalid input or unsafe state",file=sys.stderr)
        return 2
if __name__=="__main__":
    sys.exit(main())
