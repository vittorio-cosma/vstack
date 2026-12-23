---
name: push
description: "Default `/push`: apply pending Supabase migrations (db push), AUTO-RUN `/update-state` (commit doc updates onto the branch so they ride in the PR), PR reconcile + git push, ensure an open PR, then AUTO-RUN `/review` on that PR. `/push to main`: skip PR + review — apply migrations, then land the current work on `main` via `/merge`. Use when the user runs /push, when work is ready to ship to a PR, or when the orchestrator fires the publish step of the Vstack pipeline."
argument-hint: "[to main]"
---

# Push (publish milestone)

## Two modes — decide this FIRST

Parse the invocation argument before touching git:

| Invocation | Mode | What it does |
|-----------|------|--------------|
| **`/push`** (no arg, or "push" / "ship" / "open PR" / "deploy preview") | **A — ship to PR + review** | Migrations → **auto-run `/update-state`** (commit docs on the branch) → PR reconcile + push → ensure an open PR → **auto-run `/review` on that PR**. No merge to `main`. |
| **`/push to main`** (arg contains "to main" / "merge to main" / "land on main") | **B — land on `main`** | Explicit **direct-to-`main`** authorization (trigger `main_write`). Migrations → **invoke `/merge`** to land the current branch on `main` with the full post-merge cleanup + auto `/update-state`. **No PR, no `/review`.** |

Choose **Mode B only when the user clearly authorizes writing `main`** ("to main", "merge to main", "land it on main"). A bare "push" / "ship" is always **Mode A**. If phrasing is ambiguous, default to **Mode A** and state which mode you chose. Everything below (Safety, Pre-flight, Ship preflight, step 0–1 migrations) applies to **both** modes; the mode split is in **Instructions**.

## Goal

**Mode A — default `/push`:**
1. Apply pending **`supabase/migrations`** to the linked database (**`supabase db push`** + migration sync).
2. **Auto-run `/update-state`** to refresh `master-state.md` / `TODOS.md` / regression-proof docs and **commit those doc edits onto the current branch** — so the documentation is correct *before* the push and rides in the PR (commit-only; the next step publishes it).
3. Run **PR reconcile** (**`~/skills/_shared/pr-reconcile.md`**) and **`git push -u origin HEAD`** (now carrying the doc commit).
4. Ensure an open PR exists (create or update).
5. **Auto-run `/review`** on that PR — the new default (no longer merely *suggested*).
6. Summarize the milestone (branch, PR URL, migration outcome, review verdict).

**Mode B — `/push to main`:**
1. Apply pending **`supabase/migrations`** (identical to Mode A step 1).
2. **Invoke `/merge`** to land the current branch on `main` and run its full post-merge habit (**git-shipping-hygiene.md §8a–§8d + §9a**) + auto **`/update-state`**. **Skip** PR creation and **skip `/review`**.
3. Summarize the landing (merged SHA on `main`, cleanup, migration outcome, nested `/update-state`).

**Push cadence:** **`~/skills/_shared/push-cadence.md`**. This skill is an explicit trigger — not the default after every green `npm run build`. Mode A fires on **`user_push`**; **`/push to main`** (Mode B) is the explicit **`main_write`** trigger (direct-to-`main` merge the user authorized). **`/implement`** closeout still commits **locally only** (no auto-push, no auto-PR) and suggests the next step — run **`/push`** to actually push and open the PR. Invoke **`/push`** when the user names it, asks to ship, or **Supabase** must reach the linked DB before CI.

## Safety rules

- Invoke when the user runs **`/push`** or clearly asks to push/ship (including migration publish).
- Force-push and push-to-**`main`** discipline: **`~/skills/_shared/git-shipping-hygiene.md` §4a / §2**. Only **Mode B (`/push to main`)** may write `main`, and only because the user named it (`main_write`); **Mode A never merges to `main`** — it stops at the open PR + `/review`.
- Prefer pushing the current active branch; do not silently switch branches without **PR reconcile** new-branch path.
- **`supabase db push`** applies pending migrations from `supabase/migrations/` to the **CLI-linked** remote only (`supabase link`). It does **not** replace staging/production pipelines—multi-environment applies still follow **`supabase/REMOTE_PUSH.md`** and project ops.

## MANDATORY — Pre-flight: scope and dirty tree (before push or PR)

**Before** **`supabase db push`**, **PR reconcile**, **`git push`**, or **`gh pr create`**, follow the dirty-tree / one-feature-one-PR HALT (`git status` + `git diff` + `git diff --cached`; on **`main`** without explicit direction → **HALT** per Sandbox Rule §2; multiple unrelated features → **HALT** → stash / split into separate branches) in **`~/skills/_shared/git-shipping-hygiene.md` §10**. If the branch has ≥4 WIP/fixup commits and reviewers haven't commented, squash to 1–3 logical commits first (**§4a**). Only a single-feature scope proceeds — never ship a polluted tree.

## MANDATORY — Ship preflight (before push, PR, or `supabase db push`)

From repo root (feature worktree), run the ship-preflight `SHIP_READY` HALT gate in **`~/skills/_shared/git-shipping-hygiene.md`** (Auth blockers section): `bash scripts/cursor-skills/ship-preflight.sh` → **0** = **HALT** (report **`BLOCKER`** / **`FIX`**, operator runs **`bash scripts/cursor-skills/operator-ship.sh`**); **1** = continue.

Skill-specific for **`/push`**: also parse **`SUPABASE_LINK`** and **`MIGRATION_SYNC`** from the output, and tell the operator to add **`--with-db-push`** to `operator-ship.sh` when local migration apply is needed before merge. The `SHIP_READY=0` HALT here also blocks `supabase db push`, not just push/PR.

**After merge to `main`:** pending migrations on the linked project are applied by **`.github/workflows/supabase-migrations-push.yml`** when configured; local **`supabase db push`** is still used for preview DBs before merge — see **`supabase/REMOTE_PUSH.md`**.

## Instructions

When the user asks for `/push`:

0. **Decide the mode** ("Two modes" table above), then run **Pre-flight (mandatory) — both modes:**

   - **Worktree guard (run first):** Run `git branch --show-current`. If the result is `main`, **HALT immediately** — do NOT proceed further. Say: `"HALT: you are on the main branch. Use '/push to main' to merge an existing branch, or create a feature branch first. Each session's code changes must live on their own branch."` The only exception is Mode B (`/push to main`) which is authorized by the user's explicit instruction.
   - Then run **`ship-preflight.sh`** and the **scope and dirty tree** checks above. **HALT** on failure — report **`FIX=`** or split/stash path; do not continue.

1. **Apply Supabase migrations (both modes)** (repo root):
   - Run **`bash scripts/cursor-skills/migration-sync-check.sh`** first; follow **`~/skills/_shared/migration-remote-sync.md`** for interpreting **`MIGRATION_SYNC_STATUS`**.
   - If status is **`PENDING`**, run **`supabase db push`** so pending migrations reach the linked database before or alongside publishing git history.
   - If the CLI reports **not linked**, auth failure, or **migration conflicts/drift**, stop and summarize the error; point the user at **`supabase/REMOTE_PUSH.md`** (`supabase login`, `supabase link --project-ref …`).
   - Do **not** print secrets or `.env` values.
   - Re-run **`migration-sync-check.sh`** after a successful push and mention the result briefly.
   - *(Mode B note: after merge, pending migrations are also applied on `main` by `.github/workflows/supabase-migrations-push.yml`; the local `supabase db push` here is still worth running so schema reaches the linked DB before the merge lands.)*

### Mode A — ship to PR + review (default `/push`)

2. **Auto-run `/update-state` FIRST (MANDATORY — docs must ride in the PR):** immediately, in the **same agent turn** and **before** PR reconcile / `git push`, run **`/update-state`** — read and follow **`~/skills/update-state/SKILL.md`** end-to-end against the work about to ship. It refreshes `master-state.md` / `TODOS.md` / the regression-proof docs and **commits those doc edits onto the current branch** (its step 10 "commit on the current branch" default). Constraints when nested here:
   - **Commit-only.** Do **not** let it open a separate `docs:` branch/PR or `git push` on its own — the PR reconcile + `git push` in the next step publishes the doc commit as part of *this* feature's PR (one push, one PR).
   - **Defer the close-the-loop question.** Fold `/update-state`'s "what's next?" (its step 9 / Output §"What's next?") into **this** skill's final milestone summary — don't stop and ask mid-push.
   - **Skip only if** the user said "no update-state" this turn, or nothing shipped that would make docs stale (a no-op run) — state why in the output.

3. **Session-push ownership guard (run BEFORE PR reconcile or `git push`):**

   Check whether the remote branch already exists:
   ```sh
   git ls-remote --exit-code --heads origin $(git branch --show-current) 2>/dev/null
   ```
   - **Exit 2 (remote branch does not exist):** this is a fresh push — skip this guard, proceed.
   - **Exit 0 (remote branch exists):** run:
     ```sh
     git log origin/$(git branch --show-current)..HEAD --format="%B" 2>/dev/null | grep -c "Co-Authored-By: Claude"
     ```
     If count is **0** → **HALT**: `"HALT: no-new-agent-commits — The remote branch <branch> already has commits from a prior or parallel session, and this session has no new agent-authored commits to push. This may be a parallel session that landed on the wrong branch. Reply 'push anyway' to override."` Wait for the user; if they reply "push anyway", proceed.
     If count is **≥1** → this session has commits to contribute — proceed.

   **Why this guard exists:** parallel sessions can resume from the same handoff and both land on the same branch. This guard stops a session from pushing when it hasn't authored anything new — the most common sign that it doesn't own the branch.

   **PR reconcile + git push** — follow **`~/skills/_shared/pr-reconcile.md`** (re-run **Step 0** dirty-tree checks there if the tree changed since pre-flight — the `/update-state` doc commit is expected and clean; then Steps 1–5: inspect branch, reuse vs new PR, merge-readiness, `git push -u origin HEAD`, `gh pr create` / `gh pr edit` as needed). When the diff touches **`supabase/migrations/`**, reconcile runs **`bash scripts/cursor-skills/migration-collision-check.sh`** before push (does not change **`supabase db push`** mechanics). **Git hygiene:** **`~/skills/_shared/git-shipping-hygiene.md`**. Capture the resulting **PR number/URL** (created or updated) — the next step needs it.

4. **Auto-run `/review` on that PR — with session-ownership guards (run these FIRST):**

   Before invoking `/review`, run two guards to ensure this session has standing to review:

   - **Guard 1 — skip merged/closed PRs:** Run `gh pr view <PR#> --json state -q '.state'`. If the result is `MERGED` or `CLOSED`, skip review entirely — log `"SKIP_REVIEW: merged — PR #<N> is already merged, nothing to review"` and move straight to the milestone summary. On any `gh` error (network, auth), fail-open: proceed with review.
   - **Guard 2 — skip PRs the agent didn't open:** This guard only applies when PR reconcile in step 3 **updated** an existing PR (not when it **created** a new one — a freshly created PR is this session's work by definition). For an updated PR, run: `git log origin/main..<branch> --format="%B" 2>/dev/null | grep -c "Co-Authored-By: Claude"`. If count is **0**, HALT: `"SKIP_REVIEW: no-agent-commits — PR #<N> has no agent-authored commits in this session. This looks like your own work — reply 'review anyway' to override."` Wait for the user; if they reply "review anyway", proceed. If count is ≥1, proceed — but also run Guard 3.
   - **Guard 3 — compaction-resume HALT:** A session boundary occurs whenever context is compacted. Agent commits from a *prior* session do not give the *current* session standing to auto-review — Guard 2's commit count reflects all-time Claude commits, not this-session commits. Apply this guard whenever PR reconcile **updated** (not created) a PR AND the session context shows signs of a prior-session handoff: the compaction summary mentions "PR already open", "branch already pushed", or the PR was opened before the earliest tool call in this session's uncompacted context. If any of those conditions hold, HALT: `"SKIP_REVIEW: prior-session-pr — PR #<N> was opened in a previous session. Reply 'review anyway' to override."` Wait for the user. **Why:** a resumed session can pass Guard 2 and auto-review a PR it never opened.

   All guards pass → run **`/review <PR#>`** immediately, in the **same agent turn** — read and follow **`~/skills/review/SKILL.md`** end-to-end against the PR. This replaces the older "suggest `/review` next" convention: `/push` now *runs* the review rather than telling the user to. Notes:
   - If `/review`'s Phase R4 triage emits **`Auto self-heal: RUN`**, that self-heal is allowed (it is `/review`'s sole write path). After it lands fixes, note whether a single **`pr_refresh`** push is needed to update the PR (push-cadence.md — at most one pre-merge refresh).
   - **`/push` never merges.** Mode A stops at "open PR + review verdict"; landing happens through **`/merge`'s Vstack tier gate** — which the agent may fire itself once the review rounds and local gate are green (agents merge under Vstack; the gate decides, not the operator).
   - Skip the auto-review **only** if the user said "no review" this turn, PR reconcile opened no PR (e.g. `push_trigger: skipped`), or a guard above triggered — state why in the output.

5. **Summarize the milestone:**
   - 1–3 bullets describing what was achieved (based on recent commits / the implemented plan).
   - **Branch** and **PR URL** (created or updated).
   - **`supabase db push`** outcome (applied migrations / already up to date / skipped due to link error).
   - **Review verdict** — the nested `/review` `REVIEW_REPORT` (`net_recommendation` + `blocking_count` + `self_heal`).

When the user asks for **`/push all`**, run first **`git status`**, commit changes, then **`git push -u origin HEAD`** (the current branch only, never `--all`) (still run **`supabase db push`** from repo root before or after commits per step 1 — prefer **`supabase db push`** before the final push so the milestone summary can include migration apply). `/push all` is a Mode-A publish; it does not merge to `main`.

### Mode B — land on `main` (`/push to main`)

2. **Confirm the authorization is explicit.** `/push to main` **is** the direct-to-`main` instruction (trigger `main_write`, push-cadence.md) — no extra confirmation prompt needed, the user named it. In this mode: **do not open a PR** and **do not run `/review`**. **Vstack guard:** this review-less path is lawful only for **T0 docs-only work** (`.md`-only may land direct) or an explicit operator override naming it — T1/T2 code always lands via Mode A + `/merge`'s tier gate, even when the operator says "to main" (land it through a gated PR instead and say why).

3. **Invoke `/merge` to land the current work on `main` and run all cleanup.** Read and follow **`~/skills/merge/SKILL.md`** end-to-end, targeting **current branch → `main`**:
   - If the repo has **no long-lived `dev` integration branch** (the default), feature work goes straight to `--base main` (see pr-reconcile.md "PR base branch"). So treat the **current feature branch as the head** and **`main` as the release branch**, and **skip `/merge` step 5 (dev back-merge) as a no-op** (there is no `dev` to re-align). If a `dev` branch is later adopted, drop this override and let `/merge` run its normal `dev → main` flow.
   - `/merge` owns the mechanics: pick/confirm the merge path (prefer `gh pr merge --squash --delete-branch` when a PR/branch already exists; otherwise its count-0 **local direct path** — parent `git pull --ff-only origin main` → merge the feature branch → `git push origin main` — which honors the "no PR" intent), the **post-merge habit** (§8a–§8d local sync, §8c/§8d local + remote branch delete, §9a worktree prune), and the **auto `/update-state`**.
   - Closeout invariants (`/merge` enforces, restate here): local **`main`** ends **fast-forwarded to `origin/main`** — never left behind or ahead (§8b / §8e); the worktree the work was merged from is **removed and pruned** (§9a).

4. **Summarize the landing:**
   - 1–3 bullets on what was landed.
   - **Merged SHA on `main`** + confirmation local `main == origin/main`.
   - **Cleanup**: local/remote branch deleted, worktree pruned.
   - **`supabase db push`** outcome.
   - Nested **`/merge` + `/update-state`** result.


## Output template

State the mode on the first line: `Mode: A (ship to PR + review)` or `Mode: B (land on main)`.

### Database (Supabase)
- **Migrations**: applied via `supabase db push` / already up to date / failed or skipped (short reason)

### Mode A — ship to PR + review

#### Update state (auto-run `/update-state`, before push)
- **Ran**: yes (docs committed on branch — they ride in the PR) / skipped (`<reason>` — e.g. no-op run, user said no update-state)
- **Docs updated**: master-state / TODOS / regression docs — or `none`

#### Ship to PR
- **Branch**: <name>
- **PR**: <url> (created | updated)
- **Push**: pushed / nothing to push / failed (with error)

#### Review (auto-run `/review`)
- **Ran**: yes (`/review <PR#>`) / skipped (`<reason>` — e.g. no PR opened, user said no review)
- **Nested `REVIEW_REPORT`**: `net_recommendation` (ship | fix-first | hold) · `blocking_count: <n>` · `self_heal: RUN | SKIP` — or `n/a` when skipped
- **Refresh push**: needed / not needed (only after a `self_heal: RUN` changed the tree)

### Mode B — land on `main` (only when `/push to main`)

#### Merge to `main` (via `/merge`)
- **Method**: `gh pr merge --squash` | local direct merge (`git merge` + `git push origin main`)
- **`main`**: `<short-sha>` — local `main` fast-forwarded to `origin/main` (`HEAD == origin/main`)
- **Cleanup**: local branch deleted · remote branch deleted/purged · worktree removed + pruned
- **`/update-state`**: ran (nested Output) | skipped (`<reason>`)

### Milestone summary
- <bullet>
- <bullet>
