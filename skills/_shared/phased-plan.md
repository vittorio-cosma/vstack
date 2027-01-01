# Phased plans and the roadmap chart

For work in two or more phases, and for big work in a repo whose main checkout has a `plan` in
`.claude/roadmap.json` (a chart). On an existing chart:

- **Part of a planned phase:** name its slice in the PR title.
- **Not planned, but 3 or more PRs, or a parallel track with 4 or more tasks:** its own phase.
- **Anything else:** do nothing. PRs without a slice go to one Misc row; titles starting with `docs` stay off.

## In the plan

`roadmap-publish.py` reads exactly this form:

```markdown
## Phase 1: Short name
- 1.1 (T1). What the slice delivers. More detail if needed.
- 1.2 (T2). The next slice.

## Phase 2: Short name
- 2.1 (T1). ...
```

- One slice per PR, and each PR title names its slice and no other: `Add the import screen (slice 1.1)`.
- A repo has one roadmap file: the `plan` path, else `docs/plans/roadmap.md`. Continue its numbering; a
  reused number overwrites the older phase.
- List the roadmap file under "Doc delta", and the README and `.gitignore` if they change.

## After approval, before the first slice

1. In one docs-only PR titled `docs: ...`, add a `# <Project> roadmap` title and the phases to the roadmap
   file. Leave out review notes and anything private. Gitignore `/.claude/roadmap.json`.
2. No chart yet? Run this and put the README line it prints in the same PR:
   `ROADMAP_PLAN=docs/plans/roadmap.md bash ~/vstack/orchestrator/ccpm/references/scripts/roadmap-init.sh`
3. Land that PR, then publish; the script reads only the default branch:
   `python3 ~/vstack/orchestrator/ccpm/references/scripts/roadmap-publish.py publish`

Never hold up the work for the chart. If a step fails or has to wait, start the first slice and report it.
