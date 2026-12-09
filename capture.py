"""Opt-in metadata-only capture; never persist raw tool payloads."""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import sys
import re
import stat
from evidence import envelope, unique, chain_record, verify_chain

TOOLS = frozenset(("Edit", "Write", "Bash", "Read", "Grep", "Glob"))
EVENTS = {"PreToolUse": "tool_start", "PostToolUse": "tool_complete"}

CODEX_TOOLS = {"Bash": "Bash", "shell": "Bash", "shell_command": "Bash", "exec_command": "Bash", "apply_patch": "Edit"}

def normalize(data, host="claude"):
    if not isinstance(data, dict):
        return None
    event = data.get("hook_event_name", data.get("hook_type"))
    tool = data.get("tool_name")
    if not isinstance(event, str) or not isinstance(tool, str):
        return None
    if host == "codex":
        tool = CODEX_TOOLS.get(tool)
    if event not in EVENTS or tool not in TOOLS:
        return None
    return {"schema_version": 1, "event": EVENTS[event], "tool": tool,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()}

# One active file and one rolling archive, each bounded to 512 KiB.
MAX_LOG_BYTES = 512 * 1024

def checked_file(fd):
    s = os.fstat(fd)
    if s.st_uid != os.getuid() or s.st_mode & 0o077 or not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise OSError("unsafe metadata file")
    return s

def read_log(project, name):
    try:
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=project)
    except FileNotFoundError:
        return []
    with os.fdopen(fd,"rb") as f:
        checked_file(f.fileno())
        raw=f.read(MAX_LOG_BYTES+1)
    if len(raw)>MAX_LOG_BYTES or (raw and not raw.endswith(b"\n")):
        raise ValueError("invalid bounded log")
    return [json.loads(line,object_pairs_hook=unique) for line in raw.splitlines()]

def append_metadata(project, event):
    flags = os.O_NOFOLLOW | os.O_NONBLOCK
    lock = os.open(".metadata.lock", os.O_RDWR | os.O_CREAT | flags, 0o600, dir_fd=project)
    try:
        checked_file(lock)
        fcntl.flock(lock, fcntl.LOCK_EX)
        if event.get("schema_version")==2:
            archived=read_log(project,"metadata.previous.jsonl")
            current=read_log(project,"metadata.jsonl")
            retained=archived+current
            previous=verify_chain(retained,event["project"]) if retained else None
            event=chain_record(event,previous)
        row = (json.dumps(event) + "\n").encode("utf-8")
        if len(row) > MAX_LOG_BYTES:
            raise OSError("oversized metadata row")
        active = "metadata.jsonl"
        archive = "metadata.previous.jsonl"
        # Never overwrite an unsafe archive or silently truncate oversized legacy data.
        try:
            previous = os.open(archive, os.O_RDONLY | flags, dir_fd=project)
        except FileNotFoundError:
            pass
        else:
            try:
                if checked_file(previous).st_size > MAX_LOG_BYTES:
                    raise OSError("oversized legacy archive")
            finally:
                os.close(previous)
        fd = os.open(active, os.O_WRONLY | os.O_CREAT | os.O_APPEND | flags, 0o600, dir_fd=project)
        try:
            size = checked_file(fd).st_size
            if size > MAX_LOG_BYTES:
                raise OSError("oversized legacy metadata")
            if size + len(row) > MAX_LOG_BYTES:
                os.close(fd)
                fd = None
                os.replace(active, archive, src_dir_fd=project, dst_dir_fd=project)
                fd = os.open(active, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND | flags, 0o600, dir_fd=project)
                checked_file(fd)
            # Serialize complete records across cooperating processes.
            view = memoryview(row)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    raise OSError("short metadata write")
                view = view[written:]
        finally:
            if fd is not None:
                os.close(fd)
    finally:
        os.close(lock)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state-dir", type=Path, required=True)
    p.add_argument("--enable", action="store_true")
    p.add_argument("--host", choices=("claude", "codex"), default="claude")
    p.add_argument("--project", required=True)
    args = p.parse_args()
    if not args.enable:
        return 0
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.project):
        return 2
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw) > 1048576:
            return 0
        event = normalize(json.loads(raw, object_pairs_hook=unique), args.host)
        if event is None:
            return 0
    except (ValueError, UnicodeError, RecursionError):
        return 0
    # Directory descriptors prevent final-component symlink substitution.
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    root = os.open(args.state_dir, flags)
    try:
        def private(fd):
            s = os.fstat(fd)
            return s.st_uid == os.getuid() and not (s.st_mode & 0o077)
        if not private(root):
            return 2
        try:
            os.mkdir(args.project, mode=0o700, dir_fd=root)
        except FileExistsError:
            pass
        project = os.open(args.project, flags, dir_fd=root)
        try:
            if not private(project):
                return 2
            append_metadata(project, envelope(event, args.host, args.project))
        finally:
            os.close(project)
    finally:
        os.close(root)
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, RecursionError):
        print("Capture rejected: unsafe or unavailable state", file=sys.stderr)
        sys.exit(2)
