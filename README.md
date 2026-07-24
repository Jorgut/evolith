# Continuous Learning v2 Skill

An instinct-based learning system for turning agent sessions into reusable, evidence-backed behavior.

## What It Does

`continuous-learning-v2` observes prompts and tool use through hooks, records session activity, and extracts small learned behaviors called **instincts**.

Each instinct is designed to be:

- atomic: one trigger, one action
- confidence-weighted
- domain-tagged
- backed by evidence from observed sessions

Instincts can later be clustered and evolved into skills, commands, or specialist agents.

## Why v2 Exists

The original `continuous-learning` skill runs at session end. v2 moves toward a more reliable architecture:

| Area | v1 | v2 |
| --- | --- | --- |
| Observation | Stop hook | PreToolUse / PostToolUse hooks |
| Unit of learning | Full skill | Atomic instinct |
| Confidence | None | Weighted score |
| Evolution | Direct extraction | Instincts -> clusters -> skills/commands/agents |
| Sharing | Manual | Export/import instincts |

## Included Files

- [SKILL.md](SKILL.md): main skill instructions
- [config.json](config.json): observation, instinct, observer, and evolution settings
- [hooks/observe.sh](hooks/observe.sh): hook entry point
- [scripts/instinct-cli.py](scripts/instinct-cli.py): CLI for instinct workflows
- [agents/observer.md](agents/observer.md): observer-agent guidance

## Use It For

- Capturing repeated user preferences.
- Preserving debugging and workflow lessons.
- Building personal agent memory without mixing everything into one large skill.
- Evolving repeated instincts into shareable skills or commands.

## License

MIT. See [LICENSE](LICENSE).
