# Shared: per-slice QA chain

Referenced by **`/plan`**, **`/implement`**, **`/validate`**, **`/self-heal`**, **`/bullet-proof`**.

## Main slice close (after implementation)

**When `/implement` delegates to `implement-agent`:** the autonomous harness replaces the manual sequence below. Full chain: **`implement-agent`** (orchestrator) → **`plan-runner-agent`** (Phase 1, if needed) → **`plan-review-agent`** (Phase 2, if needed) → worktree + **`implement-code-agent`** (Phase 3 code) → **`build-test-agent`** → **`adversarial-validator`** → **`post-validate-triage`** → **`self-heal-agent`** (when triage ends **`Auto self-heal: RUN`**, max 3 build+test cycles; **`failure_mode`:** `build_test` | `triage_run`) → on triage **`SKIP`**: **`documentation-steward`** → **`npm run e2e`** (Playwright Step 6b) → optional one **`self-heal-agent`** (**`failure_mode`:** `e2e_run`, separate 1-cycle budget) + one verification **`npm run e2e`** → **`pr-agent`**, or **`report-agent`** on exhaustion (**`failure_phase`:** `build_test` | `triage_run` | `e2e_run`). E2E failure before **pr-agent** means no push. Agent contracts: **`~/skills/agents/implement-agent.md`**, **`~/skills/agents/implement-code-agent.md`**, **`~/skills/agents/build-test-agent.md`**, and related loop agents. Normative state machine: **`~/skills/_shared/workflow-harness.md`**. The manual steps below remain valid for ad-hoc **`/validate`**, **`/self-heal`**, or **`/bullet-proof`** outside **`/implement`**.

1. **`/adversarial-validator`** (or **`/validate`** for ad-hoc work)
2. **`/post-validate-triage`**
3. **`/self-heal`** — **same turn** when triage ends **`Auto self-heal: RUN`**; skip when **`SKIP`**
4. **`/update-state`** — when triage succeeds; **after** self-heal if **RUN** was applied; reconcile the approved plan **`### Doc delta`** (every path updated or explicit “no change”). Applies to **Cursor and Claude Code** per **`~/skills/_shared/project-state.md`**.

Merging on GitHub is **not** complete until **required** CI checks pass on the PR — **adversarial-validator** and **post-validate-triage** do not replace CI.

**`/validate`** → user permission or triage **RUN** → **`/self-heal`** → re-**`/validate`** — **only when the user asks** or regression risk is high (compliance, auth, migrations, UI). Otherwise ship the minimal fix without forcing the chain.

Do not treat “build passed + committed” as done when a plan mandated the full chain.

## Light tasks

Read-only or single-step work (explain a file, one grep, **`git status`**, a single build run): skip this document’s full sequence; optionally run **`/validate`** once if the **user** requests it.

## Light Task Rule (global — enforced)

**For simple tasks** ("check this file", "run build", "explain X", a single grep, `git status`, a config lookup): do **NOT** invoke multi-step workflows like `/plan`, `/validate`, `/update-state`, or any Phase 4 QA chain. Use direct tools, finish the task in-place, and ask if you are unsure.

The workflow harness (`/plan` → `/implement` → Phase 4) exists for complex, multi-file feature work — invoking it for a one-liner wastes tokens, breaks context, and slows delivery. When in doubt about task weight: **ask once**, then act.

| Task weight | Correct response |
|-------------|-----------------|
| Single command / lookup / explanation | Direct answer or tool call; no workflow |
| One file edit + build check | Edit inline; `npm run build` if asked; done |
| Multi-file feature with tests and PR | Full `/plan` → `/implement` harness |
| Unclear | Ask the user once before choosing a path |
