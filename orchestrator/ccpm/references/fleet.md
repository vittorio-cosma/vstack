# Fleet: plan and run several tasks in parallel

For work that splits into two or more **tracks**, each able to ship as its own PR without waiting for the
others. For one track use `plan.md` and `execute.md`; a one-line fix goes to a single worker.

| Who | Does | Never does |
|---|---|---|
| You, the orchestrator | split the work, ask the user, compare tracks, set budgets, sync GitHub, merge | track detail |
| `track-lead`, one per track | plan its epic, run workers and reviewers up to a ready PR | write code, merge, talk to the user |
| Workers and reviewers | one task or one review | start other workers |
| Helpers of a worker | read-only lookups | edit |

That is all the agent layers Claude Code allows.

## 1. Split into tracks

Work that edits the same files or needs the same new schema or API is **one** track. Give each a kebab-case
epic name, and `depends_on_epics` if another must land first. Read enough to write each brief, then ask the
user the open product questions for **all** tracks in one message; leads cannot ask. Tell the user the split
and carry on, unless they asked for a plan first.

## 2. Plan all tracks at once

Check the room with `~/skills/_shared/usage-pacer.md`. Start the leads **in one message**, at most 3 open
tracks; queue the rest:

```yaml
Agent:
  description: "Plan track <epic>"
  subagent_type: "track-lead"      # pass no model
  prompt: |
    PHASE: plan
    Epic: <epic>          Repo root: <absolute path>
    Outcome: <what must be true when this ships>
    Out of scope: <including what the other tracks own>
    Decisions already made: <the user's answers>
    Depends on epics: <names or none>
    Other tracks: <epic: one line each>
```

If `track-lead` is not in your agent list, use `general-purpose` with its model and effort from
`~/skills/_shared/models.md`, and tell it to follow `~/skills/agents/track-lead.md`.

## 3. Check the plans against each other

When every lead has returned `TRACK_PLANNED`, run from the project root, naming every epic under way:

```bash
python3 <skill_path>/references/scripts/fleet-plan.py --max-workers <N> <every new epic and every one still running>
```

It prints launch waves and exits 1 on problems. When two tracks touch the same file, move the work into one
track, make the later one depend on the other, or `--accept <path>` a small shared file where both only add
lines. Never accept a migration or money file. Send changes to the lead that owns them, and re-run until it
exits 0.

Also check what paths cannot show: two tracks changing the same behaviour, or one using an API another
renames. Give each track with migrations its own timestamp prefix.

## 4. Put the tracks on the roadmap

Only if the main checkout's `.claude/roadmap.json` has a `plan`; otherwise pass `Roadmap slice: none`. Do
this yourself: leads would pick the same numbers.

1. Numbers in the roadmap file on the default branch, or in an open PR that changes it, are taken. A track
   that is already a slice keeps its number. Tracks with fewer than 4 tasks get `none`.
2. Each other track gets the next free phase with one slice, in the format of
   `~/skills/_shared/phased-plan.md`. Record it as `roadmap_slice: 7.1` in its `epic.md`.
3. Add them in one docs-only PR, land it before any track starts, and publish as described there.

Once tracks are building, a new commit on the default branch makes each repeat its gate. So open later
roadmap changes as a PR at once, which reserves the numbers, and land it after the last track. For a dropped
track, remove its phase and never reuse its number. Never hold up the build for the chart.

## 5. Build

You do the steps that touch shared state, one epic at a time, once every epic in its `depends_on_epics` has
landed:

1. Sync it to GitHub (`sync.md`), without the `git worktree add` line of its step 5.
2. Create its worktree **locked**, because `/worktree-cleanup` takes a new worktree without commits for a
   finished one:

   ```bash
   git fetch origin
   git worktree add --lock --reason "fleet: <epic>" --no-track -b epic/<epic> \
     .claude/worktrees/epic-<epic> origin/<default>
   ```

Then start these leads in one message (continue an existing lead with `SendMessage`), with the same fields and:

```text
PHASE: build
Worktree: <absolute path>      Branch: epic/<epic>
Worker budget: <n>             Migration prefix: <prefix or none>
Roadmap slice: <7.1 or none>
```

Budgets, reviewers included, add up to at most `<N>` from step 3. When a track finishes, give its budget to
the others or start a queued one.

## 6. Land one at a time

1. Pick one `TRACK_READY` PR, smallest or most depended-on first. It must contain the current default branch:

   ```bash
   git fetch origin && git merge-base --is-ancestor origin/<default> origin/epic/<epic> && echo current
   ```

   If not, its gate no longer counts: tell its lead to bring in the default branch (step 6 of its build phase) and wait.
2. Check that no reviewer ran on the model that wrote the code it reviewed.
3. Unlock this worktree only (`git worktree unlock <path>`) and merge through `/merge`. If that does not
   happen, lock it again. Where only the user merges, leave it locked, report the PR and stop.
4. Mark the epic `completed`. Only you do this, after the merge: it releases the epics that wait for it.

A blocked track never stops the others. Answer its `ESCALATION` from the plan or repo, or ask the user.

After an interruption, `fleet-plan.py` shows what is left. Before resetting an in-progress task without a
worker to `open`, check its worktree for work to keep. Then start a lead again for each unfinished track. Report one line per track: planned, building (x of y
tasks), in review, ready, landed, or blocked and on what.
