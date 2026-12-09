"""Opt-in metadata-only capture; never persist raw tool payloads."""
import argparse
import datetime
import json
import os
from pathlib import Path
import sys
import re
import stat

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
        event = normalize(json.loads(raw), args.host)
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
            fd = os.open("metadata.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND |
                         os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=project)
            try:
                s = os.fstat(fd)
                if not private(fd) or not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
                    return 2
                os.write(fd, (json.dumps(event) + "\n").encode("utf-8"))
            finally:
                os.close(fd)
        finally:
            os.close(project)
    finally:
        os.close(root)
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError:
        print("Capture rejected: unsafe or unavailable state", file=sys.stderr)
        sys.exit(2)
