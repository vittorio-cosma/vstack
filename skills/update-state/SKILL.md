---
name: update-state
description: "Updates master-state.md, TODOS, and regression-proof docs to match what a PR is about to ship (or just shipped), then asks what’s next. Commits its doc edits onto the current branch so they ride in the PR. Runs when the user calls /update-state, and is auto-invoked by /push (Mode A) BEFORE the git push — so the doc commit rides in the PR — and by /merge before a merge so the doc updates land on main through the squash."
---

# Update State (master-state + regression-proof docs)

## Hosts & canonical state

**Agents (Cursor + Claude Code)** share one write contract: **`~/skills/_shared/project-state.md`**.

- **Active WIP** → `master-state.md` §2–§4 (short bullets only in §3).
- **Deferred backlog** → `TODOS.md`; mark finished items `— DONE (YYYY-MM-DD)` and move historical DONE blocks to **`TODOS-archive.md`**.
- **Never** paste long TODOS prose into §3 — one-line pointer at most.
- After edits: confirm **no duplicate open item** across §3 and `TODOS.md`.
- When Doc delta lists **>3 doc paths**, delegate **`documentation-steward`**; caller verifies steward edits.

## Goal

1. Keep **`master-state.md`** the accurate **WIP / shipped / decisions** source of truth for `/sync`. **Path:** repo-root `master-state.md` first; if absent, legacy `docs/architecture/master-state.md` (older repos) — write back to whichever one exists, do not create a second copy.
2. Update **any other documentation that session work would make stale or that future agents need** to avoid repeating mistakes—**only where the session actually touched that domain** (no doc spam).

## Instructions

When the user asks for `/update-state`:

0. **Reconcile approved plan Doc delta** (when an approved `/plan` exists in the session): for every path listed under **`### Doc delta`**, confirm the file was updated in this session or record **no change — (reason)** in your output. Do not skip paths because the diff was “obvious.”

### A — `master-state.md` (always)

1. Open and read `master-state.md` (repo root; fall back to legacy `docs/architecture/master-state.md` if the root file is absent).
2. Identify the **recently completed feature** (from the latest implemented work / approved plan in this session).
3. Identify any **explicit user decisions/feedback** stated during the just-finished work that affect roadmap/WIP (examples: “don’t migrate `/settings` to the new layout”, “exports must include archived rows”, “UI-only date formatting—don’t change API payloads”, etc.).
4. Update the document:
   - Move that item (or bullet group) out of **WIP / Current Priorities** and into **Current Operational State (What is Working)** when it is **done**.
   - Keep wording consistent with surrounding sections (short bullets, no excessive detail).
   - Persist user decisions/feedback so future `/sync` reflects them. Prefer one of:
     - Add/append a short bullet under the most relevant existing section (Priority 1/2, Guardrails, Known Gaps), OR
     - Append a **dated** bullet under **`## 4. Decisions & Preferences`**.
   - If user feedback explicitly rejects/defers an existing WIP item, update that WIP bullet to reflect reality (e.g. prefix with `DEFERRED:` / `REJECTED:` and add the reason), rather than leaving it as the “current task”.
5. Do not invent accomplishments or preferences. Only write decisions that were **explicitly stated by the user** or are **directly entailed by merged/shipped code** (e.g. a new module path that is now canonical). If it is unclear what to record, ask the user which item/decision to record. Do **not** label work **(shipped)** in §4 until it is on **`main`** (or the user confirms production deploy)—feature-branch-only work stays neutral or cites the PR. **Exception:** when **`/merge`** invokes you **immediately before** it merges the PR, you may cite the PR that is about to land as the ship event — the merge is part of the same operation, so the docs are correct the moment they reach **`main`**.

### D — `TODOS.md` and archive (when deferrals or backlog items changed)

Follow **`~/skills/_shared/project-state.md`** § **`/update-state` (write)**:

1. Mark completed deferred items `— DONE (YYYY-MM-DD)` in **`TODOS.md`**.
2. Move historical DONE / strikethrough blocks to **`TODOS-archive.md`** (do not leave clutter in the active backlog).
3. Add new deferrals as a new **`TODOS.md`** section; at most a **one-line** pointer in **`master-state` §3** or **§4**.
4. Confirm **no duplicate open item** across §3 and **`TODOS.md`**.

Skip this section when the session did not add, complete, or defer backlog items.

### B — Regression-proof documentation (conditional)

6. **Infer scope from the session** (git diff, commits, or the user’s summary): what areas did we actually change?
7. For each area below, **if and only if** the session materially changed that area, open the listed doc(s) and apply **minimal** edits (add/update a short bullet, fix an outdated path, or add a “do not / must” guardrail). If nothing is stale, **skip**.

**The rows below are the example-monorepo profile's worked example.** Map "session touched…" onto the **active project profile's `domain_scopes`** and "update" onto its **`doc_paths`** (see **`~/skills/_shared/project-profile.md`**). A repo with a different profile substitutes its own domains → docs and ignores rows for scopes it doesn't have (e.g. example-saas has no compliance row; its equivalents are: tenant-wall/RLS or lane change → `docs/architecture/master-state.md` + `docs/architecture/decisions.md`; design-system change → `docs/design/`). The generic rows (Supabase schema, global stack → `CLAUDE.md`, deferred backlog → `TODOS.md`) apply everywhere.

| Session touched… | Update (pick what applies) |
|------------------|----------------------------|
| **Regulated API** integration, headers, OAuth, sync, submission | `docs/compliance/*` and the architecture docs that list routes and connectors. |
| **Supabase schema**, migrations, RPCs, retention, `organisation_id` text vs uuid, RLS, new tenant-scoped tables | `docs/architecture/db-tenant-map.md`; ensure **`master-state`** notes migration deploy order if user-facing. |
| **Account / Person / Company** model, onboarding, org resolution, nav lanes, terminology | `docs/architecture/architecture.md` §0 (and related bullets only if the doc is wrong). |
| **Product scope, roadmap milestone** | `docs/product/roadmap.md` only if the session **explicitly** completed or reprioritised roadmap-level work. |
| **MVP ICP / Minimum Viable Segment** | `docs/product/minimum-viable-segment.md` when the session **defines or changes** who the MVP targets first. |
| **Global stack / repo facts** (new canonical `lib/` module, new env var, new build guard, directory layout) | `CLAUDE.md` — **brief** bullet or path correction; do not duplicate `master-state` prose. |
| **Recurring UI law** (layout, tokens, date/display conventions that must not regress) | Follow **`~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md`** for scoped reads; update `docs/product/ui-ux-guidelines.md` for **product (`apps/app`)** patterns; for **`apps/www`** layout/hero/chat invariants update **`apps/www/DESIGN.md`** (canonical) and/or `docs/product/website_UI_best_practices.md` for cross-cutting www guardrails — do not duplicate long prose across both. |
| **New integrator / API contract** (breaking enums, new 409 shapes) | Existing doc if one exists (e.g. `docs/api/…`); else a single **Known Gaps** or **Decisions** bullet in `master-state.md`. |
| **Deferred backlog** (CEO review option B, post-MVP ops, multi-step follow-ups) | **`TODOS.md`** per **`project-state.md`**; **`TODOS-archive.md`** when moving completed history; optional one-line **`master-state` §3/§4** pointer only. |

8. **Quality bar for extra docs:**
   - Prefer **one or two sentences** or a **single bullet** over new long sections.
   - Do **not** duplicate the same paragraph in three files—**cross-reference** (`master-state` + one canonical deep doc).
   - Do **not** edit past migrations or invent compliance rules.

### C — Close the loop

9. After edits, ask the user:
   - What task should be added to **WIP** next (and **Priority 1 or 2**)?
10. **Commit the doc changes so they ride in the PR (repo-aware commit target).** Stage **only** the documentation files you changed (never `git add -A`) and **commit** with a `docs: …` message.
    - **Default — commit on the current branch.** On a feature/integration branch (i.e. **not** the release branch), commit there so the docs ship as **part of the PR**. When **`/merge`** invokes you before the merge, these land on **`main`** *through* the squash — never as a separate direct-to-`main` commit afterward. **Push** per **`~/skills/_shared/push-cadence.md`** (when the user wants a PR, the harness already pushed, or the user ran **`/push`** / **`/merge`**); otherwise commit-only on the branch is fine.
    - **On the release branch (`main`) — two sub-cases:**
      - **Post-merge doc reconciliation (after `/merge` completed this session).** If HEAD is `main` and the conversation shows `/merge` just ran (or `git log --oneline -1` on `main` is a squash commit that landed this session), commit directly to `main` and `git push origin main`. This is authorized post-merge cleanup — factual reconciliation of what already shipped — not a bypass of PR discipline. No separate branch or PR needed.
      - **Cold start on `main` (no prior merge this session).** Commit directly **only** when the user **explicitly authorized** a direct-to-`main` land (`/push to main`, "merge directly to main", or repo policy permits it). Otherwise **do not commit to `main`** — open a short `docs:` branch → PR, or leave the edits **staged** and tell the user.

### E — Leave a baton for the next session (carry-forward note)

11. **Append a carry-forward "baton"** so the next session's **`/sync`** knows the very next actions — following **`~/skills/_shared/handoff-inbox.md`** (read it; it holds the storage, slug/branch resolution, bullet schema, and concurrency contract). In short:
    - **Append-only, own branch.** Write to `~/.claude/handoffs/notes-<slug>-<branch>.md` (per-branch file → parallel agents never clobber each other). **Never** edit or delete another branch's file here — resolution is **`/merge`**'s job on an exact key.
    - **One bullet per next-action / watch-out**, dated, `P1|P2|watch`, redacted, and **pointing** at `master-state §3` / `TODOS.md` rather than duplicating them. Tag it `[closes: <ref>]` (`#PR`, `state:<slug>`, `todos:<slug>`) when it maps to an item a future merge will close — that exact key is what lets **`/merge`** later clear it automatically.
    - **Teeth:** every bullet carries a `[closes:]` pointer **or** is typed `watch`; a bare pointer-less "todo" belongs in **`TODOS.md`**, not the baton. **Skip** this step on a no-op run (nothing shipped / nothing to carry forward).

## Output template

### Master state updated
- **Moved to What is Working**: <item or “none”>
- **Removed / adjusted WIP**: <item or “none”>

### TODOS (if any)
- **DONE / archived / new deferrals**: <item or “none”>

### Regression docs (if any)
- **File**: <path> — <one-line why updated>
- (omit this whole subsection if only `master-state.md` changed)

### Baton left for next session
- **Appended to** `notes-<slug>-<branch>.md`: <n bullets, or “none — nothing to carry forward”>

### What’s next?
What do you want to add to **WIP** next (and should it be **Priority 1** or **Priority 2**)?
