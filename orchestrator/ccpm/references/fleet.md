# Fleet — plan and run several tasks in parallel

Use this when the work splits into two or more **tracks**: pieces that could each ship as their own PR
without waiting for the others. One track needs none of this; use `plan.md` and `execute.md`. A
one-line fix among the requests goes to a single worker, not a track.

## Layers

| Layer | Who | Does | Never does |
|---|---|---|---|
| 0 | Orchestrator (this session) | splits work into tracks, asks the user, checks tracks against each other, sets budgets, syncs GitHub, merges | track-level detail |
| 1 | `track-lead`, one per track | plans its epic, then runs its workers and reviewers up to a PR that is ready to merge | write product code, merge, talk to the user |
| 2 | Workers and reviewers, started by a lead | one task, or one review | start other workers |
| 3 | Helpers, started by a worker | read-only lookups | edit files |

Claude Code allows three layers below the main session, so this uses all of them. Two consequences:

- A lead starts workers and reviewers itself. It does not start `implement-agent` or `plan-agent`: those
  chains need more layers than are left.
- A lead does not start another lead. A track with more than 10 tasks comes back as a proposed split, and
  the orchestrator runs the parts as separate tracks.

## 1. Split into tracks

List the requested outcomes, then group them: work that edits the same files or needs the same new schema
or API is **one** track. Give each a kebab-case epic name. If a track needs another one landed first, note
it for `depends_on_epics`.

Read enough of the repo to write each brief. Then ask the user every open product question for **all**
tracks in one message. Leads cannot ask, and one question must not hold up the tracks it does not affect.

Tell the user the split in a few lines and carry on. Wait for approval only if they asked for a plan first.

## 2. Plan all tracks at once

Size the wave with `~/skills/_shared/usage-pacer.md`: run `python3 ~/skills/bin/usage-wakeup.py status` first. Then start one lead per track, **all in one message**
(at most 3 open tracks; queue the rest):

```yaml
Agent:
  description: "Plan track <epic>"
  subagent_type: "track-lead"      # its own pin applies; pass no model
  prompt: |
    PHASE: plan
    Epic: <epic>          Repo root: <absolute path>
    Outcome: <what must be true when this ships>
    Out of scope: <including what the other tracks own>
    Decisions already made: <the user's answers>
    Depends on epics: <names or none>
    Other tracks: <epic: one line each>
```

If `track-lead` is not in the agent list, the session started before it was installed: use
`general-purpose` with the lead's model and effort from `~/skills/_shared/models.md`, and tell it to follow
`~/skills/agents/track-lead.md`.

Leads write only inside `.claude/prds/<epic>.md` and `.claude/epics/<epic>/`, so they cannot collide.

## 3. Check the plans against each other

When every lead has returned `TRACK_PLANNED`, run from the project root:

```bash
python3 <skill_path>/references/scripts/fleet-plan.py --max-workers <N>
```

It prints launch waves and exits 1 on problems. Two tracks that touch the same file need one of these,
decided by you:

- move that work into one of the tracks;
- set `depends_on_epics: [<other>]` in the later epic, so it starts after the other lands;
- `--accept <path>` for a small shared file where both sides only add lines, such as `package.json` or a
  command registry. The track that lands second keeps both sides' additions. Never accept a migration or money-path file.

Send plan changes back to the lead that owns the files, then re-run until it exits 0. Also check what paths
cannot show: two tracks changing the same behaviour, or one using an API another is renaming. Give each
track with migrations its own timestamp prefix.

## 4. Build

You, not the leads, do the steps that touch shared state, one epic at a time: sync to GitHub (`sync.md`)
and create each worktree from an up-to-date default branch.

Then start the leads whose epics have no unlanded `depends_on_epics`, in one message, with the same
fields and:

```text
PHASE: build
Worktree: <absolute path>      Branch: epic/<epic>
Worker budget: <n>             Migration prefix: <prefix or none>
```

Budgets across open tracks add up to at most `<N>` from step 3. Reviewers count. When a track finishes,
hand its budget to the others or start a queued track.

Continue a lead you already have with `SendMessage` rather than starting a new one; it knows its plan.

## 5. Land one at a time

A lead returns `TRACK_READY` with a PR that has passed its tier's reviews and gate. Then:

1. Merge through `/merge`, one PR at a time, smallest or most depended-on first. In a repo where the user
   keeps merge authority, report the PR and stop.
2. After each merge, tell the other ready tracks to bring in the default branch and re-run their gate.
   A gate from before the merge no longer counts. If a code file had to be resolved by hand, that merge
   also gets a review.
3. Mark the epic `completed`, then start the tracks that were waiting for it.

A blocked track never stops the others. Answer its `ESCALATION` yourself if the plan or repo settles it;
otherwise ask the user while the rest carry on.

## Resume and report

State is in the files: epic and task `status`, `updates/`, and the PRs. After an interruption, run
`fleet-plan.py` to see what is left and start leads for unfinished tracks. A task marked in progress with no
live worker is reset to `open` once its worktree has been checked for work to keep.

Report one line per track: planned, building (x of y tasks), in review, ready, landed, or blocked and on what.
