---
name: review
description: "Review a PR, branch or the current diff and report verified findings. Use when the user runs /review, before landing a PR, or when a merge needs a review recorded."
argument-hint: "[PR number | branch | empty for the current diff]"
---

# Review

1. **Get the right diff.** `gh pr diff <n>`, or `git diff $(git merge-base origin/<base> HEAD)`.
   State target, base and file count. If it mixes unrelated work, say so first.
2. **Use a different model than the author's.** The commit trailer names the author. Launch a
   subagent with an explicit `model`, give it the diff and the intent, not your opinion. Reviewers
   do not edit. `vstack tier` prints the tier: T0 and T1 need one review, T2 needs two by different models.
   `~/skills/_shared/models.md` says which models, and how to start the second T2 reviewer.
3. **Look through the lenses the diff needs:**
   - Always: correctness, callers of what changed, error paths, missing tests, drift from the plan.
   - Auth, tenant data, migrations, secrets, AI input: a security pass. Who can read or write this,
     and what if the input is hostile?
   - Money: recompute an example by hand. Check sign, currency, rounding, period and double counting.
   - UI: open the page with `/browse`, desktop and mobile, and read the console.
   - Migrations: existing data, locks, rollback, and whether old code survives the new schema.
4. **Verify each finding** against the code before reporting it. Drop what you cannot support.
   Report severity (blocker, should fix, nice to have), `file:line`, what goes wrong and the fix.
   If nothing is wrong, say that; do not invent findings.
5. **Record it** when it is for a PR: `vstack review <pr> --by <reviewer's model id> --sha <commit
   reviewed> --verdict pass|fail --notes "<findings>"`. An open blocker is a fail.
6. **Fix** blockers if this session owns the branch, then have the fix reviewed again. On someone
   else's PR, only report.

Never merges.
