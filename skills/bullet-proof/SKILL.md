---
name: bullet-proof
description: "Plan + adversarial red-team in one pass: draft checklist, stress-test it, refine it, stop for approval. Use when the user runs /bullet-proof or asks to harden a plan before coding."
---

# Bullet-proof (plan-time red team)

## Goal

Produce a **docs-grounded implementation checklist**, then **attack it** the way `/validate` attacks code—**before** implementation—so gaps, regressions-in-waiting, and rule violations are fixed in the plan itself.

## When to use

- User runs **`/bullet-proof`** or asks to harden, red-team, or stress-test a **plan** (not yet implemented code).
- User wants a single flow: **plan → critique → refined plan → approval** instead of separate `/plan` then manual review.

## Instructions

### Phase A — Draft plan (same grounding as `/plan`)

1. Read the repo's **global rules doc** (router + stack/security/UI laws) — e.g. **`CLAUDE.md`** / **`AGENTS.md`**, or the example-monorepo profile's **`.cursorrules`**.
2. Follow **`~/skills/_shared/plan-grounding.md`** for **`master-state`**, domain doc routing (the active profile's `doc_paths`), **Do not read** exclusions, and **Doc delta** output (same bar as **`/plan`**).
3. Emit **`### Doc delta`** per **`## Doc delta`** in **plan-grounding.md** in Phase A output (after **What I read**).
4. Draft an initial **step-by-step checklist**: specific, ordered, testable (including **`npm run build`** and any repo guard scripts the work should respect). Close each **main** slice per **`~/skills/_shared/workflow-qa-chain.md`**.

### Phase B — Red-team the plan (validate mindset, plan scope)

Treat the checklist as the artifact under test. Do **not** run a full `/validate` build/diff pass unless the user already has code in scope; focus on **what the plan would miss or break**.

**Steps 3–6 below name the example-monorepo profile's stack + domain (Clerk, a regulated tax API, `architecture.md`) as the worked example.** Substitute the **active project profile's** `auth_scope`, `domain_scopes`, `compliance_checks`, and architecture `doc_paths`; skip checks for domains the profile doesn't define (e.g. example-saas has no tax domain — its equivalents are the tenant-wall/RLS lanes, the import-fence, and the design-token gate). The generic checks (scope, blast radius, verification gaps, doc-delta coverage) apply everywhere.

1. **Scope and intent**
   - Does the plan match chat intent, **`master-state` §3** priorities, and any **`TODOS.md`** pointers cited in §3? Flag under/over-scoping (see **`~/skills/_shared/project-state.md`**).
   - Does it name **files/routes/tables** concretely enough to avoid guesswork later?

2. **Blast radius (planned changes)**
   - For each planned touch of **shared** modules (API helpers, org resolution, chart of accounts, contacts, panes/shell), list **who imports them** and whether the plan includes steps to **verify callers** are not broken (types, return shape, side effects).

3. **Stack and security (.cursorrules)**
   - Supabase client rules, Clerk auth pattern, **no secrets in client/components**, **`process.env` only server-side**.
   - UI: follow **`~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md`**; **tokens from `lib/ui-tokens.ts`** / `packages/ui-tokens`, layout law (fixed canvas, single bubble, `min-h-0`), forms policy (no `<form>` unless explicitly allowed elsewhere).
   - State: no forbidden global stores if the plan introduces state.

4. **Architecture and data**
   - Cross-check with the profile's architecture doc (example-monorepo example: **`architecture.md`** — Account / Person / Company, terminology §0).
   - If migrations, RPCs, retention, or tenant writes: **`db-tenant-map.md`** — **text vs uuid `organisation_id`**, new tables in map, deletion/ FK order if COA touched.

5. **Compliance (when the feature touches a regulated API or rule)**
   - Read **`docs/compliance/compliance-rules.md` §2** and ensure the plan includes steps for **required request headers**, **`callRegulatorApi` / `buildRegulatorHeaders`**, interactive push / lock, **Request pass-through** for public IP where applicable—not “call the API” without those constraints.
   - If only adjacent: still flag **risk if a later step could add raw `fetch` to the regulated API**.

6. **Regression patterns `/validate` hunts (plan-level)**
   - Plan should explicitly avoid or audit the regressions the profile's docs name (for example misuse of domain fields in resolvers, broken inheritance between entity types, outer scroll or layout breaks).
   - For UI/token/layout/theme risks, the plan should reference **`~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md`** so implementers open the right guideline sections and token sources.
   - If UI/auth flows need proof: plan should include **`/browse`** (headless dogfooding) or **`/agent-browser`** when the agent-browser CLI is required, or user-verified steps where static review is insufficient.

7. **Verification gaps**
   - Every phase should end in **observable verification** (build, targeted grep, manual scenario, or browser pass). Flag plans that stop at “implement” with no check.

8. **Doc delta coverage**
   - Any page with a normative doc named by the profile: that doc must appear in Doc delta when its paths are in scope; flag plans that bring back a pattern the doc forbids.
   - Marketing site layout / hero → **`apps/www/DESIGN.md`** in Doc delta when in scope.
   - Flag missing **Documentation hardening** main slice when Doc delta lists any doc file.
   - Regression plans: flag missing **`master-state.md`** §4 entry with introducing commit + fix intent.

Produce a **numbered red-team report** on **the plan only** (brutal, direct). Do not praise the plan.

### Phase C — Refine

1. **Merge findings** into a **revised checklist**: add steps, reorder dependencies, split risky steps, add explicit verification and doc references.
2. Add a short **“What changed after red-team”** subsection (bullets): what was added, deferred, or narrowed.
3. **Approval gate**: ask for **`approve`** (or **go ahead**) to run **`/implement`**; offer to adjust if the user disagrees with a red-team call.

**Do not write or modify application code** during `/bullet-proof` unless the user explicitly asks for code in the same turn.

## Output template

### What I read
- `.cursorrules`
- `docs/architecture/master-state.md`
- <other relevant docs actually opened>

### Doc delta
- `<path>` — <one-line invariant or correction>

### Constraints to obey (from docs)
- <3–6 bullets>

### Draft checklist (v1)
- step
- step

### Plan red-team report
1. <issue or gap in the plan>
2. <issue>
3. <issue>
...

### Refined checklist (v2)
- step
- step

### What changed after red-team
- <bullet>
- <bullet>

### Approval gate
Reply **approve** (or **go ahead**) and I’ll implement via **`/implement`**. To change the plan, say what to adjust.

## Relationship to other skills

- **`/plan`**: planning only, no adversarial pass—use when speed matters and review is separate.
- **`/bullet-proof`**: plan + adversarial refinement in one flow.
- **`/validate`**: run **after** implementation on real diffs and build output.
