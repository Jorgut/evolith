"""Self-checking metadata envelopes; checksums are not authentication."""
import datetime
import hashlib
import hmac
import json
import re

HOSTS = frozenset(("claude", "codex"))
TOOLS = frozenset(("Edit", "Write", "Bash", "Read", "Grep", "Glob"))
BASE = {"schema_version", "event", "tool", "timestamp"}
V2 = BASE | {"host", "project", "sha256"}
V3 = V2 | {"sequence", "previous_sha256"}
GENESIS = "0"*64

def digest(row):
    body = {k:v for k,v in row.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest()

def validate(row, project=None, host=None):
    if not isinstance(row,dict) or type(row.get("schema_version")) is not int:
        raise ValueError("invalid evidence")
    version=row["schema_version"]
    if version not in (1,2,3) or set(row)!={1:BASE,2:V2,3:V3}[version]:
        raise ValueError("invalid evidence shape")
    if not isinstance(row["tool"],str) or row["tool"] not in TOOLS or row["event"] not in ("tool_start","tool_complete"):
        raise ValueError("invalid event")
    if not isinstance(row["timestamp"],str) or datetime.datetime.fromisoformat(row["timestamp"]).tzinfo is None:
        raise ValueError("invalid timestamp")
    if version==1:
        return "legacy_unverified"
    if not isinstance(row["host"],str) or row["host"] not in HOSTS:
        raise ValueError("invalid host")
    if not isinstance(row["project"],str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",row["project"]):
        raise ValueError("invalid project")
    if project is not None and row["project"]!=project or host is not None and row["host"]!=host:
        raise ValueError("scope mismatch")
    if not isinstance(row["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",row["sha256"]) or not hmac.compare_digest(row["sha256"],digest(row)):
        raise ValueError("checksum mismatch")
    if version == 3:
        if type(row["sequence"]) is not int or not 1 <= row["sequence"] <= 2**63-1:
            raise ValueError("invalid sequence")
        if not isinstance(row["previous_sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",row["previous_sha256"]):
            raise ValueError("invalid previous checksum")
        if (row["sequence"] == 1) != (row["previous_sha256"] == GENESIS):
            raise ValueError("invalid genesis")
    return "checksum_valid_origin_unverified"

def envelope(row, host, project):
    result=dict(row,schema_version=2,host=host,project=project)
    result["sha256"]=digest(result)
    validate(result,project,host)
    return result

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError("duplicate evidence field")
        result[k]=v
    return result

def chain_record(row, previous=None):
    validate(row)
    if row["schema_version"]!=2: raise ValueError("expected v2 candidate")
    result=dict(row,schema_version=3,sequence=previous["sequence"]+1 if previous else 1,
                previous_sha256=previous["sha256"] if previous else GENESIS)
    result["sha256"]=digest(result)
    validate(result)
    return result

def verify_chain(rows, project=None, host=None, require_genesis=False):
    previous=None
    for row in rows:
        validate(row,project,host)
        if row["schema_version"]!=3: raise ValueError("legacy chain record")
        if previous is None:
            if require_genesis and row["sequence"]!=1: raise ValueError("missing genesis")
        elif row["sequence"]!=previous["sequence"]+1 or row["previous_sha256"]!=previous["sha256"]:
            raise ValueError("broken chain")
        previous=row
    return previous
