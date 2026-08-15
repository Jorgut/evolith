# Continuous Learning Skill

Extract reusable lessons from completed Codex sessions and turn them into future skills.

## What It Does

`continuous-learning` runs at the end of a session and looks for patterns worth preserving:

- error resolutions
- user corrections
- repeatable workarounds
- debugging techniques
- project-specific conventions

The goal is to make useful behavior durable instead of rediscovering it in every new session.

## How It Works

1. A Stop hook runs after a session.
2. The session is checked against configurable thresholds.
3. Useful patterns are extracted.
4. Learned material is saved under the configured learned-skills directory.

## Configuration

Edit [config.json](config.json) to adjust session length, extraction threshold, output path, detected pattern types, and ignored pattern types.

## Hook Setup

The included [evaluate-session.sh](evaluate-session.sh) script is intended to run as a Stop hook from your agent configuration.

Example target:

```text
~/.Codex/skills/continuous-learning/evaluate-session.sh
```

## Install

```bash
npx skills add Jorgut/continuous-learning-skill
```

Manual install:

```bash
git clone https://github.com/Jorgut/continuous-learning-skill.git
```

After installing, wire [evaluate-session.sh](evaluate-session.sh) into your agent's Stop hook or run it manually at the end of a session.

## Example Use

```text
Use continuous-learning to review this finished session and extract only reusable lessons.
```

Expected output should include:

- what pattern was learned
- where the evidence came from
- whether it is general or project-specific
- where the learned material was saved

## Safety Notes

- Do not store secrets, tokens, private customer data, or unrelated chat content.
- Prefer small reusable lessons over long session summaries.
- If a lesson is project-specific, label it that way instead of turning it into a global rule.

## Relationship To v2

This is the simpler first-generation version. For hook-based observation, confidence scoring, instinct export/import, and evolution into skills or commands, see `continuous-learning-v2`.

## License

MIT. See [LICENSE](LICENSE).
