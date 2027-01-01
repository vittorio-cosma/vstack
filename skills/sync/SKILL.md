---
name: sync
description: "Catch up on a project: roadmap, where work stopped, open TODOs, what is next. Use when the user asks 'where are we?', wants the roadmap, or resumes a project."
---

# Sync

Read-only, apart from retiring handoffs you have read.

1. **Roadmap** (the plan's phases on a timeline of their PRs). Run `bash ~/.claude/skills/ccpm/references/scripts/roadmap.sh` if it exists and show
   its output as is. A failure or a one-line hint does not stop the rest.
2. **Handoffs.** With `slug` as in `~/skills/_shared/handoff-inbox.md` (also try it with `_` changed
   to `-`): read `~/.claude/handoffs/latest-<slug>.md` and `handoff-<slug>-*.md`, then move each to
   `~/.claude/handoffs/consumed/`. They outrank `master-state.md` on what to do next. Read
   `notes-<slug>-*.md` too, but leave those in place; ask about any that look finished or are older
   than two weeks.
3. **State.** In `master-state.md` (repo root, else `docs/architecture/`) read what works, what is in
   progress, and recent decisions. Read all of `TODOS.md`.
4. **Git.** Branch, uncommitted work, last five commits, worktrees, and whether main and
   `origin/main` have diverged.

Report, using only what the files say:

- **Roadmap**, if any
- **Where we left off**, **current task**, **git state**: one sentence each
- **Handoffs read** and open notes by branch
- **Open TODOs**: every one, grouped P1, P2, P3, with its section
- **Proposed next**: the most valuable unblocked item, as one sentence to say yes or no to
