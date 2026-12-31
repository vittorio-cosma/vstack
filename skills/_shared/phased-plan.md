# Phased plans and the roadmap chart

Single source for **`/plan`** (writes the phases) and **`/implement`** (publishes them, once approved).

**Applies when** the work splits into two or more phases, each landing through its own PRs. In a repo that
already has a chart, it also applies to big work that is one phase; see the list below. Otherwise skip this file.

**Where work goes on an existing chart** (the main checkout's `.claude/roadmap.json` has a `plan`):

- **Part of a planned phase:** its slice there. Name the slice in the PR title.
- **Not in the plan, but big:** 3 or more PRs, or one parallel track with 4 or more tasks. It gets its own phase,
  with one slice per PR.
- **Anything else:** Misc. Do nothing: the script puts every PR that names no slice in one Misc row. Start the
  title of a docs-only PR with `docs`, which keeps it off the chart.

## In the plan (`/plan`)

Write each phase in this exact form. `roadmap-publish.py` reads it, so the chart needs no dates:

```markdown
## Phase 1: Short name
- 1.1 (T1). What the slice delivers. More detail if needed.
- 1.2 (T2). The next slice.

## Phase 2: Short name
- 2.1 (T1). ...
```

- One slice per PR. Under `### PR strategy`, give each PR's exact title, naming its slice and no other:
  `Add the import screen (slice 1.1)`.
- A repo has one roadmap file: the `plan` path in the main checkout's `.claude/roadmap.json`, else
  `docs/plans/roadmap.md`. If it already has phases, continue its numbering; a reused number would
  overwrite the older phase.
- Add the roadmap file to **`### Doc delta`**, and the README and `.gitignore` if they will change.

## After approval, before the first slice (`/implement`)

1. In one docs-only PR titled `docs: ...` (or commit, if the repo allows that on its default branch), add the phases to the
   roadmap file: a `# <Project> roadmap` title and the `## Phase` sections only. Leave review notes and
   anything private in the working plan. If `git check-ignore .claude/roadmap.json` finds nothing, ignore
   `/.claude/roadmap.json` too.
2. If the main checkout's `.claude/roadmap.json` has no `plan`, set up the chart. This prints a README
   line; put it in the same PR:
   ```bash
   ROADMAP_PLAN=docs/plans/roadmap.md bash ~/vstack/orchestrator/ccpm/references/scripts/roadmap-init.sh
   ```
3. Land that PR under the repo's own merge rules. The script reads only the default branch. Then publish:
   ```bash
   python3 ~/vstack/orchestrator/ccpm/references/scripts/roadmap-publish.py publish
   ```

From then on, two hooks refresh the chart when a PR is opened and before one is merged
(`~/vstack/orchestrator/ccpm/references/sync.md`).

**Never block the work on the chart.** If setup fails, or that PR may not
be merged yet, start the first slice anyway and report the step that is left.
