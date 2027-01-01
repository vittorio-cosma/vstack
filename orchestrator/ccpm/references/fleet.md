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

Size the wave with `~/skills/_shared/usage-pacer.md`: run `python3 ~/skills/bin/usage-wakeup.py status` first.
Then start one lead per track, **all in one message** (at most 3 open tracks; queue the rest):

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
python3 <skill_path>/references/scripts/fleet-plan.py --max-workers <N> <every new epic and every one still running>
```

Only the epics you name, and those they depend on, are compared, so leave none out that is under way.

It prints launch waves and exits 1 on problems. Two tracks that touch the same file need one of these,
decided by you:

- move that work into one of the tracks;
- set `depends_on_epics: [<other>]` in the later epic, so it starts after
  the other lands;
- `--accept <path>` for a small shared file where both sides only add lines, such as `package.json` or a
  command registry. The track that lands second keeps both sides' additions.
  Never accept a migration or money-path file.

Send plan changes back to the lead that owns the files, then re-run until it exits 0. Also check what paths
cannot show: two tracks changing the same behaviour, or one using an API another is renaming. Give each
track with migrations its own timestamp prefix.

## 4. Put the tracks on the roadmap

Only if the main checkout's `.claude/roadmap.json` has a `plan`; otherwise skip this step and pass
`Roadmap slice: none`. You do it, not the leads: they would pick the same numbers.

1. Read the roadmap file on the fetched default branch and in every open PR that changes it (`gh pr list
   --limit 200 --json number,title,files`). Numbers in either are taken. A track that is already a slice there keeps that number.
2. Of the other tracks, queued and waiting ones too, those with fewer than 4 tasks go to Misc: pass them
   `Roadmap slice: none` and the chart picks up their PRs by itself. For a track not planned yet, estimate the
   tasks from its brief and keep that choice. If no track is left, go straight to section 5.
3. Give each bigger track its own phase with one slice, because a track is one PR. Take
   the next free phase numbers, in launch order, in the format of `~/skills/_shared/phased-plan.md`:

   ```markdown
   ## Phase 7: Invoice import
   - 7.1 (T1). Users can import invoices from a CSV file.
   ```

   Record it as `roadmap_slice: 7.1` in the track's `epic.md` frontmatter, so a resumed run reuses it.

4. Add them all in **one** docs-only PR (or commit, if the repo allows that on its default branch), titled
   `docs: ...` without a slice. Land it under the repo's own merge rules before any track starts, then publish:

   ```bash
   python3 ~/vstack/orchestrator/ccpm/references/scripts/roadmap-publish.py publish
   ```

Never hold up the build for the chart. If the PR cannot be merged yet or publishing fails, keep the numbers,
start the tracks and report what is left.

Once tracks are building, any new commit on the default branch makes every open track repeat its gate (step 6).
So open later roadmap changes as a PR at once, which reserves the numbers, but land it only after the last
open track has landed, then publish as above. That covers a first roadmap PR that was delayed, a big track
added later (next free number, same way) and a dropped track (remove its phase, close its PR, never reuse its number).

## 5. Build

You, not the leads, do the steps that touch shared state, one epic at a time. For each epic that can start
now, meaning every epic in its `depends_on_epics` has landed:

1. Sync it to GitHub (`sync.md`), but in its step 5 leave out the `git worktree add` line: the next step
   here does that.
2. Create its worktree from the fetched default branch, **locked**. `/merge` cleans up other worktrees that have
   no commits yet, and a track that has just started looks like one of those. The lock prevents that.

   ```bash
   git fetch origin
   git worktree add --lock --reason "fleet: <epic>" --no-track -b epic/<epic> \
     .claude/worktrees/epic-<epic> origin/<default>
   ```

An epic that still waits for another gets its worktree only when that one has landed, or it would be built
without the code it needs. Then start the leads of these epics in one message, with the same fields and:

```text
PHASE: build
Worktree: <absolute path>      Branch: epic/<epic>
Worker budget: <n>             Migration prefix: <prefix or none>
Roadmap slice: <7.1 or none>
```

Budgets across open tracks add up to at most `<N>` from step 3. Reviewers count. When a track finishes,
hand its budget to the others or start a queued track.

Continue a lead you already have with `SendMessage` rather than starting a new one; it knows its plan.

## 6. Land one at a time

A lead returns `TRACK_READY` with a PR that has passed its tier's reviews and gate. Then:

1. Pick one PR, smallest or most depended-on first, and check that it contains the current default branch:

   ```bash
   git fetch origin && git merge-base --is-ancestor origin/<default> origin/epic/<epic> && echo current
   ```

   If it does not, another track landed after its gate ran, so that gate no longer counts. Tell its lead to
   bring in the default branch (build step 5) and wait for a new `TRACK_READY`. Do this for every PR, also one
   that became ready after the last merge.
2. Check in `TRACK_READY` that no reviewer ran on the model that produced the code it reviewed.
3. Unlock this worktree only (`git worktree unlock <path>`), then merge through `/merge`. If the merge does not
   happen, lock it again. In a repo where the user keeps merge authority, leave it locked, report the PR
   and stop.
4. Mark the epic `completed`. Only you do this, and only after the merge: it is what releases the epics that
   wait for it. Then start those.

A blocked track never stops the others. Answer its `ESCALATION` yourself if the plan or repo settles it;
otherwise ask the user while the rest carry on.

## Resume and report

State is in the files: epic and task `status`, `updates/`, and the PRs. After an interruption, run
`fleet-plan.py` to see what is left and start leads for unfinished tracks. A task marked in progress with no
live worker is reset to `open` once its worktree has been checked for work to keep.

Report one line per track: planned, building (x of y tasks), in review, ready, landed, or blocked and on what.
