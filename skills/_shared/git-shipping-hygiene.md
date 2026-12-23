# Git shipping hygiene (commit · push · merge)

Single contract for **Claude Code** agents. Referenced by **`CLAUDE.md`**, **`~/skills/_shared/pr-reconcile.md`**, **`/implement`**, **`/merge`**, and **`/handoff`**.

## Repo adaptation (read first — this contract is repo-agnostic)

The **git logic** here is generic. Anything repo-specific comes from the active project profile
(`<repo>/.claude/project-profile.md`, else `~/skills/_shared/project-profile.default.md` — schema in
`~/skills/_shared/project-profile.md`):

- **`worktree_root`** — where isolated worktrees live. Examples below say `~/example-worktrees/` (the example-monorepo
  profile's dedicated external root); the default profile uses `.claude/worktrees/`. Read the profile, don't
  hardcode a path.
- **`session_scripts`** — the `scripts/cursor-skills/*.sh` commands below (`verify-session-root.sh`,
  `agent-session.sh`, `ship-preflight.sh`, `operator-ship.sh`, `migration-collision-check.sh`,
  `verify-remote-branch-deleted.sh`, `git-session-context.sh`) are the **example-monorepo profile's optional
  accelerators**. A repo whose profile lists none of them (the default) **runs the plain-git equivalent
  inline** — each script's fallback is noted where it appears. **Never HALT just because a script is
  missing**; the script is an optimisation, the git rule is the contract.
- **`default_branch` / `integration_branch`** — this doc writes `main`; substitute the profile's values.

Where an example uses `apps/app` / `apps/www` (example-monorepo's monorepo) or `example-app` / `example-www` (its Vercel
projects), map it onto the active profile's `code_paths` — a single-package repo collapses these to `app/**`,
`lib/**`, `components/**`.

## Goal

Agents **organise** commit → push → merge so operators do not hit: commits on **`main`**, divergent **`git pull`**, stacked-PR merge conflicts, or broken multi-line cleanup paste blocks.

---

## 0. Session root gate (mandatory before feature commits)

**Before** the first commit of product/docs/migration work, or before creating a feature branch, verify from the intended working directory that you are in an **isolated worktree on a non-default branch** — not the parent checkout, not `main` in a worktree.

If the profile defines a session-root script (example-monorepo: `bash scripts/cursor-skills/verify-session-root.sh`), run it. **Otherwise verify inline:**

```bash
git rev-parse --show-toplevel      # must be the worktree path, not the parent checkout
git branch --show-current          # must NOT be main / the default branch
```

| Result | Meaning |
|--------|---------|
| Cwd is an isolated worktree (under the profile's `worktree_root`) on a **non-`main`** branch | proceed. |
| Parent checkout, **`main`** in a worktree, or unknown root | **stop**; do not commit. |

**Create or attach** an isolated session — profile bootstrap when defined, else plain git / Claude Code:

```bash
# example-monorepo profile: bash scripts/cursor-skills/agent-session.sh <slug> --branch <feat|fix|chore>/<name> [--open]
# default:        git worktree add "<worktree_root>/<slug>" -b <feat|fix|chore>/<name> origin/<default_branch>
#                 (or Claude Code's EnterWorktree)
```

**Never** automate **`git checkout -b`** on the parent (primary checkout where **`.git`** is a **directory**).

---

## 1. Agent executes git operations

| Rule | Detail |
|------|--------|
| **Run it yourself** | When the user asks to ship, merge, sync **`main`**, or clean up branches, **run `git` / `gh` in the agent session** and report the outcome. |
| **No paste traps** | Do **not** give multi-line shell blocks for the user to paste unless they explicitly ask for copy-paste commands. |
| **One command per block** | User-facing commands: **one command** per fenced block or numbered step. |
| **No shell `#` comments** | Never put `# …` inside a command the user might paste — zsh runs `#` lines as commands; inline `#` breaks args (e.g. `git branch -d foo # cleanup` → git tries to delete branch `#`). Put notes in **prose outside** fences. |
| **Never `git config`** | Do not set global or local pull/rebase defaults; pass flags per command (`--ff-only`, `--no-rebase`, etc.). |

Optional context preamble (when the profile provides it): the example-monorepo profile's **`bash scripts/cursor-skills/git-session-context.sh`**.

### Auth blockers (ship preflight)

Before **`git push`**, **`gh pr create`**, **`gh pr merge`**, or a DB migration push at a push milestone, confirm the sandbox actually has the credentials (GitHub token / git remote).

If the profile defines a preflight script (example-monorepo: `bash scripts/cursor-skills/ship-preflight.sh`), run it. **Otherwise check inline:** `gh auth status` and `git remote -v` (and `git ls-remote origin` to confirm reachability).

| Ready? | Agent action |
|--------|--------------|
| **Yes** (auth + remote present) | Proceed with **§4** / **pr-reconcile.md**. |
| **No** | **HALT** — do **not** attempt push/merge/db push. Output **`BLOCKER`**, **`FIX`**, and the operator command (example-monorepo: **`bash scripts/cursor-skills/operator-ship.sh`**; else the exact `git push` / `gh pr create` for the operator to run). Do **not** enumerate multiple worktree paths unless the user asked for stacked-PR orchestration. |

This is the **only** exception to **“no paste traps”** above: a single operator command is allowed when the sandbox lacks GitHub or git-remote credentials.

| When migrations apply | Who |
|-----------------------|-----|
| Before merge (preview / local linked DB) | Operator **`/push`** or **`operator-ship.sh --with-db-push`** |
| After merge to **`main`** | **`.github/workflows/supabase-migrations-push.yml`** (when GitHub secrets are set) |
| Stacked PRs | Merge in order; CI applies each batch; merge **`origin/main`** into downstream branches per **§6** |

---

## 2. Sandbox Rule — parent stays on `main`; feature work in worktrees

| When | Rule |
|------|------|
| **Before any code edit or commit** | Run **§0** **`verify-session-root.sh`** — **HALT** on parent checkout or **`main`** in a worktree. |
| **`/implement` start** | The profile's worktree bootstrap or **`/worktree-new`** → feature branch only inside an isolated worktree (**`<worktree_root>/<slug>`**). |
| **Before first commit** | **§0** again if cwd may have changed. **Never** commit feature work on parent **`main`** unless the user **explicitly** directed commit-on-**`main`** this session. |
| **Ship to PR** | **PR reconcile** and **`/push`** from the **worktree** only; **skip push** on parent **`main`** without explicit instruction (see **pr-reconcile.md**). |

All feature, fix, and chore work → **`feat/*`**, **`fix/*`**, or **`chore/*`** in an **isolated worktree**. **No automated** in-place **`git checkout -b`** on the parent. Parallel agents **must not** pollute shared **`HEAD`** on the parent.

---

## 3. Sync `main` safely

### 3a. Parent checkout only (primary repo — `.git` is a directory)

The parent stays on **`main`**. Refresh **`main`** without checking out feature branches:

```bash
git fetch origin --prune
git pull --ff-only origin main
```

Use this on the **parent** after GitHub merges land on **`origin/main`**. **Do not** run feature **`git merge`** / **`git rebase`** on the parent.

### 3b. Before creating a worktree (from parent)

```bash
git fetch origin --prune
git pull --ff-only origin main
bash scripts/cursor-skills/agent-session.sh <slug> --branch <feat|fix|chore>/<name>
```

### 3c. Feature branch sync (inside the worktree only)

From the worktree root (after **§0** passes):

```bash
git fetch origin main
git merge origin/main
```

Resolve conflicts in that worktree; build; commit; push from the worktree.

**If `--ff-only` fails** (local **`main`** diverged from **`origin/main`**):

1. Inspect:

```bash
git log --oneline origin/main..main    # local-only commits
git log --oneline main..origin/main    # remote-only commits
```

2. **If local-only commits exist:** they must **not** stay on **`main`**. Either:
   - **Move to a feature branch** (create branch at current **`main`**, then reset **`main`** to **`origin/main`**), or
   - **`git cherry-pick`** onto the correct feature branch if only some commits belong elsewhere.
3. **If local-only commits are already on another branch** (check with `git branch -a --contains <sha>`) and the user does not need them on **`main`**, reset:

```bash
git reset --hard origin/main
```

4. **Do not** run bare **`git pull`** without a strategy — it fails when branches diverged and prompts for **`pull.rebase`** config.

---

## 4. Ship to PR (after commit)

Follow **`~/skills/_shared/pr-reconcile.md`** end-to-end: inspect branch, reuse vs new PR, **`git push -u origin HEAD`**, **`gh pr create`** / **`gh pr edit`**, report PR URL.

**Before push**, when the open PR is not fresh from **`main`**:

```bash
git fetch origin main
git merge origin/main    # or rebase only if user explicitly prefers rebase
# resolve conflicts; npm run build; commit; push
```

---

## 4a. Squash WIP before push (Vercel build-cost discipline)

Every push to a `feat/*`/`fix/*`/`chore/*` branch may trigger a preview/CI build (on a multi-project repo, only on whichever project the diff touches — see the profile's build config, e.g. the example-monorepo monorepo's `apps/*/vercel.json` `ignoreCommand`). To minimise build minutes, **batch WIP commits locally before the first push**:

| Situation | Pattern |
|-----------|---------|
| Incremental WIP on the latest commit | `git commit --amend --no-edit` |
| Several WIP commits to fold before first push | `git rebase -i HEAD~N` → mark all but the first as `s` (squash), edit the combined message |
| Re-pushing after squash | `git push --force-with-lease` (never plain `--force`) |

Targets: **≤2–3 logical commits per PR**. Avoid 5+ noisy preview-triggering pushes.

**Do not** squash after PR review has started unless the user asks — preserves reviewer diff context. The pairing rule is **squash-on-merge** (§5a), which produces a single `main` commit per PR regardless of WIP count.

---

## 4b. Push cadence (when to push)

**Whether to run `git push`** — not how to squash commits — is defined in **`~/skills/_shared/push-cadence.md`**.

Summary: build and commit locally as needed; push only when a documented trigger applies (user **`/push`** / explicit ship, merge-readiness, migrations, one PR refresh). **The default `/implement` closeout no longer pushes or opens a PR** — it commits locally and suggests the next step (push → open PR → review). **pr-agent** enforces the push gate before Step 5 in **pr-reconcile.md**.

---

## 5. Merge-readiness (before `gh pr merge`)

**Agents must check mergeability before** telling the user a PR is ready or running **`gh pr merge`**.

```bash
gh pr view <number> --json mergeable,mergeStateStatus,statusCheckRollup,headRefName,url
```

| `mergeStateStatus` | Action |
|--------------------|--------|
| **CLEAN** / **MERGEABLE** | Proceed if required checks pass. |
| **DIRTY** / **CONFLICTING** | Merge **`origin/main`** into the PR head branch, resolve conflicts, **`npm run build`**, push, re-check. **Do not** ask the user to merge until **`mergeable`** is true. |
| **UNSTABLE** | Report failing checks; fix or wait for CI. |

---

## 6. Stacked PR series (ordered slices)

When a plan or milestone ships **ordered PRs** (A → B → C) that touch overlapping files:

1. **Merge in order** (lowest dependency first).
2. **After each merge to `main`**, before merging the next PR:
   - **`git fetch origin`**
   - Merge **`origin/main`** into **each remaining open PR branch** (or delegate per PR).
   - Resolve conflicts on the branch, build, push.
3. **Proactive rule:** when closing slice *N* in **`/implement`**, if slice *N−1* merged recently, **update slice *N*'s branch** before handoff so the user does not hit **`GraphQL: Pull Request has merge conflicts`**.

---

## 5a. Squash-merge default (repo policy)

The repo allows only **squash** and **rebase** merging (`Allow merge commits` is disabled in GitHub settings — owner-set, do not re-enable without owner approval). This is the Vercel build-cost pairing for §4a: one PR → one squashed commit on `main` → one production build per project, regardless of how many WIP commits the PR had.

| Action | Command |
|--------|---------|
| Default merge | **`gh pr merge <number> --squash --delete-branch`** |
| User explicitly wants rebase | **`gh pr merge <number> --rebase --delete-branch`** |
| Plain `--merge` (merge commit) | **Forbidden by repo settings** — `gh` will return an error; do **not** try to flip the GitHub policy. |

For the `dev` → `main` integration release (**`/merge`** skill), the same squash-merge default applies unless the user names a different mode.

---

## 7. Landing a feature PR on GitHub

When the user asks to merge an open feature PR (not **`dev` → `main`** integration — that is **`/merge`**):

1. Run **§5 Merge-readiness**; fix conflicts on the branch if needed.
2. Merge with squash (default per **§5a**):

```bash
gh pr merge <number> --squash --delete-branch
```

Use **`--rebase`** only when the user explicitly asks. Plain **`--merge`** is forbidden by repo settings.

3. Run **§8 Post-merge local sync** in the same session (**§8a–§8d** — including **remote branch verify + purge**).
4. If merging **multiple PRs in one request**, repeat **§5** and **§8d** for **each** PR after every merge — do not batch **`gh pr merge`** without re-checking downstream PRs.

---

## 8. Post-merge habit — local sync and branch delete (MANDATORY)

After **any** successful **`gh pr merge`** or merge to **`main`** (agent or user on GitHub), the agent **MUST** run all three sub-steps immediately.

### 8a. Pre-checkout: check for uncommitted changes

**Before** switching away from the feature branch, inspect it for work that would be silently abandoned:

```bash
git status --short
git stash list
```

| Condition | Action |
|-----------|--------|
| **Clean working tree, no stashes** | Proceed to §8b. |
| **Uncommitted changes present** | Evaluate: are the changes part of the merged PR's scope? If yes → commit, push, and re-check merge-readiness (**§5**) before declaring merge done. If no (unrelated WIP) → stash (`git stash push -m "wip: <description>"`) or open a follow-up branch before proceeding. **Never discard uncommitted changes silently.** |
| **Stashes present** | Note them in the output and remind the user; do not pop or drop without explicit instruction. |

### 8b. Sync `main` on the parent

Merges land via **GitHub** (`gh pr merge`). On the **parent checkout** only:

```bash
git fetch origin --prune
git pull --ff-only origin main
```

| Rule | Detail |
|------|--------|
| **Never skip** | Do not report merge complete until parent **`main`** matches **`origin/main`**. |
| **Parent stays on `main`** | No **`git checkout <feature>`** on the parent — feature branches live in worktrees only. |
| **Diverged `main`** | If **`--ff-only` fails**, apply **§3a** recovery — do not use bare **`git pull`**. |
| **You advanced local `main`** | If **you** merged/committed onto local `main` yourself (a user-authorised direct-to-main merge — not a GitHub merge), sync **up**, not down: **`git push origin main`** (fast-forward). Never leave local `main` silently ahead of `origin/main` — see **§8e**. |

### 8c. Delete the local feature branch

`gh pr merge --squash --delete-branch` removes the **remote** branch; the **local** branch still exists until explicitly deleted.

```bash
git branch -D <merged-branch>
```

Use **`-D`** (force) because squash-merges produce a new commit — the branch tip is not reachable from `main`, so **`-d`** (safe delete) would always refuse. Squash-merge semantics make `-D` the correct default here; the safety gate is the PR merge itself (confirmed via §5 merge-readiness before this step).

| Situation | Action |
|-----------|--------|
| Branch **checked out in a worktree** | **Skip** `git branch -D`; run `/worktree-cleanup` first (**§9**). |
| Branch tip **not yet merged** (merge blocked / in review) | **Skip** `git branch -D`; do not delete unmerged work. |
| Branch **already deleted** (`git branch -D` says "not found") | OK — already clean; note it. |
| **Uncommitted changes** were found in §8a | Resolve §8a first — do not delete until clean or stashed. |

**Open feature work** continues in its isolated worktree (**`<worktree_root>/<slug>`**) — sync that worktree with **§3c** (`git merge origin/main` inside the worktree), not via parent **`git checkout`**.

Report: parent **`main`** short SHA, whether parent **`main`** matches **`origin/main`**, worktree cleanup (**`/worktree-cleanup`**), local branch deleted or skipped (reason), **remote branch deleted or purged (§8d)**, and any skipped cleanup.

### 8d. Verify remote branch deletion (MANDATORY)

`gh pr merge --delete-branch` **should** delete **`origin/<headRefName>`**, but it can **fail silently** when:

- the branch is still checked out in a **git worktree** (under the profile's `worktree_root` — e.g. **`.claude/worktrees/…`** or an external **`~/<project>-worktrees/<slug>`**),
- **`gh`** exits non-zero after the PR is already merged (local delete error),
- or the merge happened on GitHub UI without **Delete branch** checked.

**After every successful merge**, confirm the remote ref is gone and **purge** if not.

```bash
bash scripts/cursor-skills/verify-remote-branch-deleted.sh <headRefName>
```

| Exit | `REMOTE_BRANCH_STATUS` | Action |
|------|------------------------|--------|
| **0** | `ABSENT` | Remote deleted — OK. |
| **0** | `PURGED` | Ran with **`--purge`** — remote removed. |
| **1** | `STILL_PRESENT` | **Purge:** `bash scripts/cursor-skills/verify-remote-branch-deleted.sh <headRefName> --purge` (or `git push origin --delete <headRefName>`). |

Record in the output: **`remote branch: absent | purged | still_present (fixed)`**.

Manual equivalent: `git fetch origin --prune` then `git ls-remote --heads origin <headRefName>`.

**Pre-merge worktree preflight (before `gh pr merge`):** when the PR branch was implemented in a worktree, run **`/worktree-cleanup <slug>`** (or remove the worktree manually) **before** merge when the PR is already merged into **`main`** — or **immediately after** merge if cleanup was deferred. That avoids **`gh`** failing on local delete and reduces orphaned **`origin/feat/*`** refs.

```bash
git worktree list
```

If **`<headRefName>`** is checked out in any worktree, note the path in the merge report and still run **§8d** — remote purge does not require the worktree to be removed first.

**Multi-PR sessions:** run **§8d** after **each** merge, then **§9c** once at closeout to catch any missed remotes.

### 8e. Direction of sync — pull down vs push up (never leave `main` ahead) — MANDATORY

**§8b** covers the common case (a merge landed on **GitHub** → pull it **down** to the parent with `git pull --ff-only`). The inverse case is **just as mandatory**: when **you** advanced local **`main`** yourself — a user-authorised **direct-to-main merge or commit** (e.g. fast-forwarding a worktree branch into `main`, or a direct-to-main merge the user explicitly ordered) — the sync direction is **up**:

```bash
git push origin main
```

**The invariant (both directions): never declare the merge/cleanup done, or the tree "clean", while local `main` is ahead of `origin/main`.** A silently-ahead `main` is the exact divergence hazard **§3** exists to prevent — the next `pull --ff-only`, fresh worktree cut from `origin/main`, or teammate push turns it into a real divergence needing conflict recovery.

- **Explicit authorisation to write `main` = authorisation to push `main` this turn.** If the user told you to merge/land/"put it on" `main`, pushing to `origin/main` is the **completion** of that instruction, not a separate unrequested act — it does **not** fall under the no-auto-push default (that default is for feature branches and *unrequested* publishing — see **push-cadence.md**). "Merged to `main`" but sitting only in the local repo is not actually merged to `main` from the shared repo's point of view.
- **If you deliberately do not push** (no remote configured, missing creds via **ship-preflight**, or the user said *local only* / *don't push*), you MUST surface it as a **required, prominent** report line — never bury it or imply the state is clean: `main: AHEAD of origin/main by N — not pushed (<reason>)`.
- **Always report the end state explicitly:** `main: synced with origin (<sha>)` **or** `main: ahead of origin by N (push pending — <reason>)`. "Ahead of origin" is never a silent/default-OK end state.

---

## 9. Worktrees and branch cleanup

### 9a. Worktrees (isolated checkouts)

Creation: **`/worktree-new`** (**`~/skills/worktree-new/SKILL.md`**). Safe removal after merge: **`/worktree-cleanup`**.

Before **`git branch -d`** or **`git worktree remove`**:

```bash
git worktree list
```

| Situation | Action |
|-----------|--------|
| Branch checked out in another worktree | **Skip delete**; note path. |
| Worktree **locked** (Claude agent) | **Skip**; tell user to close that agent session first. |
| User explicitly wants forced cleanup | **`git worktree remove -f <path>`** only with explicit request. |

Do **not** bundle worktree remove + branch delete into one paste block for the user.

**After a merge, remove the worktree the PR was merged from — MANDATORY, not deferred.** Once the PR is merged and **§8a** confirms the worktree is clean, do not leave it registered:

```bash
git worktree remove <path>   # or /worktree-cleanup <slug> (worktree dir + local branch)
git worktree prune -v        # drop STALE registrations whose directory is already gone
git worktree list            # confirm only the parent checkout remains
```

**`git worktree prune`** is the piece often missed: a worktree whose **directory was already deleted** still shows in `git worktree list` and **blocks `git branch -D`** ("branch is used by worktree") until pruned. Always run `git worktree prune` after removing a worktree — and any time `git worktree list` shows a path that no longer exists on disk — then confirm the list shows only the parent checkout before declaring cleanup done.

### 9b. Feature branch cleanup

Feature branches are implemented in **worktrees** only. After merge: **`/worktree-cleanup <slug>`** (removes worktree + deletes local branch when safe). Parent **`§8b`** syncs **`main`** only — see **§8c** for branch delete skip rules when a worktree is still checked out.

### 9c. End-of-session branch audit

At the end of any loop, workflow, or multi-PR session, run a branch audit to catch lingering local branches:

```bash
git fetch origin --prune
git branch -v
```

Branches marked **`[gone]`** (remote deleted, local remains) are merged/abandoned remotes — safe to delete with **`git branch -D <name>`** after §8a uncommitted-changes check.

| Branch state | Action |
|--------------|--------|
| **`[gone]`** in `git branch -v` | Remote deleted — run §8a check, then `git branch -D <name>`. |
| **`[ahead N]`** with no open PR | Evaluate: if work is worth keeping, open a PR; otherwise discard with `git branch -D` after stashing or discarding changes explicitly. |
| **`[behind N]`** open feature branch | Merge `origin/main` into it to keep it current, or close if abandoned. |
| No tracking info, no open PR | Ask the user before deleting — may be local-only exploratory work. |
| `backup/*` branch | Never auto-delete; leave for explicit user instruction. |

**Audit trigger:** agents should run this audit after every `gh pr merge` and before declaring a session complete. Loops and workflow agents must run it as a closeout step (see **§11**).

---

## 10. Dirty tree check — scope before push or PR (MANDATORY)

**Before** **`git push`**, **`gh pr create`**, **`gh pr edit`**, or **PR reconcile** Step 5, the agent **MUST** run:

```bash
git status
git diff
git diff --cached
```

| Condition | Action |
|-----------|--------|
| Diff spans **multiple unrelated features** (mixed themes, unrelated domains, grab-bag files) | **HALT** — do **not** push or create/update a PR. Instruct **stash** of unrelated work or split into separate branches until **1 feature = 1 branch = 1 PR**. |
| Uncommitted work unrelated to the current plan | **HALT** — stash or branch-split before ship. |
| Single-feature scope | Proceed to **§4** / **pr-reconcile.md**. |

When the diff includes **`supabase/migrations/`**, **PR reconcile** also runs **`bash scripts/cursor-skills/migration-collision-check.sh`** before push (see **pr-reconcile.md**).

Referenced by **`/push`**, **`/implement`** closeout, and **pr-reconcile.md** preconditions.

### Per-project build skipping (multi-project repos only)

Skip this subsection on single-project repos. When the active profile describes a **multi-project build config**
that skips unrelated builds, rely on it instead of splitting PRs to "avoid the other build". Worked example —
the **example-monorepo monorepo**: both `apps/app/vercel.json` and `apps/www/vercel.json` carry an `ignoreCommand` that
skips a Vercel build when the commit does not touch:

- the project's own tree (`apps/app/**` or `apps/www/**` respectively),
- shared `packages/**`,
- root `package.json` or `package-lock.json`.

Plus `git.deploymentEnabled` patterns (`docs/*`, `chore/internal-*`, `chore/skill*`, `chore/agent-*`, `chore/state*`, `chore/git-*`, `chore/worktree-*`, `chore/migration*`) disable preview deployments entirely on `apps/www` for known app-only branch families (and symmetric `feat/www-*` / `fix/www-*` / `chore/www-*` for `apps/app`). Net effect there:

- Docs-only commit on `main` → both projects skip (no production build).
- `apps/app/**`-only push → the app project builds, the www project skips.
- `apps/www/**`-only push → the www project builds, the app project skips.
- Cross-app refactor (`packages/**`, root `package.json`) → both build (correct).

(example-saas, by contrast, is a single Next.js project — its `ci.yml` just skips docs-only PRs; there is no
sibling build to avoid.) When your profile documents a skip config, rely on it — do not waste a separate PR to
"avoid the other build". Just ship.

---

## 11. Handoff and closeout

- **`/handoff`**: include **branch**, **PR URL**, whether **`main`** is synced (**§8**), local branch deleted or skipped, and **PR strategy** branch name; reference this file for the next agent's first git steps (**§2** Sandbox Rule, **§10** dirty tree).
- **`/implement` closeout**: after **§10** passes, **commit locally** and stop — do **not** auto-push or open a PR. Report the branch + suggested next step (push → open PR → review; via `/push`, or `git push` + `gh pr create` + `/review`). Run **§9c branch audit** before reporting done. Ship to PR (**§4**) and the **§8 post-merge habit** apply only once the user actually pushes/merges; if the plan listed ordered PRs, note which merges remain and whether downstream branches need **`origin/main`** merged in.
- **Loop / workflow closeout (MANDATORY):** after every `/loop`, `/implement`, or multi-agent workflow session, run **§9c branch audit** and clean up any **`[gone]`** local branches. Report the final branch count in the output template.
- **Output template** after ship or merge:

```text
### Git
- Branch: <name>
- PR: <url> | merged #<n>
- main sync: synced with origin (<sha>) | ahead of origin by N (push pending — <reason>) | diverged (<action taken>)   ← never leave "ahead" silent (§8e)
- Local branch deleted: yes (<name>) | skipped (<reason>)
- Remote branch: deleted | purged (`git push origin --delete …`) | already absent
- Branch audit: <N [gone] deleted> | clean
- Stacked PRs: <updated branch names> | n/a
```

---

## Relation to other skills

| Skill / doc | Role |
|-------------|------|
| **`~/skills/_shared/push-cadence.md`** | When to **`git push`** (Vercel preview discipline) |
| **`~/skills/_shared/pr-reconcile.md`** | Push + open/update PR |
| **`~/skills/push/SKILL.md`** | Supabase **`db push`** + PR reconcile |
| **`scripts/cursor-skills/ship-preflight.sh`** | Push/PR auth gate (**Auth blockers** above) |
| **`scripts/cursor-skills/operator-ship.sh`** | Operator fallback when **`SHIP_READY=0`** |
| **`~/skills/merge/SKILL.md`** | **`dev` → `main`** integration release (explicit **`/merge`**) |
| **§7 above** | Feature PR **`gh pr merge`** when user asks to land PRs |
