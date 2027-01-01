---
name: ccpm
description: "CCPM - spec-driven project management: PRD → Epic → GitHub Issues → parallel agents → shipped code. Use this skill for anything in the software delivery lifecycle: writing a PRD ('write a PRD for X', 'let's plan X', 'scope this out'), parsing a PRD into an epic, decomposing an epic into tasks, syncing to GitHub ('sync the X epic', 'push tasks to github'), starting work on an issue ('start working on issue N', 'let's work on issue N'), analyzing parallel work streams, running standups ('standup', 'run the standup'), checking status ('what's next', 'what's blocked', 'what are we working on'), closing issues, merging an epic, or running several tasks or features at once ('do these in parallel', a list of unrelated requests). Use ccpm any time the user is talking about shipping a feature, managing work, or tracking progress — even if they don't say 'ccpm' or 'PRD'. Do NOT use for: debugging code, writing tests, reviewing PRs, or raw GitHub issue/PR operations with no delivery context."
---

# CCPM - Claude Code Project Manager

A spec-driven development workflow: PRD → Epic → GitHub Issues → Parallel Agents → Shipped Code.

> **Vstack orchestrator.** This is the orchestration spine (L0) of **Vstack**
> (`vittorio-cosma/vstack`, at `orchestrator/ccpm/`), built on automazeio/ccpm. Architecture:
> `~/vstack/docs/architecture.md`. Two deliberate divergences from upstream: (1) epic worktrees live at
> `.claude/worktrees/epic-<name>/` inside the repo (gitignored), one per epic/agent; (2) epics
> never merge straight to main — they land through a PR + tiered gate (T0/T1/T2) and the agent
> merges once the gate is green, with all checks run locally (no GitHub Actions, no operator
> sign-off). See `references/sync.md` → "Merging an Epic — the Vstack landing pipeline".

## Core Philosophy

Requirements live in files, not heads. Every feature starts as a PRD, becomes a technical epic, decomposes into GitHub issues, and gets executed by parallel agents with full traceability.

## File Conventions

Before doing anything, read `references/conventions.md` for path standards, frontmatter schemas, and GitHub operation rules. These apply to all phases.

## The Five Phases

### 1. Plan — Capture requirements
**When**: User wants to define a new feature, product requirement, or scope of work.
**Read**: `references/plan.md`
**Covers**: Writing PRDs through guided brainstorming, converting PRDs to technical epics.

### 2. Structure — Break it down
**When**: An epic exists and needs to be decomposed into concrete tasks.
**Read**: `references/structure.md`
**Covers**: Epic decomposition into numbered task files with dependencies and parallelization.

### 3. Sync — Push to GitHub
**When**: Local epic/tasks need to become GitHub issues, progress needs to be posted as comments, or a bug is found and needs a linked issue created.
**Read**: `references/sync.md`
**Covers**: Epic sync (epic + tasks → GitHub issues), issue sync (progress comments), closing issues/epics, bug reporting against completed issues, and the **roadmap chart** drawn from a plan file and its PRs (`references/sync.md`).

### 4. Execute — Start building
**When**: User wants to start working on one or more GitHub issues with parallel agents.
**Read**: `references/execute.md`
**Covers**: Issue analysis (parallel work stream identification), launching parallel agents, coordinating worktrees.

### 5. Track — Know where things stand
**When**: User asks for status, standup report, what's blocked, what's next, or needs to validate state.
**Read**: `references/track.md`
**Covers**: Status, standup, search, in-progress, next priority, blocked items, validation.

### Several tasks at once — the fleet
**When**: The request holds two or more pieces that could each ship on their own, or the user hands over more work while an epic is running.
**Read**: `references/fleet.md`
**Covers**: Splitting work into tracks, one `track-lead` sub-orchestrator per track planning at the same time, checking the plans for clashes, sharing the worker budget, landing PRs one at a time.

---

## Meta-agents & usage pacing (Vstack)

Three Vstack roles report to this orchestrator (L0). They are not CCPM-upstream; L0 fires them —
they do not sit in the worker/review chains. The two agents are not registered globally: start a general agent on the model from `models.md` and tell it to follow the file. Defined in `~/skills` (this repo's `skills/` tree, installed alongside this skill):

| Role | What it is | When L0 fires it |
|------|------------|------------------|
| **model-policy agent** (`~/skills/agents/model-policy-agent.md`) | Owns `~/skills/_shared/models.md`: moves work to a cheaper model when quality holds, to a stronger one when reviews send it back. | After an epic closes, when reviews keep failing, or when a model ID changes. |
| **learning agent** (`~/skills/agents/learning-agent.md`) | Memory writer; distils merged PRs / review threads / reverts / **operator corrections** into per-project memory (one fact per file + `MEMORY.md`) — never CLAUDE.md. Digest comes back to L0 so lessons change routing. | Weekly and after any epic closes; **an operator correction immediately** (it outranks everything). |
| **usage pacer** (`~/skills/_shared/usage-pacer.md`) | A script plus L0 judgment, not an agent. Paces the fleet to the subscription's rolling 5h/7d windows and wakes parked sessions after a reset. | Before launching a wave, before scheduling T2 review rounds, and when reporting — shrink parallelism, defer, schedule heavy phases off-hours, **queue, never fall back to the separately-billed API**. |

Model assignments for the two agents live in `~/skills/_shared/models.md` (mid tier), validated by
`skills-lint`. Hard invariants L0 never breaks: a reviewer never runs on the producer's model; T2
keeps a heavy-tier floor; L0 itself runs on Opus or Sonnet; subscription compute only.

---

## Script-First Rule

For deterministic operations — anything that reads and reports without needing reasoning — always run the bash script directly rather than doing the work manually:

| What the user wants | Script to run |
|---|---|
| Project status | `bash references/scripts/status.sh` |
| Standup report | `bash references/scripts/standup.sh` |
| List all epics | `bash references/scripts/epic-list.sh` |
| Show epic details | `bash references/scripts/epic-show.sh <name>` |
| Epic status | `bash references/scripts/epic-status.sh <name>` |
| List PRDs | `bash references/scripts/prd-list.sh` |
| PRD status | `bash references/scripts/prd-status.sh` |
| Search issues/tasks | `bash references/scripts/search.sh <query>` |
| What's in progress | `bash references/scripts/in-progress.sh` |
| What's next | `bash references/scripts/next.sh` |
| What's blocked | `bash references/scripts/blocked.sh` |
| Plan several epics together (waves, clashes) | `python3 references/scripts/fleet-plan.py` |
| Validate project state | `bash references/scripts/validate.sh` |
| Render the roadmap/gantt | `bash references/scripts/roadmap.sh` |
| Set up the roadmap chart (one-time) | `ROADMAP_PLAN=<plan file> bash references/scripts/roadmap-init.sh` |

Use the LLM for work that requires reasoning: writing PRDs, analyzing parallelism, launching agents, synthesizing updates.

---

## Quick Reference

```
Plan a feature:     "I want to build X" or "create a PRD for X"
Parse to epic:      "turn the X PRD into an epic"
Decompose:          "break down the X epic into tasks"
Sync to GitHub:     "push the X epic to GitHub"
Several at once:    "build X, fix Y and add Z" → parallel tracks (references/fleet.md)
Start an issue:     "start working on issue 42"
Check status:       "what's our status" / "standup"
See the roadmap:    "/sync" (gantt opens the report) or "show the roadmap"
What's next:        "what should I work on next"
Land epic:          "merge the X epic" → PR + tiered gate + agent merge (never direct to main)
Report a bug:       "found a bug in issue 42" / "testing issue 42 revealed X"
```
