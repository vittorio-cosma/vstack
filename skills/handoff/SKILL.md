---
name: handoff
description: "Save this conversation as a handoff document for the next session."
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

# Handoff

Write what a fresh agent needs to continue, aimed at the next session's purpose if the user gave one.

1. Save it to `~/.claude/handoffs/handoff-<slug>-<YYYYMMDD-HHMMSS>.md` (`slug` as in
   `~/skills/_shared/handoff-inbox.md`) and copy it to `latest-<slug>.md` there. Not in the repo, a
   worktree or a temp folder: those get cleaned up. Keep the newest 20 for this project.
2. Cover, in one to three pages:
   - the goal in the user's words, and what is out of scope
   - the single next action, then what is finished, in progress and blocked
   - decisions and why, including options rejected and approaches that failed
   - limits the user set
   - branch, PR, uncommitted work; what was tested and what was not
   - open questions
3. Point to plans, PRs and docs instead of copying them. Replace secrets and personal data with
   `[REDACTED]`.

Report the path and the first action. The next session picks it up with `/sync`.
