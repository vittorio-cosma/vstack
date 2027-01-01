# Git: the parts that need judgment

The guard hook and `vstack merge` enforce the mechanical rules and explain themselves when one is
broken. This file covers only what they cannot decide.

**When to push.** When the user asked, the PR needs main merged in, or migrations must ship.
`/implement` ends at a local commit. Batch follow-up fixes into one push; each push restarts CI and
makes recorded reviews stale.

**One feature per branch and PR.** If B needs A, stack the PRs, merge in order, and merge main into
the rest after each one. Squash work-in-progress commits before the first push, not once review
has started.

**Conflicts.** Merge main into the branch. Read both sides and the commits behind them; the result
must keep both intents. Never take one side wholesale on code you have not understood. Then run the
build and tests, because a clean merge can still be wrong. If the two intents contradict, ask.

**Other people's work.** Uncommitted changes, stashes, branches and worktrees you did not create
may belong to a parallel session. Commit to a branch rather than discard; ask before deleting. If
local main has diverged, look at the extra commits and put them on a branch before resetting.

**Run git yourself** instead of handing over commands. Leave `git config` alone. If a login is
missing, stop and give the one command that fixes it.

**Migrations.**
- Use the next unused number; check main and open PRs. Never rename or edit an applied migration.
- `supabase migration list` compares local and remote. Report PASS, PENDING ON REMOTE or SKIPPED
  (and why). Local success proves nothing about remote.
- `supabase db push` changes the shared database: only as part of a push or merge the user asked
  for. Read the SQL first, and stop if it drops or rewrites data. If the project releases
  migrations another way, use that.
