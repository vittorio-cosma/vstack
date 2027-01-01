---
name: update-state
description: "Update master-state.md, TODOS and affected docs to match what the branch ships, and commit them on that branch. Use when the user runs /update-state; /push and /merge run it first."
---

# Update state

1. **Read the evidence:** the branch diff, the plan's "Doc delta", and what the user decided in this
   session. Record only shipped facts and decisions the user actually made. Do not record guesses.
2. **`master-state.md`** (repo root, else `docs/architecture/`): move finished work from "in
   progress" to "working", keep in-progress items to one line each, and date new decisions.
3. **`TODOS.md`:** mark finished items `— DONE (YYYY-MM-DD)` and move them to `TODOS-archive.md`.
   Add deferred work with enough context to start it cold. An item lives in one place, not two.
4. **Other docs:** update only those this change makes wrong. Say so for each "Doc delta" path you
   leave alone.
5. **Commit** just those files on the current branch (`docs: …`). On main, make a branch unless the
   user ordered a direct landing.
6. **Lessons:** if this work taught a rule, propose the type, lint, test or hook that would catch a
   breach. Write text only if none can, and say why.
7. **Leave a note for the next session** if something would otherwise be lost, in the format of
   `~/skills/_shared/handoff-inbox.md`.

Report what changed in one short list and suggest the next thing to work on.
