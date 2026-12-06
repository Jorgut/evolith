<p align="center"><img src="docs/branding/evolith.webp" width="88" alt="Evolith working icon"></p>

# Evolith

Canonical repository: [Jorgut/evolith](https://github.com/Jorgut/evolith). Formerly `Jorgut/continuous-learning-skill`.

**Observe. Learn. Verify. Evolve.**

Version: `0.1.0-alpha.1` | Experimental continuous-learning infrastructure for AI agents.

Evolith is a provisional working title, not a cleared trademark or stable release. Package identifiers and public branding may change. No package publication or live host compatibility is claimed.

```sh
python3 evolith.py --version
python3 evolith.py --state-dir ~/.continuous-learning-test --project demo status
```
The existing state directory and `instincts.py` entry point remain compatible; no automatic data migration.

Consolidates V1 and V2. Not a production release. Do not install legacy hooks or start the background observer: static audit identified unresolved security and reliability issues.

The original V2 implementation remains for comparison. V1 snapshots are under legacy/v1. For safe experimental capture on POSIX, use Python 3 with explicit opt-in and a private local directory:
```sh
printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Read"}' | python3 capture.py --state-dir ~/.continuous-learning-test --project demo --enable
python3 -m unittest discover -s tests -v
```
Capture stores allowlisted metadata only; no raw tool data. It does not extract or promote instincts. Real host adapters are not verified.

See [migration and audit](docs/MIGRATION-V2.1.md) and [proposed integrations](docs/INTEGRATIONS.md). MIT; see LICENSE and upstream attribution in docs/HARDENING.md.

See [hardening and provenance](docs/HARDENING.md). Legacy CLI execution is disabled; project identifiers must be explicitly supplied.

New experimental local JSON CLI: see [CLI and runtime validation](docs/CLI-RUNTIME.md). No automatic execution or installation.
