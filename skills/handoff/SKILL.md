---
name: handoff
description: "Compact the current conversation into a handoff document for another agent to pick up. Use when the user runs /handoff or asks for a session handoff, context transfer, or agent continuity doc."
argument-hint: "What will the next session be used for?"
---

# Handoff

## Goal

Write a handoff document that summarizes the **current conversation** so a **fresh agent** can continue the work without re-deriving context from scratch. A handoff must **survive a reboot and a worktree cleanup** — that requirement drives where it is saved (below).

> Project-adaptive: domain-specific paths, docs, and skills come from the active **project profile** — `<repo>/.claude/project-profile.md`, else `~/skills/_shared/project-profile.default.md` (schema: `~/skills/_shared/project-profile.md`). Do not hardcode one project's paths.

## When to run

User runs **`/handoff`** or asks for a handoff / context transfer / "pick up where we left off" doc for the **next** session.

If the user provides text after **`/handoff`** (or answers the argument hint), treat it as **what the next session is for** and **tailor** the document toward that goal (priorities, open questions, what to skip).

## Where to save it (READ THIS — it's the point of a handoff)

Save to a **stable location that survives reboots and worktree deletion**, and is findable by the next session:

- **Directory:** `~/.claude/handoffs/` (create it if missing: `mkdir -p ~/.claude/handoffs`). This is outside every git workspace, is not wiped on reboot, and is not tied to a branch/worktree that gets cleaned up.
- **NEVER** save it: inside the repo or a worktree (`.claude/worktrees/…`, repo root, `.cursor/`, `docs/`) — it pollutes the tree, risks an accidental commit, and **vanishes when the worktree is removed**; nor in `${TMPDIR}` / `/tmp` — those are cleared on reboot, defeating the entire purpose.
- **Repo slug** = basename of the **main** working tree (de-worktree'd), so worktree runs land under the real project name:
  ```bash
  slug="$(basename "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)")" 2>/dev/null)"
  [ -z "$slug" ] && slug="$(basename "$(pwd)")"
  ```
- **Archive file:** `~/.claude/handoffs/handoff-<slug>-<YYYYMMDD-HHMMSS>.md` (timestamped, kept for history).
- **Latest pointer:** copy it to `~/.claude/handoffs/latest-<slug>.md` so a new session finds the newest handoff without knowing the timestamp:
  ```bash
  cp "<archive-file>" ~/.claude/handoffs/latest-<slug>.md
  ```
- Write the archive file with the **Write** tool (absolute path), then run the `cp`.
- **Prune old archives** so the folder never grows unbounded — keep the ~20 most recent per repo:
  ```bash
  ls -t ~/.claude/handoffs/handoff-<slug>-*.md 2>/dev/null | tail -n +21 | xargs rm -f
  ```

## Instructions

1. **Gather context** from the conversation thread: goals, decisions made, rejected alternatives, blockers, in-progress work, and explicit user constraints. Use **`git status`**, **`git log -5`**, and **`git diff --stat`** only to name branch/state — do not paste large diffs.
2. **Do not duplicate** content that already lives in durable artifacts. **Reference** these by path or URL instead of copying bodies: PRDs, plans, ADRs, issues, PRs, commits, migration files, long code blocks, full test output. For durable project state, reference the profile's docs (e.g. `doc_paths`, master-state) and **`~/skills/_shared/project-state.md`** — do not copy their bodies.
3. **Redact secrets and PII** before writing: API keys, tokens, passwords, connection strings, full emails/phone numbers, national IDs / tax refs, bank details, `.env` values. Use `[REDACTED]` or role labels ("operator ID on file").
4. **Write the document** using the template below. Keep it **dense but scannable** (~1–3 pages). Bullets over prose.
5. **Save** per **Where to save it** above (archive file + `latest-<slug>.md` pointer).
6. **Reply to the user** with:
   - The **full absolute path** to both the archive file and `~/.claude/handoffs/latest-<slug>.md`.
   - A **one-paragraph** summary of what the next agent should do first.
   - How the **next session picks it up**: run **`/sync`** (it reads `~/.claude/handoffs/latest-<slug>.md` and **auto-retires** it), or `@`-attach the file — no need to hunt for the path.
   - **Git snapshot:** branch, PR URL if any, whether **`main`** matches **`origin/main`**; point to **`~/skills/_shared/git-shipping-hygiene.md`** for sync steps — do not paste multi-line cleanup scripts.

## Suggested skills (required section)

In the document, include **Suggested skills** — 3–8 slash skills the **next** agent should consider, chosen for the **next-session focus** (user argument if given). Draw from the generic harness plus any the project profile adds:

- Generic: **`/sync`**, **`/study`**, **`/plan`**, **`/implement`**, **`/validate`**, **`/debug`**, **`/self-heal`**, **`/update-state`**, **`/review`**; UI work → the profile's design/token reference skill.
- Domain skills: whatever the active project profile's `domain_reviewers` / `compliance_checks` reference (e.g. an accountancy profile adds tax skills).

For each, add **one line**: why it applies. Do not paste skill bodies.

## Document template

```markdown
# Handoff — <slug>
Generated: <ISO-8601 local or UTC>
Next session focus: <user argument or "General continuation">

> **Retire when consumed:** once you've absorbed this and are continuing the work, retire it —
> `mkdir -p ~/.claude/handoffs/consumed && mv ~/.claude/handoffs/latest-<slug>.md ~/.claude/handoffs/consumed/`
> — or just let `/sync` do it. Don't leave stale context sitting in the inbox.

## TL;DR
<2–4 sentences: outcome sought, current state, single next action>

## Goal and scope
- **Original ask:**
- **Success criteria:**
- **Out of scope / explicitly deferred:**

## Current state
- **Done:**
- **In progress:**
- **Blocked:**

## Key decisions
- <decision> — <rationale> — <date if known>

## References (do not duplicate — read these)
| Artifact | Location |
|----------|----------|
| Project master state | <profile doc_paths / master-state doc> |
| Project state contract | `~/skills/_shared/project-state.md` |
| Deferred backlog | <profile's backlog doc, if any> |
| … | … |

**Note:** Handoff does **not** replace **`/update-state`** — durable WIP still lives in the project's master-state per `~/skills/_shared/project-state.md`.

## Repo / git snapshot
- **Branch:**
- **Working tree:** <clean | list high-signal paths only>
- **Worktree:** <none | absolute worktree path if the session ran in one>
- **Push state:** <unpushed commits | already pushed | open PR URL>
- **Recent commits:** <subjects only, max 5>

## Commands and evidence
- Commands already run (build, tests, scripts): <bullets>
- Failing checks / errors (redacted): <short summary>

## Open questions
- …

## Next agent — first 30 minutes
1. …
2. …
3. …

## Suggested skills
| Skill | Why |
|-------|-----|
| `/sync` | … |
| … | … |

## Sensitive data note
Secrets and PII were redacted. Do not paste production credentials into chat.
```

## Worktree-aware handoff

When the prior session ran inside a **git worktree** (`/worktree-new`):

- Still save the handoff to **`~/.claude/handoffs/`** (never inside the worktree — it disappears on `/worktree-cleanup`). Use the **de-worktree'd slug** (main-repo basename) as shown above.
- In the doc's **Repo / git snapshot**, record the **absolute worktree path** and reference **`${WORKTREE_PATH}/.worktree-handoff.md`** (branch, reserved next migration `N`, plan slice) — do not duplicate its body.

## Two channels: full snapshot (this skill) vs carry-forward baton (`/update-state`)

There are **two** session-to-session artifacts under `~/.claude/handoffs/`, with **different lifecycles** — do not conflate them:

- **Full snapshot** — `latest-<slug>.md`, written by **this skill** for "I'm stopping mid-thing, here's everything." Dense, one per repo, **retire-on-read** (`/sync` consumes and retires it).
- **Carry-forward batons** — `notes-<slug>-<branch>.md`, written by **`/update-state`** at a ship/merge boundary as tiny next-action notes. **Append-only per branch** (parallel agents accrue without clobbering), **persist-until-resolved** (`/sync` reads them non-destructively; **`/merge`** clears them on an exact key). Contract: **`~/skills/_shared/handoff-inbox.md`**.

`/handoff` writes the **snapshot**; it does **not** write batons. When your handoff's "Next agent — first 30 minutes" contains durable next-actions that should survive parallel sessions, note that **`/update-state`** is what files them as batons.

## Retiring a consumed handoff (cleanup — the other half of the lifecycle)

A handoff is a *hand-off*, not a permanent record. `latest-<slug>.md` is an **inbox**: while it exists there is unconsumed context; once the next session has absorbed it, it must be **retired** so stale context is never re-applied and the folder stays clean.

- **Automatic (preferred):** `/sync` in the next session detects `~/.claude/handoffs/latest-<slug>.md`, folds it into the "where we left off" summary, then retires it.
- **Any pickup path:** whenever an agent has read and absorbed the handoff (via `/sync`, `@`-attach, or paste) and is continuing the work, it retires the inbox pointer:
  ```bash
  mkdir -p ~/.claude/handoffs/consumed
  mv ~/.claude/handoffs/latest-<slug>.md ~/.claude/handoffs/consumed/ 2>/dev/null
  ```
  The **timestamped archive** (`handoff-<slug>-*.md`) is kept for history (subject to the ~20-file prune); only the inbox pointer is retired — so nothing is lost, but nothing stale lingers.

## Anti-patterns

- Leaving a **consumed handoff in the inbox** — a stale `latest-<slug>.md` gets re-applied by the next `/sync`. Retire it (above).
- Saving the handoff inside the git workspace — repo root, a worktree, `.cursor/`, or `docs/` (noise, accidental-commit risk, **lost on worktree cleanup**).
- Saving it in `${TMPDIR}` / `/tmp` (**lost on reboot** — the exact moment a handoff is needed).
- Hardcoding one project's paths/skills instead of reading the project profile.
- Pasting full diffs, migration SQL, or plan checklists already stored in-repo.
- Omitting **Suggested skills** or **Next session focus** when the user gave a `/handoff` argument.
- Including API keys, tokens, or personal identifiers "for convenience."
- Ending with a **multi-line git cleanup block** for the user to paste (reference `git-shipping-hygiene.md`; next agent runs sync).
