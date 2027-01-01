---
name: worktree-cleanup
description: "Remove a merged worktree and its branch. Use when the user asks to clean up worktrees; `vstack merge` already does this for what it lands."
argument-hint: "<worktree path or slug>"
---

# Clean up a worktree

1. `git fetch --prune origin` and `git worktree list`. Never remove the main checkout or the
   worktree you are in.
2. Safe to remove only if all are true: `git status` there is clean, it is not locked, its branch has
   no open PR, and the work landed. Landed means a merged PR for that branch whose head is the
   branch's current commit, or no commits beyond `origin/main`.
3. `git worktree remove <path>`, then `git branch -d <branch>`. After a squash merge that needs `-D`;
   use it only when step 2 holds.
4. If anything is unclear, leave it and say why. Another session may be using it.
