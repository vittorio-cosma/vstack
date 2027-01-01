---
name: merge
description: "Land a pull request on main. Use when the user runs /merge or a PR is ready to land. Direct `gh pr merge` is blocked; this is the way in."
argument-hint: "[PR number]"
---

# Merge

`vstack merge <pr>` does the mechanical work: tier, recorded reviews, gate, PR record, squash,
sync and cleanup. It refuses with the reason and the fix. Your part is the judgment below.

1. **Pick the PR.** Use the one the user named, or this branch's. If several could be meant, ask.
   Invoking /merge is the approval to land that PR, and only that one.
2. **Run `/update-state` on the PR branch and push it**, so the docs land with the code.
   After the reviews, only `master-state.md` and the TODOS files can change without a new one.
3. **Run `vstack merge <pr> --check`** and close what it lists.
   - Missing review: run `/review` on a model that did not write the code, then record it with
     `vstack review`. Never record a review that did not happen.
   - Blocking finding: fix it, then get a new review of the fix. Do not argue a finding away.
   - Conflict: read `~/skills/_shared/git-shipping-hygiene.md`, "Conflicts".
     Then the same reviewers check only what was added since the commit they passed, unless one runs
     on the model that resolved it, and you record that on the new commit.
   - Failed GitHub check: fix it. Use `--ignore-checks` only for a failure unrelated to this PR.
4. **Judge the risk.** The tier comes from file paths. If the change moves money, access or data in
   a way its paths do not show, raise it with `--tier T2`.
5. **Run `vstack merge <pr>`.** For T2, `--verify` says what you will check in production.
6. **Afterwards:** do the T2 check you promised. If production is wrong, revert the one squash
   commit first and debug second. If the PR had migrations, say whether they are applied to the
   remote database: merging does not do that.

Report the PR, the merge commit, the reviewers, anything left behind, and one suggested next step.

With no PR, landing straight on main is only for `.md` changes or an explicit order from the user.
