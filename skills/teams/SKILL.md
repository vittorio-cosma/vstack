---
name: teams
description: "Run a task as an agent team whose members message each other."
argument-hint: "[task]"
disable-model-invocation: true
---

# Teams

Use a team only when members must talk to each other while working, for example rival theories of a
bug or an API and its client built together. For independent work, plain subagents are cheaper; for
separate features, use worktrees.

1. Check that `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` is set. If not, say so and offer subagents.
2. Start from a clean tree. Propose the team before spawning: about three members, each with one
   goal, the files only they may edit, and what "finished" means. No file has two owners. Wait for
   the user's OK, since a team uses several times the tokens.
3. Brief each member fully; they do not see this conversation. A reviewer never runs on the model
   whose work it reviews.
4. The lead integrates, runs the build and tests, resolves disagreements from evidence, and shuts
   the team down. Members do not push or merge.
