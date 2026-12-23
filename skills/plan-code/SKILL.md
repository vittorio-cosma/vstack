---
name: plan-code
description: "Whole-repo build orchestrator (pre-code). Reads the design-of-record docs, existing plans, and the little code, then decomposes the app into a dependency-ordered MAP of build units under docs/plan/ (hierarchy + build order + waves). Halts at an approval gate on the map, then spawns parallel /teams subagents that /plan (or /autoplan for high-stakes units) the next ready wave into implement-ready leaf plans. Re-run to plan each next wave. Writes no product code. Use when the user runs /plan-code or asks to plan the whole build before writing any code."
argument-hint: "[all | <stream>]  — default: next ready wave"
---

# Plan-code (whole-repo build orchestrator — decompose, order, then spawn the planners)

> **Project-adaptive (🔵).** Like `/plan`, every project-specific value (doc locations, code paths → scope flags, domain reviewers, migrations, branches) comes from the **active project profile** (`<repo>/.claude/project-profile.md`, else `~/skills/_shared/project-profile.default.md`; schema `~/skills/_shared/project-profile.md`). The **entry index** is the profile's coordination hub — typically `docs/architecture/master-state.md` §1, which links every design-of-record doc. All logic below stays the same across repos.

## Goal

Turn the **design of record** into a **dependency-ordered map of the whole build**, then **spawn the subagents that write the detailed plans** — so later agents can jump in, open the one leaf plan they're tasked with, and build it in the right order. **No product code is written at any phase.**

`/plan-code` is a **Level-1 orchestrator**. It owns the one job nothing else does — the decomposition and build order — and **delegates** the per-unit detailing/reviewing to the existing plan skills rather than reimplementing them. Three levels, three tools:

| Level | Job | Tool that owns it |
|------|-----|-------------------|
| **1 — Decompose** | What units exist · hierarchy · dependency order · waves | **`/plan-code`** (this skill) |
| **2 — Detail** | Draft one unit's full implementation plan (checklist, PR strategy, doc delta) | **`/plan`** (its `plan-runner-agent` inner loop) |
| **3 — Review** | Apply review lenses to a drafted plan | **`/plan`** (scope-driven, light) or **`/autoplan`** (full CEO→Design→Eng→DX, for high-stakes units) |

So `/plan-code` **spawns** Level-2/3 work; it does not do it inline. Note the boundary with `/autoplan`: **`/autoplan` reviews an *existing* plan — it cannot draft one from a unit description.** Every per-unit pipeline is therefore *draft (`/plan`) → review (scope-driven, or `/autoplan`'s full pack)*; `/autoplan` only fills the review half, and only for units the map marks `review: full`.

### How it differs from `/plan`

| | `/plan` | `/plan-code` |
|---|---|---|
| Scope | one feature | the whole app / repo |
| Reads | the doc-router subset for that feature | the **entire design of record** + all existing plans + the little code |
| Produces | one plan → `.cursor/plans/<slug>.plan.md` | a **map** (`docs/plan/README.md`) + the next wave's leaf plans |
| Approval gate | after the plan is drafted+reviewed | **on the map**, before any leaf is detailed |
| Ends by | handing the plan to `/implement` | **spawning `/plan`·`/autoplan` subagents** for the next wave |

**`/plan-code` never runs `/implement`.** Building an approved leaf is a separate downstream step the user triggers per leaf (`/implement docs/plan/<stream>/<unit>.md`).

## Default mode — always `/teams`

The fan-out (Phase 2) and per-leaf reviews (Phase 2.5) **always default to parallel `/teams`** — units are independent read-only planning tasks, so parallel is safe and fast. Two caveats baked in:

- A wave of a **single unit** collapses to **inline** (a one-teammate team is pure overhead).
- Parallel is **across** units. **Within** a unit, `/autoplan` stays internally sequential (CEO→Design→Eng→DX is its own mandate) — `/plan-code` does not override that.

Absorb (Phase 0) may also parallelize via `/study /teams` when the design of record is large.

---

## Where plans live (naming & placement — binding)

Governed by `docs/architecture/naming-and-folder-conventions.md`, when the project has one. `docs/plan/` **is** in the linted tree, so everything it creates must pass the guard:

- **Root:** `docs/plan/` — a purpose-named folder under `docs/` (not repo root — root is reserved, §3).
- **The map:** `docs/plan/README.md` — states the folder's purpose (new folders require a README, §4.5) **and** is the whole-repo build map (see Phase 1).
- **Streams:** `docs/plan/<stream>/` — one subfolder per build stream, honestly named in **kebab-case** (e.g. `data-layer/`, `api/`, `marketing-site/`), derived from the design of record. No generic buckets.
- **Leaf plans:** `docs/plan/<stream>/<unit>.md` — kebab-case, **single dot before the extension** (`entity-schema.md`, **not** `entity-schema.plan.md` — the folder already says "plan," and the CI guard rejects the double-dot form under `docs/**`).
- **Index pointer:** add a one-line link to `docs/plan/` in `master-state.md` §1 (§6d).
- **One backlog:** `docs/plan/README.md` is a **map**, not a second backlog. Real deferrals go to `TODOS.md` (the single root backlog); never create a second `TODO*` file (`~/skills/_shared/project-state.md`).

If the project has a naming lint (e.g. `npm run lint:naming`), run it before finishing to confirm the tree is CI-clean.

---

## Phase 0 — Absorb the design of record (whole-repo grounding)

Read **broadly** — the whole app is in scope — but guarded (skip `node_modules/`, `.next/`, generated output; see `~/skills/_shared/plan-grounding.md` "Do not read"). Start at the coordination hub and follow its links; pull exact paths from the profile's `doc_paths`. For example (the example-saas profile), read roughly:

1. **`master-state.md` §1–§4** — hub, current state, priorities, binding decisions.
2. **Contract of record** — the foundations / contract doc and the decision log named in the profile's `doc_paths`.
3. **Build designs** — the build plan (milestone order), the integration plan (waves, parallel lanes) and any queue of open decisions.
4. **Subsystem specs** — the design docs for the main subsystems.
5. **Taxonomy & strategy** — the domain definitions, playbooks and `docs/strategy/*`, **per stream** (don't pre-read everything).
6. **Existing plans** — every `.cursor/plans/*.md` and any `docs/plan/**` already present (so this run extends, not duplicates, prior work).
7. **The little code that exists** — `app/`, `lib/`, `__tests__/`, root config. Note scaffolded-but-unwired vs live.

For a large tree, parallelize with **`/study /teams`** (one investigator per stream) and synthesise.

**Output:** `## What I read` (only files opened) + `## Build surface map` (the milestones, classes, engine components, surfaces the docs define, plus what already exists).

---

## Phase 1 — Decompose into the MAP (`docs/plan/README.md`)

Turn the Build surface map into a **hierarchy of build units** with an explicit **build order**. Cut lines come from the docs (milestones / migration waves, domains, surfaces), not imagination. A **unit** is one shippable slice a single downstream agent can own — bigger than one function, smaller than a whole class.

Write `docs/plan/README.md` with:

- **Purpose** — 1–3 sentences (what belongs in `docs/plan/`, what does not).
- **The tree** — streams → units, one-line intent per unit.
- **Dependency order** — *what blocks what*, made explicit (`unit B depends on A`). Source it from `system-integration-blueprint.md` waves + `phase-0-build-plan.md` milestone order.
- **Waves** — the topological layering of the dependency order. **Wave 1 = units with no unmet dependency; Wave 2 = units depending only on Wave 1; …** This is the "which plan first/next" the downstream agents follow. `/plan-code` details **one wave per run**, and **each wave is planned against the preceding waves' leaf plans** (plus whatever has already shipped) — never against guesses about them. The map carries a **"Next wave to plan → Wave N" pointer** (above the Waves table) so any reader — human or agent — sees at a glance which wave the next run details.
- **Per-unit review tag** — `review: standard` (default → `/plan`, scope-driven) or `review: full` (→ `/autoplan`'s CEO→Design→Eng→DX pack). Mark `full` for architecturally pivotal, UI/strategy, or auth units; `standard` for the rest.
- **Cross-plan PR / stacking strategy** — one branch/PR per unit by default; declare stacked series with merge order where a unit depends on another's merged output (`~/skills/_shared/plan-grounding.md` "Shipping").
- **Status table** — per unit: `planned | detailed | reviewed | approved | in-progress | done` (a pointer to state, **not** a backlog).

Also: create the `docs/plan/<stream>/` subfolders and add the one-line `docs/plan/` pointer to `master-state.md` §1.

> **Blocked units — verify the block is real *before* marking it.** A unit is `blocked:` only if its gating decision is **genuinely still open**. An item in an upstream *decision queue* or a flag in the decision log may already be **resolved elsewhere** — and a *derived* doc (a plan, a queue, a TODO) can lag the source that actually decides. So for **every** candidate blocker / `open_decision`, first **reconcile it against the contract of record**: grep the design of record for a resolution — the contract doc, the decision log, `master-state.md` §4, **and** the derived/strategy docs (user journeys, playbooks) — e.g. `grep -rniE "<decision keyword>|decided|resolved" docs/`. If it's decided: it is **not** an open decision — cite the source, treat any leftover "open / needs-sign-off" marker as **doc-debt** (flag it for correction; it usually lives *outside* this skill's `docs/plan/**` sandbox, so recommend the fix or ask the operator to apply it — do not silently carry the stale marker), and do **not** list it in `open_decisions` or `blocked:`. Only a *truly-unresolved, operator-owned* decision is surfaced; never invent the answer. **Root cause this guards against:** a decision made only in a derived doc but absent from the decision log re-surfaces as a false blocker — always trace to the log, and if the log is silent, that itself is the doc-debt to flag.

> **Incremental / resumable.** `/plan-code` is safe to re-run. On a repo that already has `docs/plan/**`, reconcile against the existing tree, recompute waves against what's now built/detailed, and **never clobber a leaf marked `approved`** without saying so. `all` details every wave in one run; `<stream>` scopes to one stream.

---

## Phase 1.5 — Harden the MAP (before drawing every road)

The cheapest place to fix the shape is here, before spawning detailers off a wrong cut.

- **`/bullet-proof`** on the map: missing units, wrong ordering, dependency/wave gaps, orphaned design-of-record sections (anything in the contract of record with no owning unit), premature units, **and stale blockers** — every `blocked:` / `open_decision` re-verified against the contract of record per the Blocked-units rule above (a decision already made is doc-debt to fix, not a blocker to carry into the gate).
- Optionally review the **map itself** with `eng-reviewer` (+ `ceo-reviewer` if the cut affects what ships first) per `~/skills/_shared/reviewer-roster.md` — right cut? right order? ships value early (internal-first, read-path before write-path)?

Revise `docs/plan/README.md`, **then** go to the gate.

---

## Approval Gate — on the MAP

Halt here (before any leaf is detailed) and present:

```
PLAN_MAP_READY_FOR_APPROVAL
map: docs/plan/README.md
streams: <n>  units: <n>
build_order (waves):
  wave 1: <stream/unit, …>   ← this run details these on approval
  wave 2: <stream/unit, …>
  …
next_wave_detailer: /plan (standard) · /autoplan (units tagged review: full: <list>)
open_decisions:
- <operator-owned item blocking a unit>
```

Then:
> Reply **approve** to detail **wave 1** (I'll spawn the planner subagents). Tell me to change the cut, order, waves, or review tags and I'll revise the map first.

**Do not spawn detailers or write any leaf until the map is approved. No product code, ever, in this skill.**

---

## Phase 2 — Spawn the detailers for the next wave (the ending)

On approval, **spawn one detailer subagent per unit in the current wave** (parallel `/teams` by default; inline for a 1-unit wave). Each detailer runs the *draft → review* pipeline for its unit and writes `docs/plan/<stream>/<unit>.md`:

1. **Draft (Level 2)** — run the `/plan` plan-production inner loop (`~/skills/agents/plan-runner-agent.md`) for the unit, producing the full plan contract (`~/skills/_shared/plan-grounding.md`): a `SCOPE_STATE` block (`~/skills/_shared/scope-state.md`), `### What I read`, `### Doc delta`, `### PR strategy` (+ `push_target:`), `### Depends on` (the map units that must land first), `### Constraints`, `### Step-by-step checklist`, `### Plain-language explanation`.
2. **Review (Level 3)** — dispatch by the unit's map tag:
   - `review: standard` → the **scope-driven roster** from the leaf's `SCOPE_STATE` (`~/skills/_shared/reviewer-roster.md`): `eng-reviewer` always; ceo/design/security/devex/domain only when scope triggers them.
   - `review: full` → **`/autoplan`** — CEO→Design→Eng→DX at full depth with auto-decisions, its taste decisions surfaced in the detailer's report.

Each leaf must be **self-contained**: a fresh agent needs only that leaf plus the docs it links. Mark each unit `detailed` → `reviewed` in `docs/plan/README.md` as its detailer finishes, and when the wave's last leaf lands, **move the map's "Next wave to plan" pointer to wave N+1** (and refresh the wave's Note cell to `Detailed + reviewed (date, PR)`).

**Fan-out spawn prompt (per unit):**
```text
You are the detailer for unit "<stream>/<unit>" in the plan-code build.
Draft its leaf plan at docs/plan/<stream>/<unit>.md via the plan-runner-agent inner loop
(full plan contract + SCOPE_STATE + ### Depends on: <map deps>).
Then review it: <scope-driven roster | /autoplan> per its review tag.
Read-only for product code — write only your leaf file + your review section. Report the path + review verdict.
```

---

## Phase 3 — Report (no second gate)

The map was already approved; Phase 3 just reports and points at the next step:

```
WAVE_DETAILED
wave: <n>
leaves_written: docs/plan/<stream>/<unit>.md × <k>
reviews: <standard: k1, full: k2>  net: proceed | hold <unit>: <reason>
build these now (in order): /implement docs/plan/<stream>/<unit>.md, …
next_wave_to_plan: wave <n+1> — <stream/unit, …>  (re-run /plan-code to detail it)
```

Downstream, each agent runs `/implement` on one leaf per session/branch, in wave order. Re-run `/plan-code` to detail the next wave whenever you're ready — **each wave is planned against the preceding waves' leaf plans plus whatever has shipped**, so plans stay fresh and building can proceed in parallel or after all waves are planned.

---

## Constraints (always enforce)

- **Sandbox rule:** `/plan-code` writes only under `docs/plan/**` and the `master-state.md` §1 index pointer. **No product code, migrations, or `app/`·`lib/` edits** at any phase; it never runs `/implement`.
- **Gate on the map, not the tree:** approval happens once, on the decomposition, before detailing. Detailers spawn only after approval.
- **Detail one wave per run** (unless `all`): the full map always exists; leaf plans are written wave-by-wave to stay fresh.
- **Parent checkout:** planning runs on the parent checkout; worktrees are deferred to `/implement`.
- **Naming/placement:** everything under `docs/plan/**` is kebab-case, single-dot, honestly named; run the naming lint if the project has one.
- **Each leaf is `/implement`-ready and self-contained.** Its `### Doc delta` is binding on that leaf's `/implement`.
- **One backlog / one source of truth:** `docs/plan/README.md` is a map; deferrals go to `TODOS.md`. Cite design decisions (the decision log / `master-state.md` §4) — never restate them in leaves.
- **Reuse, don't duplicate:** the plan contract, scope schema, reviewer roster, `/plan`, `/autoplan`, and teams machinery are single-sourced — reference them; never inline copies (skills-lint blocks duplication).
- **Respect open decisions — but never stale ones:** blocked units are flagged, excluded from the wave, and surfaced in `open_decisions` — never guessed, and **never before re-verifying each against the contract of record** (a decision already made — even if only in a derived/strategy doc — is doc-debt to fix, not a blocker to carry; trace it to the decision log and if the log is silent, flag *that* as the debt).

---

## `/plan-code /teams` (parallel fan-out — the default)

Handled via `~/skills/teams/SKILL.md`. `/plan-code` is in the **Plan** family; all phases are read-only for product code → safe parallel, no worktrees.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 0 — Absorb | **Parallel** (optional) | one investigator per stream (`/study`) | Read the design of record | Build surface map |
| 1 — Decompose | Sequential (lead) | Lead | Write `docs/plan/README.md` — tree + dependency order + **waves** + review tags | Map written |
| 1.5 — Harden map | Sequential (lead) | Lead + `/bullet-proof` (+ eng/ceo) | Fix cut/order/waves | Map revised |
| — Gate | Sequential (lead) | Lead ↔ user | Approve the map | **User approves** |
| 2 — Detail wave | **Parallel team** | one detailer per wave unit | Draft (`plan-runner-agent`) → review (`scope-driven` or `/autoplan` per tag) → write leaf | All leaves in |
| 3 — Report | Sequential (lead) | Lead | Report leaves + build order; point to `/implement` and the next-wave re-run | — |

**Worktree needed:** NO (every phase is read-only for product code).

---

## Related

| Doc / skill | Role |
|-------------|------|
| `~/skills/plan/SKILL.md` | Level 2/3 — drafts + scope-driven-reviews one unit (the default detailer) |
| `~/skills/autoplan/SKILL.md` | Level 3 — full CEO→Design→Eng→DX review pack for `review: full` units (reviews an existing draft) |
| `~/skills/_shared/plan-grounding.md` | Doc router + plan output contract each leaf follows |
| `~/skills/_shared/scope-state.md` | `SCOPE_STATE` schema each leaf emits (drives the scope-driven review) |
| `~/skills/_shared/reviewer-roster.md` | Which reviewer fires for which scope (Phase 1.5 + standard-tag leaves) |
| `~/skills/agents/plan-runner-agent.md` | Per-unit draft inner loop (Phase 2) |
| `~/skills/teams/SKILL.md` | Parallel orchestrator (default fan-out) |
| `/study` | Phase 0 — deep read of the design of record (parallelizable via `/study /teams`) |
| `/bullet-proof` | Phase 1.5 — red-team the decomposition |
| `/implement` | Downstream (not run here) — builds one approved leaf: `/implement docs/plan/<stream>/<unit>.md` |
| `docs/architecture/naming-and-folder-conventions.md` | Naming/placement law for `docs/plan/**` (CI-enforced) |
| `docs/architecture/master-state.md` §1 | Coordination hub — Phase 0 entry index |
