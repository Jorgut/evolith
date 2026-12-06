#!/usr/bin/env python3
"""Evolith working-name CLI entry point; existing instincts.py remains supported."""
import sys
from pathlib import Path
from instincts import main

if __name__ == "__main__":
    if sys.argv[1:] == ["--version"]:
        print("Evolith " + Path(__file__).with_name("VERSION").read_text(encoding="utf-8").strip())
        sys.exit(0)
    sys.exit(main())
