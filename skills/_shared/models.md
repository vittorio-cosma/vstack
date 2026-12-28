# Models: the one place that decides which model does what

Owned by `agents/model-policy-agent.md`. `skills-lint` reads the first two tables as the allow-list
for every pin, so keep the headings. History and past evidence are in `git log -p` of this file.

## Current model tiers

| Tier | Model ID | Launch alias | Use for |
|------|----------|--------------|---------|
| **heavy** | `claude-opus-5-6` | `opus` | adversarial review, plans, money and migration code |
| **mid** | `claude-sonnet-5-6` | `sonnet` | routine code, reviews of heavy-tier work, docs |
| **cheap** | `claude-haiku-4-5-20251001` | none (`haiku` launches Haiku 5.5) | mechanical, high-volume work |
| **alt-voice** | `claude-fable-5` | `fable` | T2 review rounds only |

## Current agent → tier assignments

| Agent | Tier | Model ID | Effort |
|-------|------|----------|--------|
| `adversarial-validator` | heavy | `claude-opus-5-6` | high |
| `documentation-steward` | mid | `claude-sonnet-5-6` | medium |
| `model-policy-agent` | mid | `claude-sonnet-5-6` | medium |
| `learning-agent` | mid | `claude-sonnet-5-6` | medium |

**Launching workers.** A generic subagent inherits the session's model unless you pass `model`, which
takes aliases only. Routine code: `sonnet`. Code on T2 paths (money, connectors, migrations, auth):
`opus`, because in a private eval the mid tier made silent mistakes there.

## Cross-model review slot — pick by producer and tier

`vstack merge` enforces the minimum: another exact model ID than the author's, and for T2 two
reviewers, one from another family and one heavy. This table is the choice within that.

| Producer | T0 / T1 reviewer | T2 reviewers |
|----------|------------------|--------------|
| `claude-opus-5-6` | mid | mid + alt-voice |
| `claude-opus-5-5` | mid | heavy + mid |
| `claude-fable-5` | mid | mid + heavy |
| `claude-sonnet-5-6` | heavy | heavy + alt-voice |

- The mid tier is the default reviewer: it found every real blocker so far, and faster.
- A same-model reviewer with fresh context can be an extra round, never the required one.

## Effort policy — stage × task

- Medium by default. High for T2 review rounds and for plans that touch T2 paths. Low for mechanical
  work. Raise it only on evidence.
- `claude-opus-5-5`: never below high; its quality drops steeply.
- The orchestrating session runs on the best model available and is never downgraded.
- Subscription compute only, never the separately billed API. When a limit is near, queue the work
  (`usage-pacer.md`).

## Changing a model

Edit the tables, match the `model:` and `effort:` lines in `agents/*.md`, and run
`bin/skills-lint.sh`. The commit message carries the evidence. A pin works only for agents listed in
`global-agents.txt` and installed.
