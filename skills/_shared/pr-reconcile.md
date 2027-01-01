# PR reconcile (ship to PR)

Referenced by **`CLAUDE.md`**, **`/implement`**, **`/push`**, and **`## Shipping`** in **`~/skills/_shared/plan-grounding.md`**. **Merge-readiness, stacked PRs, post-merge sync, and “agent runs git” rules:** **`~/skills/_shared/git-shipping-hygiene.md`**. Do not duplicate those algorithms here.

## Goal

After scoped commits on a feature branch, ensure the branch is pushed to **`origin`** and tied to the **correct open pull request** — reuse when scope matches; **new branch + new PR** when in doubt.

## Preconditions (all required unless noted)

- **`npm run build`** has passed for the implementation slice (skip only for markdown-only agent-docs chores when no product code changed).
- At least one **scoped commit** exists on the current branch (do not push uncommitted work as “shipped”).
- Current branch is **`feat/*`**, **`fix/*`**, or **`chore/*`** — not **`main`** (unless the user explicitly directed commit/push on **`main`**).
- User did **not** ask for **commit only** / **no push** / **local only**.
- Working tree has **no mixed unrelated features** — if it does, **HALT** and split into separate branches before reconcile (**git-shipping-hygiene.md** §10).

## Step 0 — MANDATORY pre-flight: dirty tree and scope

**Before** reuse/push/PR steps, run the dirty-tree / one-feature-one-PR HALT (`git status` + `git diff` + `git diff --cached`; multiple unrelated features → **HALT** → stash / split into separate branches) in **`~/skills/_shared/git-shipping-hygiene.md` §10**. On **`main`** with no explicit push-to-**`main`** direction, also **HALT** per the Sandbox Rule (**git-shipping-hygiene.md** §2). Only a single-feature scope on a **`feat/*`** / **`fix/*`** / **`chore/*`** branch continues to Step 1.

### Migration collision gate (when diff touches migrations)

When **`git diff main...HEAD`** (or staged/unstaged migration paths) includes files under **`supabase/migrations/`**, run **before Step 5 push**:

```bash
bash scripts/cursor-skills/migration-collision-check.sh
```

| Exit code | Action |
|-----------|--------|
| **0** | Continue to Step 5. |
| **1** | **HALT** — rename colliding **`NNN_*.sql`** per script hints; re-run check; do not push until clean. |

Read-only script; does not rename files. Reserve the next safe **`N`** at branch creation via **`next-migration-number.sh`** (**`/worktree-new`** or manual).

## PR base branch

- **Today:** new PRs use **`--base main`**.
- **Future:** when the repo adopts a long-lived **`dev`** integration branch ([`TODOS.md`](../../../TODOS.md) post-MVP), use **`--base dev`** (or the repo default) for feature PRs; release PRs remain **`dev` → `main`** per **`~/skills/merge/SKILL.md`**.

## Step 1 — Inspect git state (branch and PR scope)

From repo root (after Step 0 passes):

```bash
git log main..HEAD --oneline
git diff main...HEAD --stat
```

Record: branch name, whether ahead of remote, diff scope.

## Step 2 — Resolve existing PR (if any)

**If the user named a PR** (URL, number, or branch):

```bash
gh pr view <number-or-url> --json number,title,state,headRefName,baseRefName,url
```

Proceed only if **`state`** is **`OPEN`** and **`headRefName`** matches the branch you will push (or you are about to create that branch).

**Else list open PRs for this branch:**

```bash
gh pr list --head "$(git branch --show-current)" --state open --json number,title,url,headRefName
```

## Step 3 — Reuse vs new branch + PR

**Reuse** the current branch and its open PR only when **all** are true:

| Check | Requirement |
|-------|-------------|
| Branch | `feat/*`, `fix/*`, or `chore/*` |
| PR state | Exactly one sensible **open** PR for this head (or user-named PR matches) |
| Scope | `git diff main...HEAD` contains **only** this task’s files/themes |
| Title/body | PR title (and body if present) still describe that diff; in a phased plan the title names its slice, e.g. `(slice 1.1)` (**`phased-plan.md`**) |
| Session | User did **not** start an unrelated feature this session |
| History | No unrelated commits already on the branch |

**In doubt → new branch + new PR** (do not overload a stale or mismatched PR).

### New branch path (when reuse fails)

```bash
git fetch origin --prune
git pull --ff-only origin main    # on parent only; parent stays on main
bash scripts/cursor-skills/agent-session.sh <slug> --branch <feat|fix|chore>/<slug>
cd "${VSTACK_WORKTREE_ROOT:-$WORKTREE_PATH}"
bash scripts/cursor-skills/verify-session-root.sh
# Move work: cherry-pick commits from old branch into the worktree, or re-apply — never leave unrelated commits
git push -u origin HEAD
gh pr create --base main --title "<matches diff>" --body "$(cat <<'EOF'
## Summary
<1–3 bullets from commits>

## Test plan
- [ ] …
EOF
)"
```

If the old branch was already pushed with wrong scope, **do not** force-push the old branch; leave it and use the new branch/PR.

## Step 4 — Merge-readiness (before push or merge)

When the PR branch may be behind **`main`** (stacked series, long-lived branch, or after an upstream PR merged):

```bash
git fetch origin main
git merge origin/main
```

Resolve conflicts, run **`npm run build`**, commit, then push. Before **`gh pr merge`**, verify **`mergeable`** per **git-shipping-hygiene.md** §5. After merge, run **§8a–§8d** (including **`git ls-remote`** + **`git push origin --delete <branch>`** if the remote ref still exists).

## Step 4a — Ship preflight (MANDATORY)

Before **`git push`** or **`gh pr create`**, run the ship-preflight `SHIP_READY` HALT gate (`bash scripts/cursor-skills/ship-preflight.sh`; **0** → **HALT**, report **`BLOCKER`** / **`FIX`** / **`bash scripts/cursor-skills/operator-ship.sh`**, do not push; **1** → continue to Step 4b) in **`~/skills/_shared/git-shipping-hygiene.md`** (Auth blockers section).

## Step 4b — Push gate (MANDATORY)

Before **`git push`**, name the **`push_trigger`** (`user_push` / `merge_readiness` / `migrations` / `pr_refresh`, or `skipped`) from the trigger table in **`~/skills/_shared/push-cadence.md`**. **The default `/implement` closeout is `skipped`** — it no longer auto-pushes or auto-opens a PR.

If **`skipped`**, skip Steps 5–6; commit locally and output **`Push: skipped (<reason>)`**, the branch name, and the suggested next step:

> **Next: push, open PR, and review it**
> - `git push -u origin <branch>`
> - `gh pr create --base main --title "…" --body "…"`  (or run **`/push`**)
> - `/review` (or `/code-review`) the PR before merge

Parent agents other than **pr-agent** must not push except when the user invokes **`/push`** or explicitly ships.

## Step 5 — Push

**Before push, squash WIP if needed** (Vercel build-cost discipline — see **git-shipping-hygiene.md** §4a). Inspect the commits on the branch:

```bash
git log main..HEAD --oneline
```

| Commit count | Action |
|--------------|--------|
| 1–3 logical commits | Proceed to push. |
| ≥4 commits, mostly WIP/fixup against the same theme | **Squash**: `git rebase -i HEAD~N` → fold WIP into 1–3 logical commits → then `git push --force-with-lease` (if a previous push exists) or `git push -u origin HEAD` for the first push. Skip the squash if reviewers have already left comments on individual commits — preserve their context. |

Then push:

```bash
git push -u origin HEAD
```

- Force-push and push-to-**`main`** rules: **`~/skills/_shared/git-shipping-hygiene.md` §4a** (use **`--force-with-lease`** only when squashing your own untouched WIP) and **§2** (never push **`main`** unless the user explicitly directs that workflow).

If no open PR exists after push:

```bash
gh pr create --base main --title "<matches diff>" --body "…"
```

If PR exists but title/body drifted from diff:

```bash
gh pr edit <number> --title "…"   # optional --body
```

## When to skip push entirely

| Situation | Action |
|-----------|--------|
| Read-only session (no commits) | Skip; report N/A |
| User: commit only / no push / local only | Skip; report branch + next steps |
| On **`main`** without explicit push-to-main | Skip; suggest feature branch |
| Mixed unrelated changes in tree | Stop; split into separate branches first |
| Build failed | Fix build before push |

## Output template (handoff)

Report to the user:

```text
### Ship to PR
- Branch: <name>
- push_trigger: skipped | user_push | merge_readiness | migrations | pr_refresh
- Push: pushed | already up to date | skipped (<reason>)
- PR: <url> (created | updated) | n/a (not opened — default closeout)
- Base: main
- Next step: <when skipped: push → open PR → review> | n/a
- Note: <optional — e.g. migration db push still needed via /push>
```

## Relation to `/push`

- **Default implement closeout:** **pr-agent** commits **locally only** (`push_trigger: skipped`) and suggests the next step (push → open PR → review). It does **not** auto-push or auto-open a PR. The user runs **`/push`** (or `git push` + `gh pr create`) to actually publish.
- **`/push` slash command:** the explicit ship path — runs Steps 5–6 above (push + `gh pr create`/edit), plus **Supabase** migration sync + **`supabase db push`** per **`~/skills/_shared/migration-remote-sync.md`** before or alongside the same git/PR steps.

## Relation to `/merge`

- **PR reconcile** ships **feature branch → open PR** for review.
- **`/merge`** is for **merging** integration/release branches (e.g. future **`dev` → `main`**) — explicit user invocation only; see **`~/skills/merge/SKILL.md`**.
