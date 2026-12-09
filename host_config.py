"""Generate review-only POSIX hook configuration and probe CLI versions."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

PINNED = {"claude": "2.1.337", "codex": "0.175.0"}
MATCHERS = {"claude": "Bash|Read|Write|Edit|Grep|Glob", "codex": "Bash|apply_patch"}
ROOT = Path(__file__).resolve().parent

def preview(host, project, state_dir, enabled=False):
    if host not in PINNED or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", project):
        raise ValueError("invalid host or project identifier")
    if os.name != "posix":
        raise ValueError("POSIX only")
    path = Path(state_dir).expanduser()
    if not path.is_absolute() or any(ord(c) < 32 or ord(c) == 127 for c in str(path)):
        raise ValueError("absolute state path without control characters required")
    args = [sys.executable, str(ROOT/"capture.py"), "--host", host, "--project", project, "--state-dir", str(path)]
    if enabled:
        args.append("--enable")
    command = shlex.join(args)
    return {"hooks": {event: [{"matcher": MATCHERS[host], "hooks": [{"type": "command", "command": command}]}] for event in ("PreToolUse", "PostToolUse")}}

def probe(host):
    path = shutil.which(host)
    result = {"host": host, "installed": bool(path), "version": None, "matches_tested_version": False, "live_hooks_verified": False}
    if path:
        try:
            p = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=10, check=False)
            match = re.search(r"\b\d+\.\d+\.\d+\b", p.stdout[:512])
            if p.returncode == 0 and match:
                result["version"] = match.group()
                result["matches_tested_version"] = match.group() == PINNED[host]
        except (OSError, subprocess.TimeoutExpired):
            pass
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor")
    d.add_argument("--host", choices=PINNED, required=True)
    g = sub.add_parser("preview")
    g.add_argument("--host", choices=PINNED, required=True)
    g.add_argument("--project", required=True)
    g.add_argument("--state-dir", required=True)
    g.add_argument("--enable", action="store_true")
    a = p.parse_args()
    try:
        data = probe(a.host) if a.command == "doctor" else preview(a.host, a.project, a.state_dir, a.enable)
    except ValueError as e:
        p.error(str(e))
    print(json.dumps(data, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
