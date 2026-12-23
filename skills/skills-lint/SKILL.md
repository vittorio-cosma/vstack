---
name: skills-lint
description: "Lint the ~/skills harness for regressions — dangling includes, invalid AI-model pins, raw .cursor refs, expired date-markers, and duplicated blocks. Use before committing changes to ~/skills, when asked to check skills health. Read-only check."
---

# skills-lint — regression guard for the skill harness

Keeps the single-source consolidation from decaying back into copy-paste and dangling references.

## Run it

```bash
bash ~/skills/bin/skills-lint.sh              # report; exit 1 on hard failures
bash ~/skills/bin/skills-lint.sh --warn-as-error   # also fail on duplicate blocks
```

Run it before every commit; treat a hard failure as blocking. No hook is installed for you.

## What it checks

| Check | Severity | Meaning / fix |
|-------|----------|---------------|
| **Dangling includes** | HARD | A `~/skills/…​.md` reference points at a file that doesn't exist. Fix the path or restore the file. |
| **Model pins** | HARD | An agent's `model:` frontmatter isn't in the approved list. Approved IDs come from `~/skills/_shared/models.md` (the single place to update models); fix the pin or update that file. |
| **Raw `.cursor` refs** | HARD | A skill references `.cursor/skills` or `.cursor/agents` instead of the rewritten `~/skills/…`. Rewrite it. |
| **Expired markers** | HARD | A dead time-gated exception (`Actions pause`, `github-actions-pause`) lingers. Remove it. |
| **Duplicate blocks** | WARN | ≥6 substantive lines repeated across files — copy-paste creep. Move the block to a `_shared/*` doc and reference it (see `_shared/pr-reconcile.md:3`: "do not duplicate those algorithms here"). |

## The rule this enforces

Consumers **reference** shared contracts in `_shared/*`; they do not restate them. Model IDs and other moving pieces live in `_shared/models.md` so they can be updated without touching workflow logic. When you add a skill or edit a contract, run the lint.
