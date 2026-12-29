---
name: sync
description: "Opens with the roadmap/gantt (epics on a timeline from the GitHub Project, via CCPM roadmap.sh), then restores working context: reads master-state.md + git, consumes any pending handoff, and reports where work left off and what's next. Use when the user asks 'where are we?', 'show the roadmap', resumes a session, or needs orientation before /study or /plan. Read-only."
---

# Sync (master state)

## Hosts

**Agents (Cursor + Claude Code)** — read contract: **`~/skills/_shared/project-state.md`**.

## Goal

Restore current working context for this repository by reading the single source of truth status document and checking git state so uncommitted work is visible.

## Instructions

When the user asks for `/sync` (or an equivalent request like “catch me up”, “where did we leave off”, “what’s the current task”):

0. **Consume a pending handoff first (if any).** Resolve the repo slug (main working tree, de-worktree'd):
   ```bash
   slug="$(basename "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)")" 2>/dev/null)"; [ -z "$slug" ] && slug="$(basename "$(pwd)")"
   slug_dashed="${slug//_/-}"
   ```
   Check for pending one-shot handoffs and read **all** that exist — each takes precedence over master-state for *what to do next*. Retire each immediately after reading so it isn't re-applied:
   ```bash
   mkdir -p ~/.claude/handoffs/consumed
   ```
   Sources to check (in order):
   1. **`~/.claude/handoffs/latest-<slug>.md`** — legacy session snapshot
   2. **`~/.claude/handoffs/handoff-<slug>-*.md`** — feature handoffs (underscore slug)
   3. **`~/.claude/handoffs/handoff-<slug_dashed>-*.md`** — feature handoffs (dash slug)

   For every file found: read it, fold its content into your summary, then retire it:
   ```bash
   mv <file> ~/.claude/handoffs/consumed/ 2>/dev/null
   ```
   Note in your reply every file you consumed (cite each archived path). If none exist, proceed normally.

0a. **Read carry-forward batons (non-destructive)** — per **`~/skills/_shared/handoff-inbox.md`**. Read **every** `~/.claude/handoffs/notes-<slug>-*.md` and `~/.claude/handoffs/notes-<slug_dashed>-*.md` (both the underscore and dash slug variants; de-dupe if the same filename appears under both). One baton file per origin branch; parallel agents accrue here without clobbering. Fold their outstanding bullets into **Next actions**, **grouped by origin branch**, sorted `P1 → P2 → watch` then oldest-first. **Do NOT retire or delete** these — unlike the snapshot above, batons persist until **`/merge`** resolves them on an exact key. **Flag, don't act:** a bullet that *looks* done but has no `[closes:]` key → ask "clear it? [y/N]"; conflicting bullets (same target, opposite status); anything stale (>~14 days) or a branch file with **>~8** outstanding bullets → prompt to **promote to `TODOS.md`/§3 or ack**. If no baton files exist, proceed normally.

1. Read **`~/skills/_shared/project-state.md`** (tier table + read scope), then read the master-state file silently using a **scoped read**. **Resolve its path in this order:** repo-root **`master-state.md`** first; if absent, fall back to legacy **`docs/architecture/master-state.md`** (older repos). Scoped sections: `## 2. Current Operational State (What is Working)` (skim), `## 3. Current Priorities (WIP for Next PIV Loops)`, and `## 4. Decisions & Preferences` (recent dated bullets). Read more of the file only if those sections are insufficient to answer “where we left off” or “current task.” When the user’s question is about **who the MVP is for**, or **ICP**, also skim **`docs/product/minimum-viable-segment.md`** (canonical **Minimum Viable Segment**) so `/sync` summaries stay aligned with product intent.
1a. **Render the roadmap/gantt first (orchestrator view).** `/sync` opens with the roadmap — epics on a timeline by Start/Target with a today marker and drift flagged — *before* the status TLDR (`~/vstack/docs/architecture.md` § "Tracking & roadmap"). It uses the CCPM `roadmap.sh` script, which reads the repo's plan file and PRs when `.claude/roadmap.json` names a `plan`, and a GitHub Project otherwise; locate it across the install paths and run it. It self-degrades (no `project` scope, no Project, or no dated epics each print a one-line hint), so never let it block the rest of `/sync`:
   ```bash
   roadmap_sh=""
   for p in \
     "$HOME/.claude/skills/ccpm/references/scripts/roadmap.sh" \
     "$HOME/vstack/orchestrator/ccpm/references/scripts/roadmap.sh" \
     ".claude/skills/ccpm/references/scripts/roadmap.sh"; do
     [ -f "$p" ] && roadmap_sh="$p" && break
   done
   [ -n "$roadmap_sh" ] && bash "$roadmap_sh"   # prints the gantt, or a one-line wiring hint
   ```
   Put its output verbatim in the **Roadmap** block at the top of the report. If `roadmap.sh` is not found at all (CCPM not installed), omit the Roadmap block silently.

2. **Always read `TODOS.md`** (repo root). Read the entire file. Extract every open `- [ ]` item grouped by their section header. Separate P1 from P2/P3 by the priority marker in the item text or section. Ignore items marked `- [x]` or `— DONE`.
3. Check git situation before summarizing:
   - Run **`bash scripts/cursor-skills/git-session-context.sh`** from the repo root (branch, short status, last 5 commits, **`main`** divergence warning, worktrees). Do not duplicate manual `git status` / `git log` unless the script is unavailable.
   - If the script reports **`main`** diverged from **`origin/main`**, note it and point to **`~/skills/_shared/git-shipping-hygiene.md` §3** — do not suggest bare **`git pull`**.
4. Extract and report:
   - **Where we left off**: the most recent status / active work.
   - **Current task**: the WIP item(s) the doc says to focus on next.
   - **Commit situation**: brief summary of current branch and recent commit context.
   - **Working tree situation**: whether there are uncommitted changes and what kind.
   - **Handoff / batons**: consumed files and outstanding baton count.
   - **Open TODOs**: list every open `- [ ]` item, grouped P1 → P2 → P3, with its section name for context. Show all of them — do not truncate or summarize.
   - **Proposed next**: pick the single highest-value unblocked item from the TODO list (prefer P1, then the smallest P2 that unblocks something else) and state it as a concrete 1-sentence proposal the user can say yes or no to.
5. Keep everything except the TODO list brief. Do not invent tasks or infer roadmap items not stated in the files.
6. If master-state.md is missing or empty, say so and ask the user what they want to work on next.

## Output template

**Roadmap** _(omit this block entirely if `roadmap.sh` is not installed)_

```
<verbatim roadmap.sh output — the gantt, or its one-line wiring hint>
```

---

- **Where we left off**: <1 sentence>
- **Current task**: <1 sentence>
- **Commit situation**: <branch + recent commits in 1 sentence>
- **Working tree situation**: <clean or concise pending-work summary>
- **Handoff / batons**: consumed: `<path1>`, `<path2>` (or none) · `<n>` outstanding batons across `<m>` branch(es) (or none)

---

**Open TODOs**

_P1_
- [ ] **<section>** — <item text>
- [ ] ...

_P2_
- [ ] **<section>** — <item text>
- [ ] ...

_P3_
- [ ] **<section>** — <item text>
- [ ] ...

---

- **Proposed next**: <one concrete sentence — what to do and why it's the right call right now>

