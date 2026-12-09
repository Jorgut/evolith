"""Review local synthetic host evidence; never certify its provenance automatically."""
import argparse
import datetime
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
from host_config import PINNED, probe
from evidence import validate, unique, verify_chain
MAX=1048576
ROOT=pathlib.Path(__file__).resolve().parent

def read_records(root, project, host=None):
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    rd=os.open(root,flags)
    try:
        pd=os.open(project,flags,dir_fd=rd)
        try:
            for fd in (rd,pd):
                s=os.fstat(fd)
                if s.st_uid!=os.getuid() or s.st_mode&0o077: raise ValueError("unsafe directory")
            fd=os.open("metadata.jsonl",os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=pd)
            with os.fdopen(fd,"rb") as f:
                s=os.fstat(f.fileno())
                if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or s.st_mode&0o077: raise ValueError("unsafe file")
                raw=f.read(MAX+1)
        finally: os.close(pd)
    finally: os.close(rd)
    if len(raw)>MAX: raise ValueError("evidence too large")
    rows=[]
    for line in raw.splitlines():
        row=json.loads(line,object_pairs_hook=unique)
        validate(row,project,host)
        rows.append(row)
    return rows

def inspect(root, host):
    # Dedicated state root; never use production data.
    a=read_records(root,"host-a",host)
    b=read_records(root,"host-b",host)
    def paired(rows):
        return any(x["event"]=="tool_start" and any(y["event"]=="tool_complete" and y["tool"]==x["tool"] for y in rows[i+1:]) for i,x in enumerate(rows))
    chained=bool(a and b) and all(x["schema_version"]==3 for x in a+b)
    if chained:
        verify_chain(a,"host-a",host,require_genesis=True)
        verify_chain(b,"host-b",host,require_genesis=True)
    disabled=not os.path.lexists(root/"host-disabled")
    return {"host":host,"version_probe":probe(host),"project_a_events":len(a),"project_b_events":len(b),"paired_events":paired(a) and paired(b),"disabled_path_absent":disabled,"metadata_shape_valid":True,"all_records_checksummed":all(x["schema_version"] in (2,3) for x in a+b) and bool(a and b),"chain_valid_from_genesis":chained,"provenance":"operator_review_required","live_hooks_verified":False}

def exercise_store():
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d)
        src=root/"sample.json"
        src.write_text(json.dumps([{"id":f"demo{i}","domain":"testing","trigger":f"synthetic trigger {i}","action":f"synthetic action {i}","confidence":0.9} for i in range(3)]))
        def run(project,*args):
            p=subprocess.run([sys.executable,str(ROOT/"evolith.py"),"--state-dir",str(root/"state"),"--project",project,*args],capture_output=True,text=True,check=True,timeout=15)
            return json.loads(p.stdout)
        run("a","import",str(src),"--apply")
        if run("a","evolve") or run("b","status"): raise ValueError("review or isolation gate failed")
        for i in range(3): run("a","review",f"demo{i}","approved","--confirm")
        if len(run("a","export","--approved-only"))!=3 or run("a","evolve")[0]["status"]!="proposal_only": raise ValueError("export or evolution gate failed")
        return True

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--host",choices=PINNED,required=True)
    p.add_argument("--state-dir",type=pathlib.Path,required=True)
    a=p.parse_args()
    try:
        result=inspect(a.state_dir,a.host)
        result["synthetic_store_flow_passed"]=exercise_store()
        print(json.dumps(result,indent=2))
        return 0 if result["chain_valid_from_genesis"] and result["all_records_checksummed"] and result["paired_events"] and result["disabled_path_absent"] and result["version_probe"]["matches_tested_version"] else 2
    except (ValueError, OSError, TypeError, KeyError, RecursionError, subprocess.SubprocessError):
        print("Evidence rejected or missing",file=sys.stderr)
        return 2
if __name__=="__main__": sys.exit(main())
