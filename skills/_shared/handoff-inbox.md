# Handoff carry-forward notes ("the baton") — contract

A **baton** is a tiny session-to-session note: "the next concrete action for whoever picks this repo up," plus transient watch-outs. It is written by **`/update-state`**, read by **`/sync`**, and resolved (cleared) by **`/merge`** on an exact key — or by **`/sync`** on the user's confirm. It is **not** a backlog and **not** durable WIP (those live in `master-state §3` / `TODOS.md` — see **`~/skills/_shared/project-state.md`**). A note **points** at those; it never duplicates them.

This is the accrual-safe successor to the single `latest-<slug>.md` handoff. That full snapshot (**`/handoff`**) still exists and is unchanged (retire-on-read); batons are a **separate, additive channel** with a different lifecycle (persist-until-resolved).

## Why per-branch files (the concurrency guarantee)

Several agents run at once, often in separate worktrees of one repo — and the handoff slug is the **de-worktree'd main-repo basename**, so they share one namespace. A single mutable file cannot take concurrent *append + selective-delete* (read-modify-write → lost updates). So each **origin branch** owns its **own append-only file**:

```
~/.claude/handoffs/
  notes-<slug>-<branch>.md     # baton file — appended ONLY by that branch's agent (single writer → no clobber)
  latest-<slug>.md             # /handoff full snapshot — retire-on-read (UNCHANGED)
  handoff-<slug>-<ts>.md       # snapshot archives, ~20 cap        (UNCHANGED)
  consumed/                    # resolved baton bullets + retired snapshots (audit trail, pruned)
```

- **Write side is lost-update-free by construction:** an agent only ever *appends* to *its own* branch's file. No two agents write the same file concurrently.
- **Resolution** (removing done bullets) is a read-modify-write, but it runs **only inside `/merge`** — a deliberate, serialized, one-PR-at-a-time operation — and only touches branch files that carry a matching exact key. Resolved bullets are **`mv`-appended to `consumed/`, never `rm`** (recoverable). The one narrow race (a peer appending to the exact same branch file during that branch's own merge) is rare and non-destructive given the `consumed/` copy; do not pretend it's impossible.

## Slug + branch resolution (identical to `/handoff` + `/sync`)

```bash
slug="$(basename "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)")" 2>/dev/null)"; [ -z "$slug" ] && slug="$(basename "$(pwd)")"
branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null)"; [ -z "$branch" ] && branch="detached"
bsafe="$(printf '%s' "$branch" | tr '/ ' '--')"          # filename-safe
notes="$HOME/.claude/handoffs/notes-$slug-$bsafe.md"
mkdir -p "$HOME/.claude/handoffs/consumed"
```

## Bullet format (one baton = one bullet, machine-parseable)

Append bullets to `notes-<slug>-<branch>.md` under a one-line header (create the header on first write):

```markdown
# Baton — <slug> · branch <branch>
<!-- Append-only by this branch. Next-actions + watch-outs only; durable work → master-state §3 / TODOS.md. -->

- <ISO8601> · P1 · [closes: state:value-first-engine] — Next: wire the retrieval read-path; see master-state §3.
- <ISO8601> · P2 · [closes: #57] — Follow-up: delete the temp shim once #57 lands.
- <ISO8601> · watch — Regression risk: note-status resolver shares the golden-guard path; verify callers.
```

- **`[closes: <ref>]`** (optional) is the **only** thing that ever triggers auto-resolution. `<ref>` is one of:
  - `#<PR>` — resolved when that PR merges.
  - `state:<slug>` — a `master-state §3` item; resolved when a merge closes it (§3→§2).
  - `todos:<slug>` — a `TODOS.md` item; resolved when a merge marks it `— DONE`.
- A bullet with **no `[closes:]`** key (e.g. `watch`) is **never** auto-resolved — `/sync` surfaces it until a human clears it.
- **Teeth (keep it a baton, not a backlog — AGENTS.md "one backlog"):** every bullet MUST either carry a `[closes:]` pointer **or** be typed `watch`. A bare "todo" with no pointer is rejected — file it in `TODOS.md` instead.

## `/update-state` — WRITE (append only)

As its final step (see `~/skills/update-state/SKILL.md`), for each genuine carry-forward item:

1. Resolve `notes` path (above). Create the header if the file is new.
2. **Append** one bullet per item — dated, `P1|P2|watch`, `[closes: <ref>]` when it maps to a §3/TODOS item or an expected PR, redacted (secrets/PII — same rule as `/handoff`), and **pointing** at the durable doc rather than restating it.
3. **Never** edit or delete another branch's file here. `/update-state` only ever **appends to its own branch file**. (Deletion is `/merge`'s job, on an exact key.)
4. Skip entirely on a no-op run (nothing shipped, nothing to carry forward).

## `/merge` — RESOLVE (exact key, at merge success)

After a PR lands (see `~/skills/merge/SKILL.md`, step 7), build the set of **just-closed refs**: the merged PR number(s), plus every `master-state §3→§2` move and `TODOS — DONE` mark `/update-state` made for this ship. Then:

1. `grep` all `~/.claude/handoffs/notes-<slug>-*.md` for bullets whose `[closes: <ref>]` is in that set — **exact string match only, never prose judgement**.
2. For each match: append the bullet (with a `resolved: <ts> via #<PR>` suffix) to `consumed/notes-consumed-<slug>.log`, then remove it from its note file.
3. Leave every non-matching bullet untouched — including un-keyed `watch` notes and notes for work this merge did not close.
4. Abandoned/closed-unmerged PRs resolve **nothing** (no ship → no close-set).
5. **Orphaned-branch prune (step 4c fleet reconcile).** Separate from the exact-key resolution above: after the reconcile deletes merged/`[gone]` branches, any whole baton file `notes-<slug>-<branch>.md` whose `<branch>` no longer exists **locally or on the remote** is `mv`-moved to `consumed/` (never `rm`). This clears batons stranded by a deleted branch, regardless of `[closes:]` keys — the branch they belonged to is gone, so their next-action context is dead. A file for a still-existing branch is never touched.

## `/sync` — READ (non-destructive)

In step 0 (see `~/skills/sync/SKILL.md`), after consuming+retiring the legacy `latest-<slug>.md` snapshot:

1. Read every `~/.claude/handoffs/notes-<slug>-*.md`. Present outstanding bullets in "Next actions," **grouped by origin branch**, sorted P1 → P2 → watch, then oldest-first.
2. **Do not retire or delete** baton files — they persist until `/merge` resolves them or the user clears one.
3. **Flag**, don't act: bullets that *look* done but carry no `[closes:]` key ("looks done — clear it? [y/N]"); conflicting bullets (same target, opposite status); stale bullets (older than ~14 days) and any branch file with **> ~8** outstanding bullets → prompt to **promote to `TODOS.md`/§3 or ack**.

## Growth / prune (both stores are bounded)

- `consumed/` and stale baton files get the **same age/count prune** the snapshot archives already have (keep the most recent, drop the rest):
  ```bash
  ls -t ~/.claude/handoffs/consumed/* 2>/dev/null | tail -n +51 | xargs rm -f 2>/dev/null
  ```
- A baton file with zero outstanding bullets may be removed (its history is in `consumed/`).

## Scope / limitations (be honest)

- **Local-only.** Batons live under `~/.claude` — orientation scratch, never committed, not synced across machines (parallel agents are local anyway). They survive reboot + worktree cleanup; they do **not** cross to a different machine.
- **At-least-once.** A crash between `/sync` (read) and resolution re-surfaces a bullet. Write bullets as desired end-states (idempotent), not raw one-shot actions — safer than the old overwrite model's silent at-most-once loss.
- **Resolution is exact-key or human-gated — never prose-guessed.** If a note isn't keyed and isn't confirmed by the user, it stays. Leaving a stale note is recoverable; silently dropping a real one is not.
