# Continuous Learning Skill — V2.1 development baseline

Consolidates V1 and V2. Not a production release. Do not install legacy hooks or start the background observer: static audit identified unresolved security and reliability issues.

The original V2 implementation remains for comparison. V1 snapshots are under legacy/v1. For safe experimental capture on POSIX, use Python 3 with explicit opt-in and a private local directory:
```sh
printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Read"}' | python3 capture.py --state-dir ~/.continuous-learning-test --project demo --enable
python3 -m unittest discover -s tests -v
```
Capture stores allowlisted metadata only; no raw tool data. It does not extract or promote instincts. Real host adapters are not verified.

See [migration and audit](docs/MIGRATION-V2.1.md) and [proposed integrations](docs/INTEGRATIONS.md). MIT, subject to upstream provenance review before release.

See [hardening and provenance](docs/HARDENING.md). Legacy CLI execution is disabled; project identifiers must be explicitly supplied.

New experimental local JSON CLI: see [CLI and runtime validation](docs/CLI-RUNTIME.md). No automatic execution or installation.
