---
name: debug
description: "Find the root cause of a bug and return a fix list, without changing code. Use when the user runs /debug or asks why something fails. If they asked for the fix, use this to diagnose, then fix it."
---

# Debug

Change no files and write no data. Report whether an env var is present, never its value.

1. **Get evidence:** steps, expected and actual result, the error (stack trace, console, network,
   server log), and when it last worked. Reproduce it if you can; for UI use `/browse`. Ask only for
   the smallest missing piece.
2. **Narrow it down:** list one to three explanations and look for what would disprove each. `git log`
   and `git bisect` help when it used to work. For data bugs check the client's role, tenant scope and
   row level security before the query.
3. **Find the cause, not the symptom:** explain every part of the evidence, and look for the same
   mistake elsewhere.

Report:

- **Reproduced?** and the evidence
- **Root cause** in one to three sentences, with `file:line`
- **Fixes** in order: file, change, why, and the test or check that proves it
- **Confidence**, and if not high, the next thing to check
