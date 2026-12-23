---
name: validate
description: "Adversarial QA pass on the latest changes: build, regression hunt, blast-radius, the active project profile's compliance checks, migration sync, red-team report. Use when the user runs /validate, asks to QA the current diff, or a Vstack review round needs an adversarial pass (L3 layer; cross-model consensus for T2)."
---

# Validate (red team QA)

## Goal

Break-test the code that was just written and surface production risks, regressions, and rule violations. When validation closes a shipped slice, **`/update-state`** (both hosts) follows **`~/skills/_shared/project-state.md`**. **Do not `git push`** unless the user explicitly asks to ship after validate — use **`/push`** or **`/implement`** closeout per **`~/skills/_shared/push-cadence.md`**.

**Vstack role:** `/validate` is the adversarial L3 review layer of the tier gate. When it runs as a gating round, the validating model must differ from the producing model (read `~/skills/_shared/models.md` fresh); **T2 (money math, migrations, auth/tenant) needs ≥2 independent adversarial rounds on two different models with cross-model consensus** — a single `/validate` pass never clears T2 on its own. Post the round's verdict as a PR comment naming the model.

## Instructions

When the user asks for `/validate`:

1. **Build check (always first — blocking)**
   - Run `npm run build` and capture any TypeScript/lint/build failures.
   - If build fails, report failures first (concise) and stop — a broken build makes the rest of the analysis unreliable. Propose fixes and wait for `/self-heal` before continuing.
   - If the active project profile's **`compliance_checks`** wire a guard into the build (e.g. a build-time script), treat any failure there as blocking (see step 4 below).

2. **Frontend / browser pass (when needed)**
   - If the work touches UI, routing, auth-gated flows, or behaviour that static code review cannot prove (layout, interactions, redirects), treat this as a **`/browse`** task: read `~/skills/browse/SKILL.md` (self-contained headless-browser QA skill) and follow that playbook for dogfooding / headless QA.
   - When you specifically need the **agent-browser** CLI (`npx agent-browser` / `agent-browser`), use **`/agent-browser`** — `~/skills/agent-browser/SKILL.md`.
   - Do **not** guess credentials or bypass auth; use test accounts, documented env URLs, or ask the user. Summarise any browser findings in the red-team report.

3. **Regression Hunt & Blast Radius Analysis (generic — always runs)**
   - **Scope Audit:** Run `git diff` (or review the uncommitted working tree) and compare the exact changed files/lines against the previously approved `/plan` **and** its **`### Doc delta`**. If *any* file, function, or logic was modified that was NOT explicitly in the plan, flag it as a CRITICAL SCOPE CREEP violation. If the diff touches paths listed in Doc delta but those docs were not updated, flag as **DOC DELTA STALE**.
   - **Dependency Tracing (Blast Radius):** For every function, component, or shared utility that was modified, you MUST search the codebase to find where else it is imported/used.
     - Silently read the top 1-3 files that import the changed code.
     - Verify that the modified logic/return types do not break the assumptions of those untouched parent files.
   - **File-Level Checks (generic):** For each changed file, look for common regressions:
     - Missing error handling, swallowed errors, and broken return-type / API contracts.
     - UI/layout regressions (outer scroll, broken layout) — see the scoped UI/token/layout law in step 6.
   - **Project-specific regression checks:** any domain regression rules (e.g. marketing/www layout invariants, segment/positioning copy, legacy-mapping reintroduction, bespoke-pane lifecycle rules) come from the active project profile's **`compliance_checks`** and **`doc_paths`** — run them in step 4 rather than hardcoding them here.

4. **Project compliance checks (run the active project profile's `compliance_checks`)**
   - Resolve the active project profile (**`<cwd>/.claude/project-profile.md`** else **`~/skills/_shared/project-profile.default.md`**; schema **`~/skills/_shared/project-profile.md`**).
   - Run every step the profile lists under **`compliance_checks`** (command + what it asserts) and any project regression rules referenced from step 3. Each check is **mandatory when its trigger is in the diff**; a failed compliance check is treated as **blocking** unless the profile says otherwise.
   - If the profile defines **no** `compliance_checks` (the generic default), there is nothing to run here — the generic build / regression-hunt / blast-radius passes above and the migration-sync pass below still apply.
   - Fold any findings into the **numbered red-team report** under compliance risks.
   - *(Example: the example-monorepo profile's checks — outbound regulator-header audit, migration collision/sync guards, example-monorepo doc cross-checks — live in **`~/skills/_shared/project-profile.example-monorepo.md`**; a repo that copies that profile runs exactly those checks here.)*

5. **Migration remote sync (when the profile defines migrations)**
   - **Trigger:** Run when the scoped diff includes **any** new or modified file under the profile's **`migration_paths`** (e.g. `supabase/migrations/`, `prisma/migrations/`, `drizzle/`), or when code review shows new runtime dependencies on DB objects from those migrations (e.g. middleware/API calling a new RPC). If the profile defines no migrations, mark **SKIPPED**.
   - Follow **`~/skills/_shared/migration-remote-sync.md`** (do not print credentials). List any pending/`PENDING_VERSION` lines in the red-team report under **Migration sync** — often **blocking** (e.g. middleware RPC 404).

6. **Global rule audit**
   - Before working, read the docs-router in `~/skills/_shared/plan-grounding.md` (§docs alignment) to load the active project profile's **`doc_paths`** (architecture/product/spec docs). Cross-check the diff against them and flag violations of documented invariants for the areas the diff touches (filing/domain rules, DB/tenant map, terminology, UI/UX guidelines, etc. — whichever the profile's docs define).
   - **Scoped UI/token/theme/layout law:** `~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md` — use when triaging UI regressions so token vs layout vs www/product boundaries stay aligned with the router.
   - Explicitly call out the generic UI/structural regressions:
     - Fixed-canvas violations (outer scroll, missing `min-h-0`, overflow leaks).
     - Persisting mutable derived state.
     - Use of bespoke layouts/modals instead of approved primitives.
     - Hardcoded colours instead of the project's UI-token module.
   - Flag terminology / domain-invariant drift when the profile's `doc_paths` define such rules and the diff changes docs or user-visible copy.

7. **Red team report + self-heal closeout**
   - End with the red-team report + self-heal closeout per **`~/skills/_shared/red-team-closeout.md`** (numbered, severity-ordered, `file:line` + fix; `### REGRESSION!`; permission-to-self-heal with the in-loop pre-grant rule). Keep the build / compliance / migration-sync sections above inline in the output template below.


## Output template

### Build result
- **Status**: PASS/FAIL
- **Notes**: <key errors or confirmations>

### Browser pass (if run)
- **Status**: SKIPPED / RUN
- **Notes**: <URLs tested, agent-browser observations, screenshots path if any>

### Compliance checks (profile-defined)
- **Status**: PASS / FAIL / N/A (N/A when the active profile defines no `compliance_checks`)
- **Notes**: <each `compliance_checks` step run + result; any project regression rules from step 3>

### Migration sync (if migrations in scope)
- **Status**: PASS / PENDING ON REMOTE / SKIPPED (SKIPPED when the profile defines no migrations)
- **Notes**: <list any Local≠Remote gaps; or SKIPPED reason>

### Red team report + self-heal closeout
End with the red-team report + self-heal closeout per **`~/skills/_shared/red-team-closeout.md`**:
a numbered, severity-ordered list (`file:line` + fix), the **`### REGRESSION!`** section, and the
**`### Permission to self-heal`** closeout. When the report flags **PENDING ON REMOTE**, the self-heal
run also applies pending migrations on the linked remote via `~/skills/db/SKILL.md`, then re-runs `npm run build` and
`/validate`. Follow the in-loop pre-grant rule (proceed without asking when self-heal is pre-granted).

