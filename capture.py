"""Opt-in metadata-only capture; never persist raw tool payloads."""
import argparse
import datetime
import json
import os
from pathlib import Path
import sys

TOOLS = frozenset(("Edit", "Write", "Bash", "Read", "Grep", "Glob"))
EVENTS = {"PreToolUse": "tool_start", "PostToolUse": "tool_complete"}

def normalize(data):
    if not isinstance(data, dict):
        return None
    event = data.get("hook_event_name", data.get("hook_type"))
    tool = data.get("tool_name")
    if not isinstance(event, str) or not isinstance(tool, str):
        return None
    if event not in EVENTS or tool not in TOOLS:
        return None
    return {"schema_version": 1, "event": EVENTS[event], "tool": tool,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state-dir", type=Path, required=True)
    p.add_argument("--enable", action="store_true")
    args = p.parse_args()
    if not args.enable:
        return 0
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw) > 1048576:
            return 0
        event = normalize(json.loads(raw))
        if event is None:
            return 0
    except (ValueError, UnicodeError):
        return 0
    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW
    fd = os.open(args.state_dir / "metadata.jsonl", flags, 0o600)
    with os.fdopen(fd, "a") as out:
        out.write(json.dumps(event) + "\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
