# Vstack skill layer (supersedes the gstack freeze, 2026-12-21)

This file replaces `gstack-freeze.md`. The frozen gstack base layer (v1.39.1.0) has been
retired, and the freeze policy with it. The operating system for this skill tree is now **Vstack**:

- **Canonical law:** `~/.claude/CLAUDE.md` § Vstack law + the architecture doc `~/vstack/docs/architecture.md`.
- **Orchestration spine:** the CCPM-derived orchestrator in the Vstack repo
  (`vittorio-cosma/vstack`, local clone `~/vstack`, skill at `orchestrator/ccpm/`). This skill
  tree is `skills/` in that same repo; `~/skills` is a symlink to it.
- **Every skill in `~/skills` is self-contained.** Nothing delegates to a gstack install,
  archive path, or `gstack-*` binary. Skills formerly wrapping gstack playbooks were ported as
  distilled rewrites (2026-12-21) or retired (`/ship`, `/cso`).
- **Skills are model-invokable.** `disable-model-invocation` is gone — the orchestrator (or the
  session carrying its authority) decides when skills fire, scaled to merge tier and the
  subscription usage budget.

## The moving pieces (what updates over time)

- **AI model IDs** → [`~/skills/_shared/models.md`](models.md) — live policy owned by the
  model-policy agent; read it fresh each run, never assume a static assignment. `skills-lint`
  validates agent pins against it. Invariants that never move: a reviewer never runs on the
  producer's model; T2 keeps a heavy-tier floor; the orchestrator runs on the highest available
  model; NEVER the separately-billed Anthropic API — subscription compute only.
- **External tool / API versions** — update at their call sites; they are data, not workflow.

## Upstream gstack (reference only)

Upstream (`github.com/garrytan/gstack`, v1.113+) remains a useful *method* reference — the
2026-12-21 ports distilled from it. Never re-wire a skill to delegate to it: ports copy the
method and strip the framework runtime (preambles, telemetry, `gstack-*` helpers, state root).
Historical local state under `~/.gstack/` (QA reports, design docs, projects) is plain data —
skills may keep reading/writing those paths for continuity.
