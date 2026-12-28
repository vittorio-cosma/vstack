---
name: push
description: "Publish the current branch as a PR: migrations, docs, push, open PR, review. Use when the user runs /push or work is ready for a PR. Never merges, except `/push to main`, which lands through /merge."
argument-hint: "[to main]"
---

# Push

1. **Check it is one feature.** Read `git status` and `git diff origin/main...HEAD`. Unrelated
   changes go to separate branches and PRs; say how you split them. Work you did not write and
   cannot explain stays out: ask.
2. **Check the branch is yours.** If the remote branch or its PR has commits this session did not
   make, or the PR is already merged, start a new branch.
3. **Migrations**, only if the branch adds some: follow "Migrations" in
   `~/skills/_shared/git-shipping-hygiene.md`.
4. **Run `/update-state`** so the docs commit is part of the PR.
5. **Push and open the PR** (or update the open one). The body says what changed, why, and how it
   was checked. If main has moved and conflicts, see "Conflicts" in the same file.
6. **Run `/review`** on the PR this session just pushed, not on others.

Report the PR link, migration status, review verdict and what is still open. Then stop.

**`/push to main`** means the user wants it landed: do the steps above, then `/merge`.
