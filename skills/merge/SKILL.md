---
name: merge
description: "THE Vstack landing convention — the ONLY path to `gh pr merge`. Lands a PR (feature branch or dev → main integration) once the tier gate is green: tier classify (T0/T1/T2) → cross-model review rounds → local gate on the final head SHA → gate-record PR comment → squash merge → post-merge sync + fleet reconcile. Runs /update-state on the PR branch BEFORE the merge so master-state/TODOS updates ride in the PR. Use when a PR is ready to land, the user runs /merge, or the orchestrator fires the landing step."
---

# Merge — the Vstack landing pipeline

**`/merge` is the single merge path.** Agents merge their own PRs through this skill once the tier gate is green — the operator is not the merge gate (Vstack law, 2026-12-21). `gh pr merge` reached any other way is a convention violation. Feature-PR mechanics still follow **`~/skills/_shared/git-shipping-hygiene.md`** §5–§8 (**including §8d remote branch verify + purge**); `dev → main` integration (where the project profile defines an integration branch) follows the steps below. Both go through the **tier gate** first.

## Vstack tier gate — MANDATORY precondition

No merge until all four hold on the **current head SHA**:

1. **Tier classified** from the diff: `git diff --name-only $(git merge-base origin/main HEAD)...HEAD`. Highest matching tier wins; the repo's `.claude/project-profile.md` may extend the defaults:
   - **T2** — money math (the paths the project profile marks T2, e.g. `lib/billing/**`; connectors), `supabase/migrations/**`, auth/tenant.
   - **T1** — UI / non-money lib.
   - **T0** — docs / copy / tests only.
2. **Review rounds met** (cross-model — a reviewer NEVER runs on the producer's model; read `~/skills/_shared/models.md` fresh each time): T0 = 1 cross-model review; T1 = 1 adversarial round on a different model; **T2 = ≥2 adversarial rounds on two different models + cross-model consensus** (both reviewers independently PASS). When the table names the alt-voice, dispatch `second-voice-reviewer` with no `model` parameter. If a listed reviewer model is unavailable, substitute per models.md "A review slot never waits for one model"; Fable is never required. Any blocking finding → fix → the round restarts. Verdicts live as PR comments naming the model.
3. **Local gate green on the final tree**: `npm run gate` once built; interim equivalent = the policy lints + `next build` + `vitest run` (the build IS the typecheck — vitest does not typecheck). Pre-existing failures on `main` are listed in the gate record, never silently absorbed. No GitHub Actions, no paid checks — the gate runs locally.
4. **Gate record posted as a PR comment** (`gh pr comment`) BEFORE merging: declared tier, head SHA, gate output summary, review rounds + models. When the default branch was merged in after a full review, the same reviewers (or a replacement for one that shares the model of whoever resolved a conflict) may check only what was added since the SHA they passed, apart from what the default branch brought in: the conflict resolutions **and every other commit**. The record then names both SHAs. That comment is the audit trail.

**Refuse to merge** with a red gate, unmet review rounds, or a gate run on a stale SHA — say which precondition failed and stop. **T2 post-merge:** register verify-on-refresh before declaring done; rollback = ONE revert of the squash commit.

## Goal

1. Refresh **remote** state from **GitHub**.
2. Find the right **pull request(s)** or **direct merge path** for integrating **`dev`** into **`main`** (override branch names only if the user names others).
3. If **more than one** candidate PR exists, **stop and ask** which to merge—or **all**—before mutating remote history.
4. Complete merge steps (GitHub UI path preferred via **`gh`**) and **update the local repo** so the **local workspace / IDE** matches **`origin/main`**, then **`git merge main`** on **`dev`** and **`git push origin dev`** so the integration branch stays aligned with release.
5. **Automatically** run **`/update-state`** so **`master-state.md`** WIP/Decisions and **`TODOS.md`** track the release. **By default run it on the PR head branch *before* the merge** (step 2b) so the doc edits ride in the PR and land on **`main`** through it — **not** as a separate direct-to-`main` commit. Run it **after** the merge, on **`main`**, **only** when the user authorized a **direct-to-`main`** land with no PR (step 7).

## Preconditions

- **GitHub CLI**: Prefer **`gh`** authenticated (`gh auth status`). If `gh` is missing or not logged in, say so and either install/login steps or fall back to **git-only** local merge + push only when the user explicitly confirms (still requires **push** permission).
- **Repo root**: Run commands from the **git repository root** (for a monorepo, the repo root — not a sub-package/workspace directory).
- **Merge gate**: Remote merges happen only **through this skill** — invoked by the user, or **by the agent/orchestrator once the Vstack tier gate above is fully green** (that is the Vstack convention: agents merge, the gate decides). Feature-branch **ship to PR** (**`~/skills/_shared/pr-reconcile.md`**) is separate — do not conflate with **`/merge`**. Do not merge unrelated branches without confirmation.

## Default branch names

Read from the **active project profile** (`integration_branch` / `default_branch`; see `~/skills/_shared/project-profile.md`). The example-monorepo profile uses `dev` → `main`; the **default profile** (and repos like example-saas) has **no separate integration branch** — feature PRs land straight to `main`, so `/merge`'s `dev → main` release path does not apply there (use the feature-PR path in `git-shipping-hygiene.md` §5–§8 instead).

- **Integration branch**: the profile's `integration_branch` (example-monorepo example: `dev`)
- **Release branch**: the profile's `default_branch` (usually `main`)

If the remote uses different names (e.g. `develop`), use the user’s stated names or detect defaults: `gh repo view --json defaultBranchRef -q .defaultBranchRef.name` for the release branch; treat the profile's `integration_branch` as integration unless discovery shows it missing (then ask).

## Instructions

### 1) Fetch and summarise GitHub

Optional local context first (when the profile provides it — example-monorepo `session_scripts`): **`bash scripts/cursor-skills/git-session-context.sh`** (branch, working tree, recent commits); else `git status` + `git log --oneline -5`.

```bash
git fetch origin --prune
gh repo view --json nameWithOwner,defaultBranchRef
gh pr list --base main --state open --json number,title,headRefName,mergeable,reviewDecision,url
```

Narrow the list to PRs whose **`headRefName`** is the integration branch (**`dev`**) **or** that the user identifies as the “dev integration” PR. If the project uses a PR from a fork, **`headRefName`** may differ—include those rows if they are clearly the dev→main integration the user wants.

### 2) How many candidates?

| Count | Action |
|-------|--------|
| **0** open PRs from **`dev` → `main`** | Check **`git log origin/main..origin/dev --oneline`**. If empty, report **already merged / nothing to do**. If commits exist, ask: **open a PR and merge**, or **fast-forward merge locally** then **`git push origin main`** (only with explicit confirmation). Prefer **`gh pr create --base main --head dev --fill`** then **`gh pr merge`** so checks/branch rules apply on GitHub. |
| **1** | Proceed to **merge** (step 3). |
| **>1** | **Do not pick arbitrarily.** Use **AskQuestion** (or a numbered list in chat) listing **`#number`**, **title**, **head** branch, **URL**. Options: **one PR by number**, **all** (merge in sensible order: ask if order matters), or **cancel**. Wait for the user’s choice. |

### 2b) Pre-merge — reconcile state ON the PR branch (docs ship in the PR)

**Default (a PR is being merged).** *Before* **`gh pr merge`**, run **`/update-state`** on the **PR head branch** so its **`master-state.md`** / **`TODOS.md`** edits are committed **into the PR** and reach **`main`** *through* the squash — never as a separate direct-to-`main` commit afterward:

1. Be on the **PR head branch** — for a feature branch built in a **worktree**, run there (the parent stays on **`main`**, undisturbed — preferred). For **`dev → main`**, **`git checkout dev`** on the parent; you will return it to **`main`** in step 4a below before the post-merge habit.
2. **Read and follow** **`~/skills/update-state/SKILL.md`** end-to-end (now a first-class, model-invocable skill — you may invoke it via the Skill tool). The merge is imminent and part of this same operation, so it may **cite the PR that is about to land** as the ship event.
3. It stages **only** the changed doc files and commits **`docs: …`** — then **`git push`** the head branch so the update is included in the merge.
4. Proceed to step 3. The docs now land on **`main`** as part of the PR.
   - **4a. (`dev → main` only) return the parent to `main`** — if you ran `git checkout dev` on the parent in step 1, run **`git checkout main`** before step 4's post-merge habit (which fast-forwards the parent `main`); step 5 checks out **`dev`** again for the back-merge.

**Exception — explicit direct-to-`main`, no PR** (the count-0 local direct path below, or the user authorized **`/push to main`** / "merge directly to main"): **skip** this pre-merge step. That direct-to-`main` land is authorized, so **`/update-state`** runs **after** the merge on **`main`** in **step 7** instead.

### 3) Merge on GitHub (preferred)

For each selected PR:

```bash
gh pr view <number> --json mergeStateStatus,mergeable,statusCheckRollup,headRefName
git worktree list
gh pr merge <number> --squash --delete-branch
```

**Worktree preflight:** if **`headRefName`** is checked out in a worktree under the profile's `worktree_root` (**`.claude/worktrees/`** or an external **`~/<project>-worktrees/`**), you choose *when* to remove it, **not whether** — the worktree **must** be gone by closeout (step 4 invariant 2). Two timings: **(a) preferred** — run **`/worktree-cleanup <slug>`** *before* the merge when the PR is already mergeable (removing the checkout is what stops **`gh --delete-branch`** failing and orphaning **`origin/<branch>`**); or **(b)** merge first, then call **`/worktree-cleanup <slug>`** at closeout. If **`gh pr merge`** exits **non-zero** citing a local branch-delete failure but the PR shows **MERGED** on GitHub, the checkout is the cause: from the **parent** checkout (never from inside the dying worktree) run **`/worktree-cleanup <slug>`**, then complete the full **§8a–§8d** post-merge habit (step 4). Never leave the worktree behind just because the merge "already landed on GitHub."

- **`--squash`** is the Vstack default; the repo may disallow merge commits in its GitHub settings. This is the pairing with **`git-shipping-hygiene.md` §4a** WIP-squash policy: one PR → one production build on `main`. See **`git-shipping-hygiene.md` §5a**.
- Use **`--rebase`** only when the user explicitly asks. Plain **`--merge`** will be rejected by GitHub — do **not** attempt to re-enable `Allow merge commits` without owner approval.
- If merge **fails** (branch protection, failing checks, conflicts), print the **`gh`** error, link the PR, and stop—do not force bypass unless the user explicitly orders an admin override (not default).

If merging **without** a PR (user confirmed local path only — **parent checkout only**, already on **`main`**):

```bash
git pull --ff-only origin main
git merge origin/dev   # resolve conflicts if any; stop and report if conflicts
# run npm run build (or repo-required checks) if .cursorrules mandates before push
git push origin main
# then run step 5 (back-merge main into dev)
```

Prefer **`gh pr merge`** for **`dev` → `main`** so branch protection and CI apply. **Do not** check out feature branches on the parent.

### 4) MANDATORY — Post-merge habit (local workspace)

After **every** successful **`gh pr merge`** (or local-only merge to **`main`** in step 3), run the post-merge habit in **`~/skills/_shared/git-shipping-hygiene.md` §8a–§8d** + **§9a** before any other git work: **§8a** uncommitted-changes check (never silently abandon work), **§8b** sync **`main`** on the parent (`git pull --ff-only origin main`; §3a recovery if `--ff-only` fails), **§8c** delete the local feature branch (`git branch -D` — squash-merges aren't reachable from `main`; skip if checked out in a worktree, remove the worktree first), and **§8d** verify remote branch deletion + `--purge`. Then run the **§9c** branch audit and clean up any `[gone]` local branches.

**Two closeout invariants — MANDATORY, do not declare the merge done until both hold:**

1. **Local `main` is fast-forwarded to `origin/main`.** **§8b**'s `git pull --ff-only origin main` on the parent must leave the parent checkout at the **same short-SHA as `origin/main`** — never report merge complete with local **`main`** left **behind** origin. Verify with `git rev-parse --short HEAD` == `git rev-parse --short origin/main` (mirror of the §8e "never leave `main` ahead" rule — for `/merge` the hazard is `main` left *behind*).
2. **The worktree the PR was merged from is removed and verified gone (§9a).** If the merged branch (or the integration PR branch) was implemented in a worktree under the profile's `worktree_root` (**`.claude/worktrees/`** or an external **`~/<project>-worktrees/`**), you **must** call **`/worktree-cleanup <slug>`** from the **parent** checkout — that skill removes the worktree, force-deletes the merged branch, and runs `git worktree prune`. Then **verify**: `git worktree list` shows only the parent checkout (plus any *other, still-live* worktree) and `git branch --list <branch>` is empty. **Do not declare the merge done until this is verified.** (A stale worktree registration whose directory is already gone still blocks §8c's `git branch -D` — prune it, then delete the branch.)

`main` here is the parent checkout (**`.git`** is a directory) — parent stays on **`main`**, no **`git checkout <feature>`**.

Only after **§8a–§8d** + **§9a** (both invariants satisfied): proceed to step 4c (fleet reconcile), then step 5 (back-merge into **`dev`**) if this was a **`dev` → `main`** integration release.

### 4c) MANDATORY — Fleet reconcile (leave no junk behind)

Cleaning only *this* PR's worktree still lets abandoned worktrees, **`[gone]`** branches, and orphaned batons from past work pile up. After step 4's own-PR cleanup, run this bounded reconcile **from the parent checkout**. It **auto-removes only provably-safe items and lists everything else** — nothing ambiguous is deleted. Order matters: worktrees before branches (a live worktree registration blocks **`git branch -D`**).

1. **Worktrees.** **`git worktree list`**. For every worktree under the profile's `worktree_root` **except** the parent and the current checkout (**`git rev-parse --show-toplevel`**), call **`/worktree-cleanup <slug>`** (slug = path basename). That skill removes the safe ones (its *Merged / safe-to-remove* check now recognises squash-merges) and **self-refuses** the rest (uncommitted / open PR / unmerged / locked) — collect each refusal as `<path> — <reason>`. Then **`git worktree prune -v`**.
2. **Branches (§9c).** **`git fetch origin --prune && git branch -v`**. Auto-**`git branch -D`** every **`[gone]`** branch (remote already deleted) after the §8a clean check; **list, do not delete** `[ahead N]` / no-tracking / **`backup/*`** branches.
3. **Orphaned batons.** For each **`~/.claude/handoffs/notes-<slug>-<branch>.md`** whose `<branch>` no longer exists **locally or on the remote**, **`mv`** it to **`~/.claude/handoffs/consumed/`** (never **`rm`** — recoverable, per **`~/skills/_shared/handoff-inbox.md`**). This is branch-existence pruning, distinct from step 7a's **`[closes:]`**-key resolution.
4. **Report** one compact line in the Output template: `removed: N worktrees, M branches, K batons` and a `kept/flagged:` list with reasons.

**Safety:** the only deletes are **`/worktree-cleanup`** (fully guarded), **`[gone]`**-branch delete (remote already gone), and baton **`mv`** (recoverable). Dirty / unmerged / locked / open-PR items are always **listed, never touched**.

### 5) Sync integration branch — back-merge `main` into `dev`

After step 4 (**`main`** is current; step 4's **§8b** already ran `git fetch origin --prune`, so no re-fetch is needed here):

```bash
git checkout dev
git pull --ff-only origin dev
git merge main
git push origin dev
```

- If **`git merge main`** on **`dev`** has conflicts, **stop** and report; do not force-push.
- If merge reports **Already up to date**, skip **`git push`** unless the branch needs a tracking or empty push fix; note **dev already aligned** in the output.

If **`main`** was deleted locally or branch tracking is wrong: **`git branch -u origin/main main`** (and **`git branch -u origin/dev dev`** on **`dev`** if needed).

Tell the user to **Reload Window** only if they still see stale git state (rare after `pull`).

### 6) Post-merge checklist (repo policy)

- If the repo's rules require a **build** after substantive merges (example-monorepo: `.cursorrules`; example-saas: `CLAUDE.md` / CI): run **`npm run build`** from the repo root and fix failures before declaring done.
- Do **not** run **`git add -A`** or broad staging unless the user asked for follow-up commits.
- **Supabase**: merging **`dev` → `main`** does **not** automatically apply migrations; call out **`supabase db push`** / release process if the milestone includes schema—point to **`~/skills/push/SKILL.md`** when the user also needs DB publish.

### 7) MANDATORY — `/update-state` reconciled (verify pre-merge run, or run now on `main` if direct-to-`main`)

**`/update-state` is never optional after a successful integration** — but *where* it commits depends on the path:

**Default (PR path — `/update-state` already ran in step 2b):** its **`master-state.md`** / **`TODOS.md`** edits shipped **inside the merged PR**, so they are already on **`main`**. Do **NOT** commit them again on **`main`** — that would be an unauthorized direct-to-`main` commit. Instead **verify**: the merged PR contains the doc updates, and §3→§2 / TODOS reconciliation matches what landed. If step 2b was skipped or missed a doc **and** you are now on **`main`** without explicit direct-to-`main` authorization, open a short **`docs:`** PR rather than committing on **`main`**.

**Exception (explicit direct-to-`main`, no PR — step 2b was skipped):** run **`/update-state`** **now, on `main`**, in the **same agent turn**. The user authorized the direct-to-`main` land (`/push to main`, “merge directly to main”), so committing the **`docs: …`** change on **`main`** is permitted.

In either path, **`/update-state`** does the reconciliation (per **`~/skills/update-state/SKILL.md`** — read and follow it end-to-end): reconcile approved **`/plan`** **`### Doc delta`** entries against what shipped (PR numbers / commit summaries from steps 1–3); move closed items **`master-state.md` §3 (WIP)** → **§2 (What is Working)**; mark matching **`TODOS.md`** entries `— DONE (YYYY-MM-DD)` and migrate historical DONE blocks to **`TODOS-archive.md`** per **`~/skills/_shared/project-state.md`**; persist **explicit user decisions** under **`master-state.md` §4**; and if Doc delta lists **>3 regression doc paths**, delegate **`documentation-steward`** and verify.

- **Skip entirely** only when **`/merge`** itself was **blocked / cancelled** (PR not merged, branch protection rejected, conflicts unresolved) **or** the user explicitly said **”no update-state”** this turn. State clearly why it was skipped in the **Output template**.
- Include the **`/update-state`** **Output template** result as a nested block in this skill’s **Output template** (see below) so the user sees one combined merge + state-update summary.

This replaces the older convention of asking the user to run **`/update-state`** manually after **`/merge`**.

### 7a) Resolve carry-forward batons (exact key only)

After the merge lands (and only then — an abandoned/blocked PR resolves nothing), clear the session batons the merge actually closed, per **`~/skills/_shared/handoff-inbox.md`**:

1. Build the **close-set**: the merged **PR number(s)** from steps 1–3, plus every **`master-state §3→§2`** move and **`TODOS — DONE`** mark **`/update-state`** just made for this ship.
2. `grep` all `~/.claude/handoffs/notes-<slug>-*.md` for bullets whose **`[closes: <ref>]`** is in that close-set — **exact string match, never prose judgement**.
3. For each match: append it (with a `resolved: <ts> via #<PR>`) to `~/.claude/handoffs/consumed/notes-consumed-<slug>.log`, then remove it from its note file. **`mv`, never `rm`** — resolved bullets stay recoverable in `consumed/`.
4. **Leave every non-matching bullet untouched** — un-keyed `watch` notes, and notes for work this merge did not close, are **not** yours to delete here (that guards against clearing a peer's live baton). Prune `consumed/` per the shared spec's cap.

Report the count of resolved batons in the Output template.

## Output template

### GitHub state
- **Repo**: `owner/name`
- **Open `dev` → `main` PRs**: none / `#n` … / multiple (user chose: …)

### Merge result
- **PR / method**: …
- **Outcome**: merged / blocked (reason) / skipped

### Local sync (Post-merge habit)
- **`main`**: **`git pull --ff-only origin main`** at `<short-sha>` — **fast-forwarded to `origin/main`** (parent HEAD == `origin/main`) — **MUST NOT** skip or leave `main` behind origin
- **Worktree**: merged PR's worktree removed (`/worktree-cleanup <slug>`) + **`git worktree prune`** run, `git worktree list` shows only the parent checkout | none (PR not from a worktree) | skipped (reason) — **MUST NOT** leave the source worktree or a stale registration behind
- **Local branch**: deleted (`git branch -D …`) | skipped (worktree — path noted)
- **Remote branch**: deleted | purged (`git push origin --delete …`) | already absent — **MUST NOT** skip **§8d** (remote verify)
- **Fleet reconcile (step 4c)**: `removed: N worktrees, M branches, K batons`; `kept/flagged: <path> — <reason>` — **MUST** end with `git worktree list` showing only the parent (+ still-live worktrees), no `[gone]` local branches, and no baton file referencing a deleted branch
- **`dev`**: `git merge main` + `git push` at `<short-sha>` / already aligned / blocked (conflicts)
- **Workspace head**: on **`main`** (or explicitly returned to an active feature branch only when the user is mid-task — see **git-shipping-hygiene.md** §8)

### `/update-state`
- **Ran**: yes / skipped (`<reason>` — e.g. merge blocked, user said no update-state)
- **Where**: pre-merge on the **PR branch** (docs shipped in the PR — default) | post-merge on **`main`** (authorized direct-to-`main` land) — **MUST NOT** commit docs on **`main`** in the default PR path
- **Batons resolved**: `<n>` cleared on exact key (→ `consumed/`) / none matched — **MUST** only clear bullets whose `[closes:]` is in this merge's close-set (step 7a)
- **Nested output**: include the **`/update-state`** Output template here (Master state updated / TODOS / Regression docs / What’s next?), or `n/a` when skipped.

### Follow-ups
- CI / branch protection / conflicts: …
- Optional: Reload the IDE window if UI still stale

## Anti-patterns

- **Merging without the tier gate**: no gate-record PR comment, review rounds not met, gate run on a stale head SHA, or a reviewer sharing the producer's model. The gate record on the current SHA IS the required check — there is no server-side enforcement to catch you.
- Running `gh pr merge` outside this skill's pipeline (the `/merge` convention is the only merge path).
- Merging **all** open PRs into **`main`** without confirming they are **`dev`** integration PRs.
- Force-push to **`main`** without explicit user request.
- Silent **`git push`** when the user only asked to “check” GitHub.
- Finishing **`dev` → `main`** without **`git merge main`** + **`git push origin dev`** on **`dev`** (integration branch drifts behind release).
- Dumping multi-line git cleanup scripts for the user to paste (**git-shipping-hygiene.md** §1).
- Bare **`git pull`** on **`main`** without **`--ff-only`** when branches may have diverged.
- Finishing **`gh pr merge`** without **`git pull --ff-only origin main`** on the **parent** (leaves **`main`** stale).
- Declaring merge complete with local **`main`** left **behind** **`origin/main`** — **§8b** must fast-forward the parent so its HEAD equals `origin/main` (mirror of §8e's never-leave-`main`-ahead rule).
- Declaring merge complete while the **worktree the PR was merged from** still exists, or a **stale worktree registration** (directory already deleted) still shows in **`git worktree list`** — call **`/worktree-cleanup <slug>`** (it removes the worktree + branch + prunes), then verify (§9a); a stale registration also blocks **`git branch -D`**.
- Declaring merge complete while **any** mergeable/abandoned worktree, **`[gone]`** local branch, or orphaned baton remains under `worktree_root` — the **step 4c fleet reconcile** must have run (auto-removing only the provably-safe ones, listing the rest).
- Declaring merge complete without the **§8d** remote verify — leaves **`origin/feat/*`** refs on GitHub after squash merges.
- Assuming **`--delete-branch`** always removed the remote when **`gh`** exited non-zero or the branch was in a worktree.
- Finishing a successful **`dev` → `main`** merge without running **`/update-state`** (master-state and TODOS drift from shipped reality). Only skip when the merge itself was blocked or the user explicitly opted out.
- Committing **`/update-state`**'s doc changes **directly to `main`** in the **default PR flow** — that is an unauthorized direct-to-`main` commit. Run **`/update-state`** on the **PR branch before the merge** (step 2b) so the docs ride in the PR; only commit on **`main`** when the user authorized a direct-to-`main` land.
- Asking the user to “run **`/update-state`** next” instead of running it in the same turn (pre-merge on the branch, or post-merge on `main` for an authorized direct land).
