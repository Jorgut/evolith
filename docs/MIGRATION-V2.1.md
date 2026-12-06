# V2.1 consolidation (development baseline)

V1 source: https://github.com/Jorgut/continuous-learning-skill/tree/f52157502a8e0b38e851e1b72cdced66a2fdcc47
V2 source: https://github.com/Jorgut/continuous-learning-v2-skill/tree/48f585c76dd33bf7cae2c65d6f2778ce8e41eea3

Both repositories declare MIT with identical license text. Preserve upstream notices; original upstream attribution has not yet been independently established. Do not release until provenance is reviewed.

V2 is imported as a snapshot; its original commits remain in the original repository, not as ancestors of this branch. V1 history is retained in this branch and its original docs/config/script in legacy/v1. No repository deletion or archival.

V1 evaluator only signals eligibility; V2 evolution generation is a placeholder. Existing observer and CLI are quarantined as legacy experimental code; no automatic installation or execution. Existing shell observer interpolates untrusted input into Python code, stores raw tool payloads, and does not reliably honor configuration. Background launcher may archive failed analysis and has PID handling risks. CLI imports need strict validation and deduplication before production use.

Use the new metadata-only capture entry point with explicit opt-in and a local state directory. No raw prompts, tool payloads, or outputs are retained. Do not migrate raw logs automatically. Existing instincts require manual review before migration.

Release gate: verify upstream attribution; run baseline parser tests and new capture tests; validate real host hooks separately; review legacy CLI import and observer before enabling; no main merge until approved.
