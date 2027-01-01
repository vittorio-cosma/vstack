---
name: implement
description: "Build an approved plan: code, build, tests, review, local commit. Use when the user runs /implement or approves a /plan. Does not push."
---

# Implement

1. **Need an approved plan.** It must exist (`.cursor/plans/`, the conversation or a named file),
   carry a PR strategy, and have the user's explicit approval. Otherwise stop: "run /plan first".
   A small fix the user asked for directly needs no plan and no /implement.
2. **Isolate.** Work on the plan's branch in its own worktree. If the current tree holds unrelated
   uncommitted changes, stop and ask what to do with them.
3. **Build the plan, slice by slice.** For a phased plan, first do "After approval" in
   `~/skills/_shared/phased-plan.md`. Each slice is one branch and one PR: `/push` and `/merge` it
   before the next if the user approved that, else base the next on it. Read the docs the plan names. If the code shows the plan is
   wrong, say so and get the change approved; do not quietly build something else. Its "Doc delta"
   is part of the work.
4. **Prove it.** Build and run the tests after each slice; add a test for each behaviour you add or
   fix. After three failed attempts at the same problem, stop and report what you tried.
5. **Review.** Run `/review` on the result with a model other than your own. Fix real findings.
   For UI, also look at the running page with `/browse`.
6. **Commit locally** with named files. If a subagent on another model wrote code, add a
   `Co-Authored-By:` line for that model too: reviews are checked against those lines.

Report what was built, what was checked and how, any departure from the plan, and suggest `/push`.
