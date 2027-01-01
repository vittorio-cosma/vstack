---
name: study
description: "Explain how a part of the codebase works today, before planning a change. Use when the user runs /study or asks how a feature works. Read-only."
---

# Study

Needs a specific feature, bug or question.

1. Read the code involved end to end: entry points, components, server routes, libraries, tables.
   For a wide search, use an Explore subagent.
2. Trace both directions: what it depends on, and everything that uses it.
3. Compare with `master-state.md` and the docs that `.claude/project-profile.md` lists for this area.
   Where docs and code disagree, the code is what happens; report the gap.

Report:

- **Scope** in one line
- **Files** and why each matters
- **How it works today**, including the data flow
- **What a change would touch**, and existing patterns to reuse
- **Risks and debt**
- **Worth reading for `/plan`**: at most five
- **Questions**, only if the answer changes the plan: options, the difference in plain language, and
  your recommendation
