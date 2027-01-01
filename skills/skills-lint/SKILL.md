---
name: skills-lint
description: "Check the Vstack skills for broken links, bad model pins and duplicated text."
disable-model-invocation: true
---

# skills-lint — regression guard for the skill harness

Keeps the single-source consolidation from decaying back into copy-paste and dangling references.

## Run it

```bash
bash ~/skills/bin/skills-lint.sh              # report; exit 1 on hard failures
bash ~/skills/bin/skills-lint.sh --warn-as-error   # also fail on duplicate blocks
```

It runs before every commit in the Vstack repo (`githooks/pre-commit`).

## What it checks

| Check | Severity | Meaning / fix |
|-------|----------|---------------|
| **Dangling includes** | HARD | A `~/skills/…​.md` reference points at a file that doesn't exist. Fix the path or restore the file. |
| **Model pins** | HARD | An agent's `model:` frontmatter isn't in the approved list. Approved IDs come from `~/skills/_shared/models.md` (the single place to update models); fix the pin or update that file. |
| **Raw `.cursor` refs** | HARD | A skill references `.cursor/skills` or `.cursor/agents` instead of the rewritten `~/skills/…`. Rewrite it. |
| **Expired markers** | HARD | A dead time-gated exception (`Actions pause`, `github-actions-pause`) lingers. Remove it. |
| **Text budget** | HARD | A text grew. Make the rule a check, or cut other text. `node bin/text-budget.mjs --tighten` lowers budgets after a cut. |
| **Duplicate blocks** | WARN | ≥6 substantive lines repeated across files — copy-paste creep. Move the block to a `_shared/*` doc and reference it. |
