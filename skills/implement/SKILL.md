---
name: implement
description: "Phase 3 harness entrypoint: executes an approved plan (code + build + QA + local commit). Does NOT auto-push or auto-open a PR — closes out with a suggested next step (push → open PR → review). Requires an approved plan from /plan. Use when the user runs /implement or says 'go ahead' / 'approve' after /plan."
---

# Implement (Phase 3 — execute approved plan)

## Goal

Turn an approved `/plan` checklist into committed, tested, reviewed code on a local feature branch. All planning and reviews are done — this skill only executes. **It does not auto-push or auto-open a PR:** the loop ends at a local commit and closes out with a suggested next step (push → open PR → review) for the user to run (via `/push`, or `git push` + `gh pr create` + `/review`).

## Worktree bootstrap (mandatory first)

Run **before Preconditions** as the work-entry point for `/implement`.

**Do not run this bootstrap for `/plan`**, plan reviews, or **`/sync`** — planning and reviews stay on the parent checkout (read-only for product code); sync is read-only orientation only.

> **Repo-agnostic note:** the `scripts/cursor-skills/*.sh` commands below (`ensure-worktree.sh`, `agent-session.sh`, `verify-session-root.sh`) are the **example-monorepo profile's** `session_scripts`. **When the active profile lists none** (the default — e.g. example-saas), replace this whole section with Claude Code's **`EnterWorktree`** (or `git worktree add "<worktree_root>/<slug>" -b <branch> origin/<default_branch>`), then verify inline before commits (`git rev-parse --show-toplevel` is the worktree; `git branch --show-current` is not the default branch). The rest of the harness (Preconditions → Phase 3 → Phase 4) is identical. See `~/skills/_shared/git-shipping-hygiene.md` §0.

### Agent procedure (example-monorepo profile shown; substitute the profile's worktree method)

1. Collect a **feature description** for slug/branch inference:
   - Use the approved plan's feature title / `### PR strategy` branch name.
   - Or the user's implement request.
   - If on the **parent** and none of the above exists, ask **once**: "Short slug for this feature (e.g. `csv-export`)?" — nothing else.

2. Run from the **repository root** (parent or worktree):

```bash
bash scripts/cursor-skills/ensure-worktree.sh \
  --description "<feature description>" \
  [--slug <slug>] \
  [--branch <feat|fix|chore>/<slug>]
```

Add **`--open`** only when the user explicitly wants a **parallel IDE window** (same as `/worktree-new --open`).

3. Interpret exit code (check `$?` immediately after the script):

| Exit | Meaning | Agent action |
|------|---------|--------------|
| **0** | Already in a registered feature worktree under the profile's `worktree_root` (**`<worktree_root>/<slug>`**) **or** worktree created silently on parent | Continue **in this session**. Parse `WORKTREE_PATH` / the exported worktree-root var. Pass `working_directory` to implement subagents. Run the profile's session-root check (else verify inline per §0) before **commits** (in worktree or via subagent). |
| **2** | Started on **parent** with **`--open`**; `agent-session.sh … --open` ran | **HALT.** Tell the user the worktree path, that a new window opened, and they must **re-run the same command** there. **Do not** write product code or commit from the parent. |
| **1** | Bootstrap failed | Report stderr; do not proceed. |

4. Parse stdout: `WORKTREE_PATH`, `WORKTREE_BRANCH`, `export VSTACK_WORKTREE_ROOT=…`, `HANDOFF_PATH`.

5. After bootstrap exit **0** with `created_from_parent`, delegate to **`implement-agent`** with `WORKTREE_PATH` — do **not** tell the user to open a new window.

6. Before the first **commit** in the worktree (or in a subagent scoped to it), run **`bash scripts/cursor-skills/verify-session-root.sh`**.

Canonical launcher (humans or debugging only): `scripts/cursor-skills/agent-session.sh` — **`/implement`** must use **`ensure-worktree.sh`**, not ask you to run the launcher manually.

**If there is no approved plan in this session, halt immediately:**
> No approved plan found. Run **`/plan`** first to produce and review a checklist, then reply **approve** to execute it here.

---

## Preconditions

**Approved plan** = a plan file at `.cursor/plans/<slug>.plan.md` OR a checklist in the conversation that includes `### PR strategy` AND an explicit approval signal ("approve", "go ahead") from the user in this session.

If neither condition is met → **HALT** with the message above. Do not attempt to generate a plan inline.

---

## Phase 3 — Execute

**Phased plan** (has `## Phase` sections): before the first slice, follow "After approval" in **`~/skills/_shared/phased-plan.md`**. Skip only the steps already done: phases on the default branch, `plan` set in the main checkout's `.claude/roadmap.json`. Then run Phase 3 once per slice, in order: give `implement-agent` that slice only, and its own branch and PR title from `### PR strategy`. Open and land each slice's PR (**`/push`**, then **`/merge`**) before starting the next; if it may not be merged yet, start the next worktree from that slice's branch instead of the default branch.

Delegate to **`implement-agent`** (`~/skills/agents/implement-agent.md`) per **`~/skills/_shared/subagent-delegation.md`**.

**Prompt must include:**

1. **Scoped task:** Execute approved plan per `implement-agent.md`.
2. **Inputs:**
   - `approved_plan_checklist` — full plan text (verbatim) or absolute path to `.cursor/plans/<slug>.plan.md`
   - `branch_name` — from plan `### PR strategy`
   - `approval: yes` (already given by the user reaching this skill)
3. **Output shape:** `LOOP_COMPLETE` or `LOOP_HALTED`.
4. **Escalation rule:** per `subagent-delegation.md`.

**Read-only:** `false`.

### What implement-agent runs (for reference)

```
implement-agent (Phase 3 only):
  ├─ Dirty-tree preflight
  ├─ agent-session.sh / worktree-new Mode C → WORKTREE_PATH + §0 verify
  ├─ implement-code-agent (code + one-shot npm run build)
  └─ build-test-agent:
       ├─ npm run build + npm test (up to 4 runs, 3 self-heal cycles)
       ├─ adversarial-validator
       ├─ post-validate-triage
       ├─ self-heal-agent (if RUN)
       ├─ documentation-steward
       └─ pr-agent → local commit (no push/PR by default) → LOOP_COMPLETE (+ suggested next step: push → open PR → review)
```

---

## Phase 4 — Pipeline Tail (post-LOOP_COMPLETE, orchestrator-fired QA)

After `LOOP_COMPLETE`, read the plan's SCOPE_STATE (from `.cursor/plans/<slug>.plan.md` or the approved plan's scope fields) and queue tail steps per **`~/skills/_shared/workflow-harness.md` Phase 4**.

The `/plan` skill already classified scope. `/implement` reads that classification and lists the applicable QA steps. Decide which QA steps to run per `workflow-harness.md` Phase 4 (scaled to the merge tier and usage budget); do not ask first. Step 8 (`/update-state`) always runs.

---

## User gates (this skill owns)

| Gate | Trigger |
|------|---------|
| No approved plan | Halt immediately with "run /plan first" |
| Dirty tree with mixed features | Halt; instruct stash or split into separate branches |
| LOOP_HALTED from implement-agent | Surface report verbatim; do not retry automatically |
| Gated tail step (compliance sandbox, SEO audit) | Confirm before running |

---

## Output

Relay the terminal from `implement-agent` verbatim:

- `LOOP_COMPLETE` → show branch, the local commit(s), implementation summary, how-to-verify, then fire Phase 4 tail. By default there is **no push and no PR** (**push-cadence.md**) — close out with the suggested next step:

  > **Next: push, open PR, and review it**
  > - `git push -u origin <branch>`
  > - `gh pr create --base main --title "…" --body "…"`  (or run **`/push`**)
  > - `/review` (or `/code-review`) the PR before merge

- `LOOP_HALTED` → show full halt report; do not auto-retry.
- `ESCALATION` → resolve or ask the user once (synthesised question — not raw subagent dump).

---

## Related

| Doc / skill | Role |
|-------------|------|
| `/plan` | Phases 0–2 — produce and review the plan first |
| `~/skills/agents/implement-agent.md` | Phase 3 execute orchestrator |
| `~/skills/_shared/workflow-harness.md` | Full harness state machine + Phase 4 tail |
| `~/skills/_shared/subagent-delegation.md` | Parallel vs linear delegation rules |
| `~/skills/_shared/push-cadence.md` | When agents run `git push` |
