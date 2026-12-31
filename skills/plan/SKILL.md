---
name: plan
description: "Phase 0–2 harness entrypoint: scope classification, plan production, and scope-driven reviews. Stops at approval gate. Reviews default to parallel (/teams) when ≥3 reviewers apply, sequential when fewer; /plan /teams always forces parallel. Use when the user runs /plan or asks for a plan/checklist."
argument-hint: "[feature description]"
---

# Plan (Phases 0–2 — plan + scope-driven reviews)

> **Project-adaptive.** This skill is generic — every project-specific value (code paths → scope flags, domain scopes, domain reviewers, doc locations, migrations) comes from the **active project profile** (`<repo>/.claude/project-profile.md`, else `~/skills/_shared/project-profile.default.md`). Schema and field definitions: **`~/skills/_shared/project-profile.md`**. A project with a profile classifies and routes using its specifics; a project without one uses the generic default. All planning logic below stays the same either way.

## Goal

Classify what is being built, produce a docs-grounded implementation checklist, run only the reviewers that the scope warrants, then halt for user approval. `/implement` executes the approved plan.

**Default mode:** Phase 2 reviews default to **parallel** (agent teammates) when `reviewers_needed` has **3 or more** reviewers, and **sequential** when fewer. **Modifier:** adding `/teams` (i.e. `/plan /teams`) always forces parallel regardless of count; a bare `/plan` still lets the user request sequential explicitly. The reviewer roster is identical either way — only the execution mode changes.

---

## Phase 0 — Scope Classification

Before producing a plan, classify the task into a **SCOPE_STATE** block. Read the task description, any existing plan file, and `git status` if helpful.

Emit a `SCOPE_STATE` block per the canonical schema in **`~/skills/_shared/scope-state.md`** (single source — same schema `/review` emits). At plan time, populate `plan_source`, the scope booleans, `reviewers_needed`, and `teams_mode`; the diff-target fields (`target`, `merge_base`, `files_changed`, `lenses_selected`) are review-side and left `n/a` here. Set `teams_mode: yes` when the `/teams` modifier is present.

**Classify each scope flag using the active project profile** (`~/skills/_shared/project-profile.md`): map the touched files/keywords against the profile's **`code_paths`** to set the generic flags (`ui_scope`, `www_scope`, `api_only`, `auth_scope`, `ai_scope`, `migration_scope`, `docs_only`, …), and against the profile's **`domain_scopes`** to set any project-specific flags (e.g. an accountancy project may define `compliance_scope ← <globs/keywords>`). The generic scope-flag vocabulary is fixed by `~/skills/_shared/scope-state.md`; only *what maps to each flag* comes from the profile. A project without a profile falls back to the default's globs.

### Reviewer roster (derived from SCOPE_STATE)

Reviewer roster + trigger conditions + sequence: see `~/skills/_shared/reviewer-roster.md` (single source). This gives the **generic** reviewers; add any **`domain_reviewers`** supplied by the active project profile — a domain scope firing pulls in its mapped reviewer (for example, an accountancy profile may map `compliance_scope → /compliance-check`). Domain reviewers are profile-supplied, not hardcoded here.

Populate `reviewers_needed` from that roster (generic reviewers + triggered `domain_reviewers`), omitting any reviewer whose trigger is not met. `eng-reviewer` is always included; `seo-reviewer` is skipped when `/seo-geo-consultant` is not installed.

---

## Phase 0a — Pre-plan Context

**Trigger:** `www_scope: yes` OR `strategy_change: yes`

Run **`/digital-marketer-growth`** before drafting the plan. Captures growth lens — CRO, SEO, PLG, lifecycle, funnel, GTM — that should shape the plan's priorities and scope. Output is appended to the plan file as `## GROWTH CONTEXT` so plan-runner-agent incorporates it.

Autonomous. Skip when neither scope is set.

---

## Phase 1 — Plan Production

Delegate to **`plan-runner-agent`** (`~/skills/agents/plan-runner-agent.md`).

Follow **`~/skills/_shared/plan-grounding.md`** for doc routing and Doc delta output, loading the architecture/product/spec docs from the active project profile's **`doc_paths`** (default: README, `docs/**`, `ARCHITECTURE.md`). The plan must include:

- **`### What I read`** — only files actually opened
- **`### Doc delta`** — every doc path that must change; `None — behaviour already documented in <path>` if none
- **`### PR strategy`** — exact branch name + single-PR (or stacked PR series with merge order) + **`push_target:`** (typically **1–2** pushes per PR — **push-cadence.md**)
- **`### Constraints`** — 3–6 binding rules from docs
- **`### Step-by-step checklist`** — ordered, specific, testable; per-slice QA chain for high-risk slices per `~/skills/_shared/workflow-qa-chain.md`
- **`### Plain-language explanation`** — follows `/explain` style (process first, minimal jargon)

**Phased work** (two or more phases, each with its own PRs, or 3 or more PRs in a repo that already has a roadmap chart): write the phases in the format of **`~/skills/_shared/phased-plan.md`**, so the repo gets a roadmap chart. Smaller plans skip it.

Plan is written to `.cursor/plans/<slug>.plan.md`. Returns `PLAN_READY`.

**If docs_only: yes** — plan-runner-agent produces a lightweight checklist; skip Phases 2 reviews except `eng-reviewer`. Proceed directly to approval gate.

---

## Phase 1.5 — Plan Hardening

Runs after `PLAN_READY`, before Phase 2 reviews. Both steps are autonomous and run in **parallel** when both are triggered. They update the plan file — reviewers see the hardened version.

### `/design-shotgun`

**Trigger:** `ui_scope: yes` OR `www_scope: yes`

Generates 2–4 UI variants for the planned feature, appended as `## DESIGN VARIANTS` in the plan file. Phase 2 reviewers critique real options rather than abstract descriptions.

### `/bullet-proof`

**Trigger:** `ai_scope: yes` OR `auth_scope: yes` OR `migration_scope: yes` OR any profile `domain_scope` is set (e.g. an accountancy profile's `compliance_scope: yes`)

Adversarially stress-tests the draft checklist — finds missing error handling, ordering gaps, compliance omissions. Appends a `## BULLET-PROOF REPORT` and revises weak checklist items. Does not expand scope.

---

## Phase 2 — Reviews

### Default mode selection (by reviewer count)

Pick the execution mode from the size of `reviewers_needed`:

- **3 or more reviewers → default to parallel** (`/teams`) — spawn read-only teammates via the `### /plan /teams` path.
- **Fewer than 3 reviewers → default to sequential.**

The user always overrides: adding `/teams` forces parallel; on a bare `/plan` they can still request sequential explicitly. The reviewer roster is identical either way — only the execution mode changes.

**Tradeoff (parallel mode):** reviewers do NOT see each other's plan-file edits — they exchange findings via mailbox, so sequential mode's "compliance/security constraints feed the architect via the updated plan file" ordering is relaxed (constraints still travel, but as messages rather than plan-file edits the next reviewer reads).

### Sequential mode (default for <3 reviewers; or user-forced)

Delegate to **`plan-agent`** (`~/skills/agents/plan-agent.md`) with the `reviewers_needed` list from SCOPE_STATE.

`plan-agent` runs `plan-review-agent` once per reviewer **sequentially** (each review updates the plan file; the next review reads it). Reviewer sequence + rationale: see `~/skills/_shared/reviewer-roster.md` (single source).

Returns `REVIEW_COMPLETE`.

### Parallel mode (default for ≥3 reviewers; or `/plan /teams`)

Handled by the `/teams` skill per `~/skills/teams/SKILL.md` `### /plan /teams` combo.

The lead spawns one teammate per reviewer in `reviewers_needed`. Reviewers communicate via mailbox; they may challenge each other's findings before reporting to the lead. Lead synthesises into a unified `REVIEW_COMPLETE`. No worktrees needed (all reviewers are read-only).

---

## Approval Gate

After `REVIEW_COMPLETE`, halt and present:

```
PLAN_READY_FOR_APPROVAL
plan_path: .cursor/plans/<slug>.plan.md
reviewers_run: <comma-sep, in order>
roadmap: none | <roadmap file>
net_recommendation: proceed | hold | revise_scope
escalations_deferred:
- <item the user decides>
```

Then:
> Reply **approve** (or "go ahead") and run **`/implement`** to execute the plan.
> If you want changes, tell me what to adjust.

For a phased plan, also say what approval sets up: the phases go into the repo's roadmap file and, the first time, the repo gets a chart in its README.

**Do not write or modify any product code until the user approves.**

---

## SCOPE_STATE routing shortcuts

| SCOPE_STATE combination | Reviewer set | Estimated review time |
|-----------------------|-------------|----------------------|
| `docs_only: yes` | eng-reviewer only | ~2 min |
| `api_only: yes` | eng-reviewer | ~3 min |
| `migration_scope: yes` only | eng-reviewer | ~3 min |
| `ui_scope: yes` | eng + ceo + design | ~8 min (seq) / ~4 min (teams) |
| any profile `domain_scope: yes` | eng + that scope's `domain_reviewers` + security-pre (when triggered) — e.g. an accountancy profile's `compliance_scope: yes` → eng + compliance + security-pre | ~9 min (seq) / ~4 min (teams) |
| `www_scope: yes` | eng + ceo + design + seo(gated) | ~10 min (seq) / ~5 min (teams) |
| `ai_scope: yes` | eng + ceo + security-pre | ~8 min (seq) / ~4 min (teams) |
| `auth_scope: yes` | eng + security-pre | ~6 min (seq) / ~3 min (teams) |
| `dx_scope: yes` | eng + devex | ~5 min (seq) / ~3 min (teams) |
| Complex (www + ui + a domain scope) | All applicable | ~15 min (seq) / ~7 min (teams) |

---

## Constraints (always enforce)

- **Parent checkout:** planning runs on the parent checkout; worktree creation is deferred to **`/implement`**.
- **Sandbox Rule:** no product code written until user approval.
- **Single PR per plan:** `### PR strategy` must name one branch (or explicit stacked series) and **`push_target`**.
- **Push cadence:** Plans do not imply push-after-every-slice — see **push-cadence.md**.
- **Doc delta binding:** every listed path must be updated in `/implement` or noted "no change — reason".
- **Scope gate:** do not add reviewers not in `reviewers_needed`; do not skip `eng-reviewer`.
- **Domain/compliance reviewers first:** any profile `domain_reviewers` (and the generic compliance/security reviewers) run before `eng-reviewer` per the sequence in `~/skills/_shared/reviewer-roster.md`, so their constraints feed architecture (e.g. an accountancy profile's `compliance-reviewer` runs before `eng-reviewer`).
- **docs_only plans:** skip all plan reviews except eng; validator chain runs once at end, not per-slice.

---

## Related

| Doc / skill | Role |
|-------------|------|
| `~/skills/_shared/plan-grounding.md` | Doc router, Doc delta contract, shipping rules |
| `~/skills/_shared/phased-plan.md` | Phase format and roadmap chart for multi-phase plans |
| `~/skills/agents/plan-runner-agent.md` | Phase 1 — produces plan artifact |
| `~/skills/agents/plan-agent.md` | Phase 2 sequential orchestrator |
| `~/skills/teams/SKILL.md` | Phase 2 parallel orchestrator (`/plan /teams`) |
| `/digital-marketer-growth` | Phase 0a — growth context for www/strategy features |
| `/design-shotgun` | Phase 1.5 — UI variants for ui/www features |
| `/bullet-proof` | Phase 1.5 — plan red-team for high-risk features |
| `/implement` | Phase 3 — executes the approved plan |
