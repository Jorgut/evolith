"""Export and compare externally retained chain heads; no identity attestation."""
import argparse
import contextlib
import fcntl
import hmac
import json
import os
from pathlib import Path
import re
import sys
from capture import read_log, checked_file
from evidence import verify_chain, unique

IDENT=re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
FIELDS={"checkpoint_version","project","sequence","sha256"}

def validate_checkpoint(cp, project):
    if not isinstance(cp,dict) or set(cp)!=FIELDS or type(cp["checkpoint_version"]) is not int or cp["checkpoint_version"]!=1:
        raise ValueError("invalid checkpoint format")
    if not isinstance(cp["project"],str) or not IDENT.fullmatch(cp["project"]) or cp["project"]!=project:
        raise ValueError("checkpoint scope mismatch")
    if type(cp["sequence"]) is not int or not 1<=cp["sequence"]<=2**63-1:
        raise ValueError("invalid checkpoint sequence")
    if not isinstance(cp["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",cp["sha256"]):
        raise ValueError("invalid checkpoint digest")
    return cp

def create_checkpoint(rows,project):
    if not isinstance(project,str) or not IDENT.fullmatch(project): raise ValueError("invalid project")
    head=verify_chain(rows,project)
    if head is None: raise ValueError("empty evidence")
    return {"checkpoint_version":1,"project":project,"sequence":head["sequence"],"sha256":head["sha256"]}

def compare(rows,project,cp):
    validate_checkpoint(cp,project)
    head=verify_chain(rows,project)
    if head is None or head["sequence"]<cp["sequence"]:
        return "rollback_or_missing"
    for row in rows:
        if row["sequence"]==cp["sequence"]:
            if not hmac.compare_digest(row["sha256"],cp["sha256"]): return "checkpoint_mismatch"
            return "checkpoint_matched"
    # A checkpoint immediately before the retained boundary can still be compared.
    first=rows[0]
    if first["sequence"]==cp["sequence"]+1:
        return "checkpoint_matched" if hmac.compare_digest(first["previous_sha256"],cp["sha256"]) else "checkpoint_mismatch"
    return "checkpoint_outside_retention"

@contextlib.contextmanager
def snapshot(root,project):
    if not IDENT.fullmatch(project): raise ValueError("invalid project")
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    rd=os.open(root,flags)
    try:
        pd=os.open(project,flags,dir_fd=rd)
        try:
            for fd in (rd,pd):
                s=os.fstat(fd)
                if s.st_uid!=os.getuid() or s.st_mode&0o077: raise ValueError("unsafe directory")
            # Existing capture lock only. Do not create state during verification.
            lock=os.open(".metadata.lock",os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=pd)
            try:
                checked_file(lock)
                fcntl.flock(lock,fcntl.LOCK_SH)
                yield read_log(pd,"metadata.previous.jsonl")+read_log(pd,"metadata.jsonl")
            finally: os.close(lock)
        finally: os.close(pd)
    finally: os.close(rd)

def read_checkpoint(path,project):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        checked_file(f.fileno())
        raw=f.read(4097)
    if len(raw)>4096: raise ValueError("oversized checkpoint")
    return validate_checkpoint(json.loads(raw,object_pairs_hook=unique),project)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state-dir",required=True,type=Path)
    p.add_argument("--project",required=True)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("export")
    v=sub.add_parser("verify");v.add_argument("checkpoint",type=Path)
    a=p.parse_args()
    try:
        cp=read_checkpoint(a.checkpoint,a.project) if a.cmd=="verify" else None
        with snapshot(a.state_dir,a.project) as rows:
            if a.cmd=="export":
                print(json.dumps(create_checkpoint(rows,a.project),sort_keys=True))
                return 0
            status=compare(rows,a.project,cp)
            print(json.dumps({"status":status,"checkpoint_trust":"external_operator_required","live_hooks_verified":False}))
            return 0 if status=="checkpoint_matched" else 2
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        print("Checkpoint or evidence rejected",file=sys.stderr)
        return 2

if __name__=="__main__": sys.exit(main())
