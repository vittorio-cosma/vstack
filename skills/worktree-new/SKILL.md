---
name: worktree-new
description: "Spin up an isolated git worktree for parallel agent work: branch from origin/main, env link, migration number reserve, handoff doc. Use when the user runs /worktree-new or needs a second checkout without clobbering the parent tree."
argument-hint: "<slug> [--open] [--dispatch \"task\"]"
---

# Worktree new (`/worktree-new`)

## Goal

Create a **second working directory** on a **new feature branch** and **continue working there in the current session**. Reserves the next safe **`NNN`** migration prefix informationally. **`worktree-new.sh` writes `.worktree-handoff.md`** (including **`CONTEXT_ANCHOR`**) inside the worktree automatically.

**Default intent:** the user created the worktree to work in it right now. After setup, prefix every shell command with `cd "$WORKTREE_PATH" &&` and proceed — do **not** stop and ask them to open a new session.

## Session start (read first)

Run **before** any coding that might collide with another agent on the same machine:

The commands below assume the active project profile defines a **worktree bootstrap** in its `session_scripts`
(e.g. the example-monorepo profile's `scripts/cursor-skills/agent-session.sh` / `worktree-new.sh`). **When the profile
lists no such script** (default), use plain git or Claude Code's **`EnterWorktree`** instead —
`git worktree add "<worktree_root>/<slug>" -b <branch> origin/<default_branch>` — and skip the script-specific
stdout/handoff steps; the generic worktree logic (branch off the default branch, isolate, never work on the
parent) is identical.

| Situation | Action |
|-----------|--------|
| Any feature branch / commit work | The profile's session bootstrap (e.g. example-monorepo `agent-session.sh <slug> --branch … [--open]`), else `git worktree add "<worktree_root>/<slug>" -b <branch> origin/<default_branch>` / Claude Code `EnterWorktree` |
| Parallel Claude/Cursor sessions | **`--open`** — new IDE window on **`WORKTREE_PATH`**; parent stays on **`main`** |
| Approved **`/plan`** + **`/implement`** harness | Harness runs the profile's worktree bootstrap with **`--plan-path`** (or `EnterWorktree`); verify **§0** before commits |

**One worktree law:** **All** automated feature work uses an isolated worktree under the profile's
**`worktree_root`** (**`<worktree_root>/<slug>`**, default **`.claude/worktrees/<slug>`**) — never in-place
**`git checkout -b`** on the parent. **Note:** some repos (e.g. example-monorepo) treat **`.claude/worktrees/`** as
non-git runtime partial copies and use a dedicated external root (**`~/example-worktrees/`**) for real git
isolation instead — follow the active profile's `worktree_root`.

**Push cadence:** Commit locally in the worktree as needed; **one push per PR milestone** per **`~/skills/_shared/push-cadence.md`** — not after every agent turn.

## When to run

- User runs **`/worktree-new <slug>`** or asks for a parallel branch in an isolated worktree.
- Approved **`/plan`** **`### PR strategy`** names a branch — honour that exact branch name (do not invent a different one).

## Preconditions (mandatory)

1. **Session root gate** — after entering the worktree, confirm you are in the isolated worktree on a non-`main` branch before any commit (**`git-shipping-hygiene.md` §0**). Use the profile's session-root script when defined (e.g. example-monorepo `bash scripts/cursor-skills/verify-session-root.sh`); otherwise verify inline: `git rev-parse --show-toplevel` is the worktree path and `git branch --show-current` is not `main`/the default branch.
2. **Dirty Tree pre-flight** (per **`~/skills/_shared/git-shipping-hygiene.md` §10**) **before** creating a worktree:

```bash
git status
git diff
git diff --cached
```

| Condition | Action |
|-----------|--------|
| Diff spans **multiple unrelated features** | **HALT** — stash or split into separate branches; do not create a worktree on a polluted parent tree. |
| Single-feature or clean tree | Continue. |

3. **Branch name** — from the latest approved plan **`### PR strategy`**, or ask the user if none exists. Default slug-only naming (`feat/<slug>`) is **only** allowed when the user did not approve a different branch name.

## Helper script (when the profile provides one)

This section describes the example-monorepo profile's `worktree-new.sh` bootstrap — a convenience that automates the
generic worktree steps (branch, env link, migration reserve, handoff doc). **A repo whose profile lists no
`session_scripts` skips this entirely** and uses `git worktree add "<worktree_root>/<slug>" -b <branch>
origin/<default_branch>` (or Claude Code `EnterWorktree`); the fields below then have no equivalent — just
branch off the up-to-date default branch and start work.

From repo root (example-monorepo profile):

```bash
bash scripts/cursor-skills/worktree-new.sh <slug> --branch <branch-name> \
  [--plan-path <abs-plan.md>] [--plan-title "<short title>"] \
  [--install] [--copy-env] [--open]
```

- Default worktree path: the profile's **`worktree_root`** + **`<slug>`** (example-monorepo: **`~/example-worktrees/<slug>`**, override with **`--worktrees-root`**).
- **`node_modules`**: worktrees are created **without** installed packages. Pass **`--link-modules`** (fast symlink from parent, default for feature work) or **`--install`** (full copy when adding packages), or run **`npm install`** manually before **`npm run build`**.
- **`.env.local`**: script symlinks (or **`--copy-env`** copies) into **`apps/app/.env.local`** — that is where Next.js loads env for **`apps/app`**. A link at the worktree root alone is **not** enough (Clerk prerender / build fails). Source order: parent **`apps/app/.env.local`**, else parent repo-root **`.env.local`** (root link is also created when only root exists, for monorepo scripts). **Never** log env values.
- **`--link-modules`**: symlinks **`${ROOT}/node_modules`** into the worktree root — fast (milliseconds) and correct for read-only feature work in an npm-workspaces monorepo. **Harness / `/implement`** callers should pass **`--link-modules`** by default.
- **`--install`**: runs full **`npm install`** in the worktree (separate `node_modules`, ~500 MB, 1–3 min). Use only when the plan adds or removes packages. Do not combine with **`--link-modules`**.
- **`--plan-path`**: absolute path to approved plan (harness / **`/implement`**).
- **`--plan-title`**: short plan slice title in handoff (redact secrets).

Parse structured stdout: **`WORKTREE_PATH`**, **`WORKTREE_BRANCH`**, **`NEXT_MIGRATION_NUMBER`**, **`HANDOFF_PATH`**, **`ANCHOR_VERIFIED`**, **`ENV_APP_LINK`**, **`ENV_ROOT_LINK`**, **`NPM_INSTALL`**, **`NODE_MODULES_LINK`**.

## Handoff file (script-owned)

**`worktree-new.sh` writes `${WORKTREE_PATH}/.worktree-handoff.md`** after creating the worktree. It includes branch, path, created timestamp, next migration **`N`**, first-30-minutes steps, PR reminder, plan slice (from **`--plan-title`** or placeholder), and a **`CONTEXT_ANCHOR`** block. The script verifies branch and git root match before exiting (**`ANCHOR_VERIFIED=ok`**).

| Agent role | Action |
|------------|--------|
| After script succeeds | Confirm **`HANDOFF_PATH`** exists; attach **`@<path>/.worktree-handoff.md`** in a **new** session |
| Harness / **`implement-agent`** | Pass **`--plan-path`**; do **not** rewrite the full handoff — **`pr-agent`** updates **`pr_url`** only |
| Optional augment | If plan slice is still a placeholder, add one line under **Plan slice** (no secrets) |

Redact secrets and PII. Never paste **`.env.local`** contents.

## Claude Code (parallel sessions)

The **`Agent`** tool does **not** provide reliable **`working_directory`** scoping. For parallel Claude Code sessions:

- **Mode B (`--open`) is mandatory** — open a **new** IDE window on **`WORKTREE_PATH`**; do not implement in the parent chat.
- **Mode C:** every shell command must start with **`cd "$WORKTREE_PATH" && …`**; verify **`git rev-parse --show-toplevel`** matches **`CONTEXT_ANCHOR.worktree_path`** before edits.

## Three modes

### Mode A — work here (default)

1. Run pre-flight + **`worktree-new.sh`** (no **`--open`** flag). Pass **`--link-modules`** (default for feature work) or **`--install`** (only when plan adds packages).
2. Confirm **`HANDOFF_PATH`**, **`ANCHOR_VERIFIED=ok`**, **`ENV_APP_LINK`** not skipped on stdout. For modules: **`NODE_MODULES_LINK=symlink`** (fast, read-only) or **`NPM_INSTALL=done`** (full install) — **`NPM_INSTALL=skipped`** is valid when neither flag was passed; in that case run `npm install` manually before `npm run build`.
3. Report: worktree path, branch, next migration number.
4. **Continue working immediately** — prefix every shell command and file path with **`WORKTREE_PATH`**; verify **`git rev-parse --show-toplevel`** matches before edits.

**Do not** tell the user to open a new session or attach the handoff file — they created the worktree to work here.

### Mode B — open IDE (`--open` in user message)

1. Same as Mode A setup, plus pass **`--open`** to **`worktree-new.sh`** ( **`cursor`**, fallback **`code`** ).
2. State explicitly: **a new window starts a new agent**; this session stays on the parent checkout. **Do not continue implementation in the parent chat.**

### Mode C — subagent in worktree (`--dispatch “<task>”`)

1. Same setup as Mode A (handoff already written by the script).
2. Dispatch a Cursor **`Task`** with **`working_directory`** = **`WORKTREE_PATH`** ( **`generalPurpose`** or **`shell`** as appropriate). See **`~/skills/_shared/subagent-delegation.md`** (*subagent-in-worktree*).
3. Parent stays on the original checkout; summarize the subagent result when it completes.

Claude Code: prefer **Mode B** for parallel work; if using **`Agent`**, prefix every command with **`cd "$WORKTREE_PATH" &&`** — and dispatch a harness agent by its registered name (`subagent_type: "<agent-name>"`), not as `general-purpose`, or its model/effort pin will not bind (see `~/skills/_shared/subagent-delegation.md`, *Model binding*).

**Harness caller (workflow harness Phase 3):** When called from `implement-agent`, Mode C dispatches **`implement-code-agent`** (Claude Code: `subagent_type: "implement-code-agent"`) with `working_directory = WORKTREE_PATH`. Pass **`--plan-path`** to the script. Example prompt shape:

```
HARNESS_SPAWNED: true
branch_name: <WORKTREE_BRANCH>
approved_plan_checklist: <full plan text>
working_directory: <WORKTREE_PATH>
context_anchor: <verbatim from .worktree-handoff.md>
Scoped task: Execute approved plan checklist per ~/skills/agents/implement-code-agent.md.
Output shape: Final terminal line (LOOP_COMPLETE | LOOP_HALTED | ESCALATION).
```

## Anti-patterns

- **Env at worktree root only** — Next reads **`apps/app/.env.local`**; root-only symlinks look fine but break **`npm run build`** (Clerk prerender).
- **`npm run build` without modules** — fresh worktrees have no **`node_modules`**; pass **`--link-modules`** (fast symlink) or **`--install`** (full copy), or install manually. Check `NODE_MODULES_LINK` / `NPM_INSTALL` in stdout.
- **Absolute `.env.local` symlink** — the script creates symlinks with the parent checkout's absolute path. If the parent repo is moved or re-cloned, the symlink dangles silently; use **`--copy-env`** for portability.
- **IDE teleportation** — claiming the current chat “continues” inside the new Cursor window.
- **`git checkout <feature>`** on the parent repo while another session may run.
- Continuing implementation in the parent chat after **`--open`**.
- **`git checkout`** inside the worktree to jump to unrelated branches (the worktree is bound to one branch).
- Auto-merge or auto-push from the worktree without **PR reconcile** and user intent.
- Rewriting the full **`.worktree-handoff.md`** after the script created it (augment plan slice only if placeholder).
- Creating migrations without reading **`.worktree-handoff.md`** next-safe **`N`** (or running **`bash scripts/cursor-skills/next-migration-number.sh`** manually).
- Compliance / product scope expansion beyond the approved plan slice.

## Related

| Doc / skill | Role |
|-------------|------|
| **`/worktree-cleanup`** | Safe remove after merge |
| **`scripts/cursor-skills/next-migration-number.sh`** | Next **`NNN`** |
| **`scripts/cursor-skills/migration-collision-check.sh`** | Pre-push gate (**pr-reconcile.md**) |
| **`~/skills/_shared/git-shipping-hygiene.md` §9** | Worktree list / locked worktrees |
| **`/handoff`** | Session handoff; cite **`.worktree-handoff.md`** when prior session used a worktree |
