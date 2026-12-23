# Push cadence (Vercel build-cost + GitHub Actions discipline)

Single contract for **when agents run `git push`**. Referenced by **`CLAUDE.md`**, **`~/skills/_shared/git-shipping-hygiene.md`**, **`~/skills/_shared/pr-reconcile.md`**, **`/implement`**, **`/push`**, and **`~/skills/agents/pr-agent.md`**.

**Squash WIP before push** (how to batch commits) stays in **git-shipping-hygiene.md** §4a. This doc covers **whether to push at all**.

---

## Billing model

| Action | Vercel cost | GitHub Actions cost |
|--------|-------------|---------------------|
| `npm run build` (local) | None | None |
| `git commit` (local) | None | None |
| `git push` to `feat/*` / `fix/*` / `chore/*` | May trigger **preview** build on the touched app(s) | May trigger **PR workflows** (path-filtered; superseded runs cancel) |
| Merge to `main` (squash) | **Production** build per project | **`supabase-migrations-push`** only when migrations change — not full test matrix |

Local build is the quality gate. **Push is the billing event** for previews and for Actions PR runs.

`apps/app/vercel.json` and `apps/www/vercel.json` **`ignoreCommand`** skips a project when the commit did not touch that app's paths. **`git.deploymentEnabled`** can disable previews for named branch families (e.g. harness `chore/*`). Do not open extra PRs just to skip the other app — ship normally.

---

## Always (after substantive code changes)

1. Run **`npm run build`** from repo root; fix until clean.
2. On **`/implement`** closeout, also run the profile's unit-test command (default **`npm test`**) (orchestrated by **build-test-agent**).
3. **`git commit`** on the feature branch with **named paths only** — never **`git add -A`**.

Commits do **not** require a push in the same turn.

---

## Push only when at least one trigger applies

**`/implement` closeout no longer auto-pushes or auto-opens a PR.** The loop ends at a **local commit**; the agent then **suggests** the next step (push → open PR → review) for the user to run — via **`/push`**, or `git push` + `gh pr create` + `/review`. Auto-push happens only on the **explicit** triggers below (all of which require the user to have asked, or a PR to already exist).

| Trigger | When |
|---------|------|
| **`user_push`** | User runs **`/push`** or explicitly asks to **ship**, **push**, **open/update PR**, or **deploy preview**. |
| **`main_write`** | User explicitly authorises a **direct-to-`main` merge or commit** ("merge to main", "land it on main", "put it on main"). Pushing `main` to `origin` is the **completion** of that instruction — sync it this turn; never leave local `main` silently ahead of `origin/main` (**git-shipping-hygiene.md §8e**). |
| **`merge_readiness`** | Open PR branch must include merged **`origin/main`** and remote needs the merge commit. |
| **`migrations`** | Pending **`supabase/migrations/`** must reach the linked project before CI; use **`/push`** ( **`supabase db push`** + PR reconcile). |
| **`pr_refresh`** | Open PR exists; at most **one** refresh push before merge (after local squash/amend), not per agent message. |

**Targets per feature PR:** ≤**2 pushes** (open + optional pre-merge refresh). ≤**2–3 logical commits** before first push.

---

## Default: do not push

- **`/implement` closeout (default)** — the loop ends with a **local commit**; pr-agent does **not** push or open a PR. It reports the branch + the suggested next step (push → open PR → review). See the push gate suggestion template below.
- Ad-hoc turn ended with green build only (no milestone) — commit locally; suggest push+PR when it's a milestone.
- User asked **commit only** / **local only** / **no push**.
- Mid-plan slice with more local work expected — commit locally; push at slice milestone.
- **Light tasks** (Light Task Rule — **`CLAUDE.md`** / `workflow-qa-chain.md`): grep, explain, single build — no commit/push unless asked.
- Dirty tree or **mixed unrelated features** — **git-shipping-hygiene.md** §10.
- **self-heal-agent** or **build-test-agent** mid-loop — no push; commits stay local until the user ships.
- On **`main`** without explicit user direction to write/push **`main`**. **But** once the user *does* authorise a direct-to-main merge/commit (trigger **`main_write`** above), pushing `main` to keep it level with `origin/main` is **required** — do **not** treat "local `main` ahead of origin" as an acceptable end state (**git-shipping-hygiene.md §8e**).

---

## Push gate (agents — before `git push`)

Before **`git push`**, **`gh pr create`**, or PR reconcile Step 5:

1. Name the **`push_trigger`** from the table above (or **`skipped`**).
2. If **`skipped`** (this includes the default **`/implement`** closeout), stop — do **not** push or open a PR. Report the branch, the unpushed commits, and the **suggested next step** to the user:

   > **Next: push, open PR, and review it**
   > - `git push -u origin <branch>`
   > - `gh pr create --base main --title "…" --body "…"`  (or run **`/push`**)
   > - `/review` (or `/code-review`) the PR before merge

3. If pushing, run **git-shipping-hygiene.md** §4a squash check and §10 dirty-tree check.

**pr-agent** commits and, on the default closeout, **suggests** the next step above; it pushes/opens a PR only on an explicit trigger. Parent agents must not push except via explicit **`/push`** (or a documented trigger above).

---

## Preview deploys

Keep preview deployments on for product branches; optionally skip them for `chore/*` with
`deploymentEnabled: false` in `vercel.json`.

---

## Related

| Doc | Role |
|-----|------|
| **git-shipping-hygiene.md** | Squash WIP §4a, dirty tree §10, merge, post-merge |
| **pr-reconcile.md** | Step 4b push gate; PR create/update |
| **push/SKILL.md** | User-invoked **`/push`** + Supabase |
