---
name: worktree-cleanup
description: "Safely remove a git worktree and delete the merged feature branch after PR merge. Use when the user runs /worktree-cleanup or asks to clean up feature worktrees."
argument-hint: "<worktree-path-or-slug>"
---

# Worktree cleanup (`/worktree-cleanup`)

## Goal

Remove an isolated worktree under the active project profile's **`worktree_root`** (e.g. **`~/<project>-worktrees/`** or Claude Code's **`.claude/worktrees/`**) and delete the feature branch **only when safe** — after the PR merged to **`main`**, with no uncommitted work and no lock.

## When to run

- User runs **`/worktree-cleanup <path-or-slug>`** after merging the feature PR.
- **Before `gh pr merge --delete-branch`** when the feature was implemented in this worktree — removes the checkout that makes **`gh`** fail local delete and often leaves **`origin/<branch>`** orphaned (then still run **`git-shipping-hygiene.md` §8d** after merge).
- Housekeeping when **`git worktree list`** shows stale paths.

## Resolve path

| Input | Resolved path |
|-------|----------------|
| Absolute path | Use as-is |
| Slug only | **`<worktree_root>/<slug>`** (the profile's `worktree_root`; default `.claude/worktrees/<slug>`) |

## Preconditions (refuse when any fail)

Run from **any** checkout of the repo (parent root is fine):

```bash
git worktree list
```

| Check | Refuse when |
|-------|-------------|
| **Uncommitted changes** | **`git -C <path> status --porcelain`** is non-empty |
| **Open PR** | **`gh pr list --head <branch> --state open`** returns a row |
| **Not merged** | The *Merged / safe-to-remove* check below matches **none** of its signals (the branch is still live, unmerged work) |
| **Locked worktree** | **`git worktree list`** shows **`locked`** — user must close the agent/IDE session first |
| **Wrong path** | Path is not a registered worktree |

**Merged / safe-to-remove check** — the branch is safe to remove if **either** signal holds. A **squash/rebase** merge makes the branch tip a *new* commit unreachable from `main`, so the plain ancestor test is **not** enough (it would wrongly refuse every squash-merged branch); and "no remote branch" is **not** a safe signal on its own (a never-pushed WIP branch also has no remote — deleting it would lose unpushed commits):

```bash
git fetch origin --prune
gh pr list --state merged --head <branch> --json number   # 1. squash/rebase/ff merge — a row ⇒ the PR truly landed, its content is in main
git rev-list --count origin/main..<branch>                # 2. 0 ⇒ the branch has NO commits missing from main (nothing to lose, e.g. merged-and-purged or ff-merged)
```

**Safe to remove** iff signal 1 returns a row **or** signal 2 is `0`. **Refuse (keep)** when the branch has commits **not** in `origin/main` (signal 2 `> 0`) **and** no merged PR — that is **unmerged work** (including live, never-pushed WIP), never delete it, even if the remote branch is gone. Also refuse on any **open PR**.

**Detached HEAD (no branch):** if the worktree is clean, unlocked, not the current checkout, **and** `git -C <path> rev-list --count origin/main..HEAD` is `0` (no commits missing from main), it is safe to remove the directory (nothing to lose). If it has commits ahead of `origin/main`, **keep** and report.

## Cleanup steps (when all checks pass)

```bash
git worktree remove <path>
git branch -D <branch>   # -D (force): a squash/rebase merge leaves the tip unreachable from main, so -d would wrongly refuse; the Merged check above already proved it landed
git worktree prune -v    # drop any stale registration whose directory is now gone
```

| Situation | Action |
|-----------|--------|
| **Detached HEAD (no branch)** | Remove the worktree only (**`git worktree remove <path>`**); there is no branch — **skip** **`git branch -D`** |
| Branch checked out elsewhere | **Skip** **`git branch -D`**; report other worktree path |
| User explicitly requests force | **`git worktree remove -f <path>`** only with explicit request (**git-shipping-hygiene.md** §9) |

## Output

Report **`git worktree list`** before and after, branch deleted or skipped, and **`main`** sync reminder (**§8 post-merge habit**) if the user just merged.

## Related

- **`/worktree-new`** — creation + **`.worktree-handoff.md`**
- **`~/skills/_shared/git-shipping-hygiene.md` §9** — locked worktrees and force-remove policy
