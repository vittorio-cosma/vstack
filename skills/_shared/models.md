# Models: the one place that decides which model does what

Owned by `agents/model-policy-agent.md`. `skills-lint` reads the first two tables as the allow-list
for every pin, so keep the headings. History and past evidence are in `git log -p` of this file.

## Current model tiers

| Tier | Model ID | Launch alias | Use for |
|------|----------|--------------|---------|
| **heavy** | `claude-opus-5-6` | `opus` | adversarial review, plans, money and migration code |
| **mid** | `claude-sonnet-5-6` | `sonnet` | routine code, reviews of heavy-tier work, docs |
| **cheap** | `claude-haiku-4-5-20251001` | none (`haiku` launches Haiku 5.5) | mechanical, high-volume work |
| **alt-voice** | `claude-opus-5-5` | none: start `second-voice-reviewer` without `model` | T2 reviews, and PRs with two producer models |

## Current agent → tier assignments

| Agent | Tier | Model ID | Effort |
|-------|------|----------|--------|
| `adversarial-validator` | heavy | `claude-opus-5-6` | high |
| `second-voice-reviewer` | alt-voice | `claude-opus-5-5` | high |
| `track-lead` | heavy | `claude-opus-5-6` | medium |
| `documentation-steward` | mid | `claude-sonnet-5-6` | medium |
| `model-policy-agent` | mid | `claude-sonnet-5-6` | medium |
| `learning-agent` | mid | `claude-sonnet-5-6` | medium |

**Launching workers.** A generic subagent inherits the session's model unless you pass `model`, which
takes aliases only. Routine code: `sonnet`. Code on T2 paths (money, connectors, migrations, auth):
`opus`, because in a private eval the mid tier made silent mistakes there.

## Fable is the specialist

Sessions, leads and workers run on Opus or Sonnet. Call Fable for one hard question at a time: heavy
failed twice on it, two reviewers disagree on a blocker, or a decision is unclear and costly to
reverse. Use one agent with `model: "fable"`, `effort: "high"` and the evidence so far; you do the
work. Say in the PR what it changed. If it is unavailable or would need paid credits, continue on heavy.

## Cross-model review slot — pick by producer and tier

`vstack merge` enforces the minimum: another exact model ID than the author's, and for T2 two
reviewers, one from another family and one heavy. This table is the choice within that.

| Producer | T0 / T1 reviewer | T2 reviewers |
|----------|------------------|--------------|
| `claude-opus-5-6` | mid | mid + alt-voice |
| `claude-opus-5-5` | mid | heavy + mid |
| Fable 5.x | mid | mid + heavy |
| `claude-sonnet-5-6` | heavy | heavy + alt-voice |
| Opus 5.6 and Sonnet 5.6 in one PR | alt-voice | avoid; else alt-voice + Fable |

- The mid tier is the default reviewer: it found every real blocker so far, and faster.
- A review slot never waits for one model. If the named one is unavailable, use any other that
  `vstack merge` accepts and note it in the review. For Opus 5.5 that can be `adversarial-validator`
  with `model: "fable"`, `effort: "high"`. Fable is never required if one model writes the T2 code.
- If `second-voice-reviewer` is not in your agent list, run it from the PR's worktree:
  `env -u ANTHROPIC_API_KEY claude -p --agent second-voice-reviewer --model claude-opus-5-5 --effort high "<PR, head SHA, scope>"`
- A same-model reviewer with fresh context can be an extra round, never the required one.

## Effort policy — stage × task

- Medium by default. High for T2 review rounds and for plans that touch T2 paths. Low for mechanical
  work. Raise it only on evidence.
- `claude-opus-5-5`: never below high; its quality drops steeply.
- The orchestrating session runs on Opus, or on Sonnet when Opus is limited or the work is routine.
- Subscription compute only, never the separately billed API. When a limit is near, queue the work
  (`usage-pacer.md`).

## Changing a model

Edit the tables, match the `model:` and `effort:` lines in `agents/*.md`, and run
`bin/skills-lint.sh`. The commit message carries the evidence. A pin works only for agents listed in
`global-agents.txt` and installed; launch the others with an explicit `model`.
