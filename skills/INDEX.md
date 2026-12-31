# `~/skills` — Index (portable across all repos)

Single map of **what each skill/agent is, when to use it, and how they chain**. This file is
portable: it references everything by absolute **`~/skills/…`** path and pushes all domain-specific
detail into the **project profile**, so it reads the same in `example-saas`, `example-monorepo`,
or any other repo that uses the global harness.

> **Source of truth:** `~/skills/` — a symlink to `skills/` in the Vstack repo (`~/vstack`, `vittorio-cosma/vstack`). Global slash commands are symlinks
> `~/.claude/skills/<name>` → `~/skills/<name>`. Per-project skills live in `<repo>/.claude/skills/`.
> When this index and a `SKILL.md` disagree, the `SKILL.md` wins — regenerate this file.

---

## 0. Two kinds of thing live here (read this first)

| | **Skills** | **Agents (subagents)** |
|---|---|---|
| Where | `~/skills/<name>/SKILL.md` | `~/skills/agents/<name>.md` |
| Frontmatter tell | none — `disable-model-invocation` retired (Vstack law, 2026-12-21); all skills model-invokable | has a `model:` pin |
| How invoked | **You type `/<name>`** — and, for model-invokable skills, a running agent or parent skill can also call it via the **Skill tool** (see note below) | **A skill dispatches it** via the Task/Agent tool — you don't type it |
| Globally exposed? | Generic ones are symlinked into `~/.claude/skills/` | **Never** — deliberately kept out of the slash namespace |

> **Model-invokable vs user-only (opened 2026-08-06).** Skills split two ways by whether the frontmatter sets `disable-model-invocation: true`:
> - **Model-invokable (flag omitted)** — a running agent or parent skill can pull these in via the **Skill tool** when it makes sense, and their description shows in the model's skill list. Covers the design chain (`/design-shotgun`, `/ui-ux-pro-max`, `/ui-build`, `/ui-review`, `/frontend-design`, `/shadcn-ui`, `/gsap-core`, `/gsap-scrolltrigger`), `/update-state`, and the advisory / read-only lenses `/digital-marketer-growth`, `/explain`, `/debug`, `/study`, `/sync`, `/skills-lint`, `/reference-tokens-layouts-and-ux-ui-best-practices`. This is what lets `/design-shotgun` call `/digital-marketer-growth` mid-chain (Step 3).
> - **All skills are model-invokable (Vstack law, 2026-12-21 — `disable-model-invocation` retired for skills; dispatch-only agents still set it).** The orchestrator (or the session carrying its authority) decides when harness, QA, and landing skills fire, scaled to the change's merge tier (T0/T1/T2) and the subscription usage budget. The old "user-typed only" fence is gone; the controls are now the `/merge` tier gate (the only merge path), the cross-model review law, and the deny rules in settings.

**This is why `/adversarial-validator` "vanished":** it was never a skill. It's the QA **subagent**
(`~/skills/agents/adversarial-validator.md`) that `/validate` and the `/implement` harness dispatch.
Its user-facing equivalent is **`/validate`**. All agents work the same way — see §4.

---

## 1. How the harness is layered

1. **Orchestration spine — Vstack** (`vittorio-cosma/vstack`, local clone `~/vstack`, the
   CCPM-derived orchestrator skill at `orchestrator/ccpm/`): PRD → epic → issues → parallel worktree
   agents → the tiered landing pipeline. See `_shared/vstack-layer.md`. (The old
   base layer is gone — archive deleted 2026-12-14; every skill here is now self-contained.)
2. **Portable harness — `~/skills/`** (`skills/` in the same repo). The `/plan → reviews → /implement → /validate
   → /push → /merge` chain, single-sourced contracts in `_shared/`, and the subagent tier in `agents/`.
3. **Global exposure — `~/.claude/skills/`.** Generic skills symlinked here become `/commands` in every repo.
4. **Per-project — `<repo>/.claude/skills/` + `<repo>/.claude/project-profile.md`.** Repo-local skills and the
   profile that feeds domain paths/reviewers/compliance into the project-adaptive core skills.

---

## 2. Portability tiers

Every skill below is tagged:

- **🟢 generic** — works in any repo with no setup.
- **🔵 profile-adaptive** — generic logic, but reads `<repo>/.claude/project-profile.md`
  (fallback `~/skills/_shared/project-profile.default.md`, schema `~/skills/_shared/project-profile.md`)
  for domain paths, reviewers, compliance checks, doc/migration paths, and branch names. **To wire a repo,
  copy the closest worked example → `<repo>/.claude/project-profile.md`:
  `~/skills/_shared/project-profile.example-monorepo.md`** (UK tax-software monorepo, Supabase, external worktree root
  + `cursor-skills` scripts) **or `~/skills/_shared/project-profile.example-saas.md`** (multi-tenant
  SaaS, single Next.js package, `.claude/worktrees/`, plain-git shipping).
- **🟠 infra-coupled** — generic intent, but the body calls repo scripts / a specific stack (Supabase,
  CI). No-ops or needs adaptation outside a repo wired for it.
- **🔴 project-specific** — domain skill (example-monorepo). Lives in `~/skills` for cross-ref resolution but is
  **not** globally exposed; add to a repo via `<repo>/.claude/skills/`.

---

## 3. Skills — when to use each

Grouped by workflow phase. "Dispatches" lists the subagents a skill can spawn (see §4).

### Orient / context
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/sync` | 🔵 | "Where are we?" — restores context from master-state + git; **consumes a pending `~/.claude/handoffs/latest-<repo>.md` first** and retires it; then reads per-branch **carry-forward batons** (`notes-<repo>-*.md`) non-destructively into Next actions. | — |
| `/study` | 🟢 | Senior-architect deep-dive on a feature/bug **before** `/plan`: files, data flow, architecture fit. | Explore / general-purpose |
| `/explain` | 🟢 | Rewrite the last reply or pasted text in plain, non-technical language. | — |
| `/handoff` | 🔵 | Compact this conversation into a reboot-proof handoff doc in `~/.claude/handoffs/` for the next session. | — |
| `/debug` | 🔵 | Read-only diagnostic pass: root cause + fix list, **no code changes**. | Explore |

### Plan (Phase 0–2)
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/plan` | 🔵 | Produce a plan: scope-classify (`SCOPE_STATE`) → draft → scope-driven reviews → stop at approval gate. Reviews go **parallel `/teams` at ≥3 reviewers**, sequential below; `/plan /teams` forces parallel. | `plan-agent` → `plan-runner-agent`, `plan-review-agent` |
| `/plan-code` | 🔵 | **Whole-repo Level-1 orchestrator.** Reads the entire design of record + existing plans + the little code, decomposes the app into a **dependency-ordered map** (`docs/plan/README.md`: hierarchy + build order + **waves** + per-unit `review:` tag), **gates on the map**, then **spawns `/teams` detailers** for the **next ready wave** — `/plan` (standard) or `/autoplan` (`review: full`) per unit — writing implement-ready leaves. Re-run per wave. Never runs `/implement`. | `/study`, `/bullet-proof`, `plan-runner-agent` (per unit), `/plan`, `/autoplan`, reviewer roster, `/teams` |
| `/bullet-proof` | 🟢 | Plan **and** adversarially red-team it in one pass before coding; stops for approval. | — |
| `/autoplan` | 🟢 | Full review pack (CEO + design + eng + DX) with auto-decided mechanical choices and a final taste gate. | `/plan-ceo-review`, `/plan-design-review`, `/plan-eng-review`, `/plan-devex-review` |
| `/plan-ceo-review` | 🟢 | Founder/CEO lens on a plan (fires on `ui`/`www`/strategy scope). | — |
| `/plan-design-review` | 🟢 | Design lens on a plan (fires on `ui`/`www` scope). | — |
| `/plan-eng-review` | 🟢 | Engineering lens on a plan — **always** part of the roster. | — |

> Which reviewer fires for which scope, in what order, is single-sourced in
> **`~/skills/_shared/reviewer-roster.md`** (do not restate it). `/plan-devex-review` is a real
> skill at `~/skills/plan-devex-review/`; `/seo-geo-consultant` is skip-if-absent.

### Implement (Phase 3)
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/implement` | 🔵 | Execute an **approved** plan autonomously: worktree → code → build → QA chain → PR. Say "approve"/"go ahead" after `/plan`. | `implement-agent` → `implement-code-agent`, `build-test-agent` → (`adversarial-validator`, `post-validate-triage`, `self-heal-agent`, `documentation-steward`, `pr-agent`, `report-agent`) |
| `/teams` | 🟢 | Run work as parallel role-based teammates with file-ownership + branch isolation (also the engine behind `/plan /teams` and `/review /teams`). | one teammate per role |

### QA / validate (Phase 4)
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/validate` | 🔵 | Adversarial QA pass on the current diff: build gate → regression/blast-radius → profile compliance checks → migration sync → numbered red-team report + self-heal closeout. **This is the `/adversarial-validator` job.** | `adversarial-validator`, `post-validate-triage` |
| `/review` | 🔵 | On-demand, scope-driven review of a diff/PR **before merge**: classify → dispatch only the warranted lenses (`/teams` at ≥2) → triage → `/self-heal` if RUN. | `plan-review-agent`, `post-validate-triage` |
| `/self-heal` | 🔵 | Apply the top `/validate` fixes and re-validate. Auto-chains when triage ends `Auto self-heal: RUN`. | `self-heal-agent` |
| `/mobile-audit` | 🔵 | Mobile-experience audit: static anti-pattern scan + live mobile-viewport pass + perf + a11y, one agent per route. | one agent per route |

> The red-team report + self-heal closeout format is single-sourced in
> **`~/skills/_shared/red-team-closeout.md`** (shared by `/validate` + `/mobile-audit`).

### Ship / land
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/merge` | 🟠 | **THE Vstack landing path** (the only route to `gh pr merge`): tier classify (T0/T1/T2) → cross-model review rounds → local gate on the final head SHA → gate-record PR comment → squash merge → post-merge sync + fleet reconcile; runs `/update-state` on the PR branch **before** the merge so docs ride in the PR. | `/review`, `/update-state`, `/worktree-cleanup` |
| `/push` | 🟠 | Default: apply Supabase migrations (`db push`) → PR-reconcile + git push → open PR → **auto-run `/review`**. `/push to main`: skip PR + review, land current work on `main` via `/merge` (full cleanup + auto-`/update-state`). | `/review` · `/merge` |
| `/update-state` | 🔵 | Reconcile master-state + TODOS + regression-proof docs to match what a PR is about to ship; commits doc edits on the **current branch** so they ride in the PR (direct-to-`main` only when explicitly authorized). Directly callable **and** auto-run by `/merge` & `/push` before a merge. | `documentation-steward` |

### Worktrees (parallel work)
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/worktree-new` | 🟠 | Spin up an isolated worktree: branch from `origin/main`, env link, reserve migration number, write handoff. | — |
| `/worktree-cleanup` | 🟠 | Remove a merged worktree + delete its feature branch after PR merge. | — |

### UI Design
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/design-shotgun` | 🟢 | **First run for a new visual direction.** Gathers brief → `/ui-ux-pro-max` → `/digital-marketer-growth` → `/frontend-design` → 4 HTML prototypes → `/shadcn-ui` → `/gsap-core` + `/gsap-scrolltrigger`. Use once per visual territory. | `/ui-ux-pro-max`, `/digital-marketer-growth`, `/frontend-design`, `/ui-build` DESIGN, `/shadcn-ui`, `/gsap-core`, `/gsap-scrolltrigger` |
| `/ui-review` | 🟢 | **Keep-building chain** — after direction is established. New screen, section, or element. Reads `approved.json` + `MASTER.md` as baseline; targeted UX query → consistency gate → component mapping → `/ui-build` BUILD mode. No prototypes, no brief-gathering. | `/ui-ux-pro-max`, `/frontend-design`, `/shadcn-ui`, `/gsap-core`?, `/gsap-scrolltrigger`?, `/ui-build` BUILD |
| `/plan-design-review` | 🟢 | Designer's eye review of a plan before building; rates dimensions 0–10, fixes to 10, then hands off to `/design-shotgun`. | `/design-shotgun` |

> **UI chain rule:** `/design-shotgun` runs **once** per visual direction. `/ui-review` runs for every subsequent screen/section/element. Only re-run `/design-shotgun` when starting a genuinely new visual territory.

### Utility / specialist
| Skill | Tier | Use when | Dispatches |
|-------|------|----------|-----------|
| `/skills-lint` | 🟢 | Lint this harness (dangling includes, invalid model pins, raw `.cursor` refs, expired markers, dup blocks). Run before every commit. | — |
| `/digital-marketer-growth` | 🟢 | Senior growth lens: GTM, funnels, CRO, SEO, paid, lifecycle, PLG. | — |
| `/agent-browser` | 🟠 | Browser automation via the agent-browser CLI (Chrome/CDP): navigate, screenshot, fill, scrape, test flows. | — |
| `/browse` | 🟢 | Headless browser QA: screenshots, flow dogfooding, authenticated prod/preview verification with console-error evidence (self-contained; drivers: agent-browser CLI → Playwright → claude-in-chrome). | — |

### Project-specific (🔴 not globally exposed — add per repo)

> Some skills name `/compliance-check`, `/compliance-sandbox` and `/compliance-feedback`. These are
> **placeholders** for domain skills you write yourself; none ships in this repo, and a repo whose
> profile has no `compliance_scope` never reaches them.

| Skill | Domain | Use when |
|-------|--------|----------|
| `/db` | Supabase | DB operator: query, migrate, backfill, repair using repo `.env.local`. |
| `/reference-tokens-layouts-and-ux-ui-best-practices` | Design system | Route to a project's UI/UX/token/theme/layout rules. |

---

## 4. Agents — the subagent tier (dispatched, never typed)

These execute scoped slices for a parent skill and return **concise conclusions** (or an `ESCALATION`
block). You never invoke them with a slash. Model pins and effort are canonical in
**`~/skills/_shared/models.md`** (the one intended moving piece) and bind only via the
`~/.claude/agents/` symlinks — this table shows tiers only, never exact IDs.

| Agent | Tier | Dispatched by | Role |
|-------|-------|---------------|------|
| `track-lead` | heavy | L0 orchestrator | Sub-orchestrator for one track when several run in parallel: plans the epic, then runs its workers and reviewers to a merge-ready PR. Contract: `ccpm/references/fleet.md`. |
| `plan-agent` | mid | `/plan` | Phase 0–2 orchestrator: classify `SCOPE_STATE` → `plan-runner-agent` → `plan-review-agent` per reviewer. |
| `plan-runner-agent` | heavy | `plan-agent` | Phase 1: runs the `/plan` steps to produce an approval-ready plan; returns `PLAN_READY`. |
| `plan-review-agent` | mid | `plan-agent`, `/review` | Phase 2: runs one/more plan-review lenses sequentially; returns `REVIEW_COMPLETE`/`ESCALATION`. |
| `implement-agent` | mid | `/implement` | Phase 3 execute orchestrator: preflight → worktree → code → QA chain → PR. |
| `implement-code-agent` | mid | `implement-agent` | Phase 3 code slice: writes code only, one `npm run build`; no commits/QA. |
| `build-test-agent` | mid | `implement-agent` | Owns the autonomous QA loop (≤3 self-heal cycles) → validator → triage → docs → E2E → PR. |
| `adversarial-validator` | heavy | `/validate`, `build-test-agent` | **Adversarial red-team QA** — the worker behind `/validate` (build gate, compliance audit, blast radius, migration sync, regressions). |
| `post-validate-triage` | heavy | `/validate`, `/review`, `build-test-agent` | Consumes the red-team report → severity triage, ordered fixes, ship/merge gate, plain-language summary; mandates `/self-heal` when it applies. |
| `second-voice-reviewer` | alt-voice | `/review`, `/merge` | Second adversarial round on T2 merges, on a different model version from the heavy tier. Read-only; returns SHIP/NO-SHIP. |
| `self-heal-agent` | mid | `/self-heal`, `build-test-agent` | Applies top 1–3 fixes, re-builds (≤3 attempts), returns without re-validating. |
| `documentation-steward` | mid | `/implement`, `/update-state` | Updates master-state/architecture/runbooks to prevent doc drift. Caller must verify its edits. |
| `pr-agent` | mid | `build-test-agent`, `/push` | Commits scoped changes → migration-collision check → push → `gh pr create`; returns PR URL. |
| `report-agent` | mid | `build-test-agent` | HALT handler: structured user-facing report when the loop exhausts retries or the E2E gate fails. No fixes. |
| `model-policy-agent` | mid | L0 orchestrator | 🟣 **Meta-agent.** Cost/quality governor: owns `_shared/models.md` + its changelog; optimises tiers down, bumps up on review-ledger evidence; enforces the model invariants. Fired after an epic closes / on a ledger signal. |
| `learning-agent` | mid | L0 orchestrator | 🟣 **Meta-agent.** Memory writer: distils merged PRs / review threads / reverts / **operator corrections** into per-project memory (one fact per file + `MEMORY.md`), not CLAUDE.md. Fired weekly + after any epic closes; corrections immediately. |

> 🟣 **Meta-agents report to L0**, not to a pipeline skill — the orchestrator fires them, they don't
> sit in the `/implement` or `/review` chains. The **usage pacer** is a script plus L0 judgment, not an agent
> (no row, no pin) — contract in `_shared/usage-pacer.md`.

---

## 5. Canonical workflow chains

**Full feature (manual):**
`/sync → /study → /plan → (reviews) → approve → /implement → /validate → /self-heal → /update-state → /push → /merge`

**Autonomous `/implement` harness** (replaces the manual middle once a plan is approved):
`implement-agent → plan-runner-agent? → plan-review-agent? → worktree + implement-code-agent → build-test-agent → adversarial-validator → post-validate-triage → self-heal-agent (on RUN) → [SKIP path: documentation-steward → npm run e2e] → pr-agent | report-agent (on exhaustion)`
Normative state machine: **`~/skills/_shared/workflow-harness.md`**; QA chain: **`~/skills/_shared/workflow-qa-chain.md`**.

**Ad-hoc QA (outside `/implement`):** `/validate → post-validate-triage → /self-heal (if RUN) → /update-state`.

**Pre-merge review:** `/review` → classify diff → dispatch warranted lenses (`/teams` at ≥2) → `post-validate-triage` → `/self-heal` if RUN.

**Plan reviews:** roster + order + parallel/sequential rule are single-sourced in **`~/skills/_shared/reviewer-roster.md`**.

**Terminal signals** (surfaced verbatim by harness skills — from `~/skills/_shared/subagent-delegation.md`):
`LOOP_COMPLETE` (PR ready) · `LOOP_HALTED` (report) · `PLAN_READY` (approve to continue) · `REVIEW_COMPLETE` (reviews done) · `ESCALATION` (parent resolves / asks user once).

---

## 6. Shared contracts (`_shared/` — reference, never restate)

| File | What it governs |
|------|-----------------|
| `project-profile.md` / `.default.md` / `.example-monorepo.md` / `.example-saas.md` | Per-repo domain config the 🔵 skills read (schema + generic fallback + two worked examples). |
| `scope-state.md` | `SCOPE_STATE` schema (unifies old `PLAN_STATE`+`REVIEW_STATE`). |
| `reviewer-roster.md` | Which reviewer fires for which scope + order + parallel rule. |
| `red-team-closeout.md` | Shared red-team report + self-heal closeout block. |
| `workflow-harness.md` / `workflow-qa-chain.md` | Autonomous `/implement` state machine + per-slice QA chain. |
| `subagent-delegation.md` | How main agents dispatch subagents + escalation + terminal I/O. |
| `plan-grounding.md` | Docs-router grounding for `/plan`. |
| `git-shipping-hygiene.md` / `pr-reconcile.md` / `push-cadence.md` | Merge/push/PR contracts. |
| `migration-remote-sync.md` | Migration ↔ remote DB sync (🟠). |
| `models.md` | **Canonical AI-model IDs** + per-agent tiers + changelog — owned by the `model-policy-agent`; lint reads it as the allow-list. |
| `usage-pacer.md` | Usage pacer — rolling-window budget, session priorities, parking and wake-up after a limit, never the separately-billed API. |
| `project-state.md` | Master-state read/write contract for `/sync` + `/update-state`. |
| `handoff-inbox.md` | Carry-forward "baton" contract — per-branch append-only notes; `/update-state` writes, `/sync` reads, `/merge` resolves on exact key. |
| `vstack-layer.md` | The Vstack skill layer: old freeze superseded, self-contained ports, model-invocation law, moving pieces. |

---

## 7. Using the harness in a new repo

1. **Generic (🟢) skills work immediately** — nothing to set up.
2. **For profile-adaptive (🔵) behaviour**, add `<repo>/.claude/project-profile.md`
   (copy `~/skills/_shared/project-profile.default.md` for the generic baseline, or a worked example —
   `.example-monorepo.md` for a UK tax-software monorepo, `.example-saas.md` for a multi-tenant SaaS — and edit).
3. **For infra-coupled (🟠) skills**, ensure the repo has the scripts/stack they call (Supabase, CI, VERSION/CHANGELOG).
4. **For project-specific (🔴) skills**, drop them in `<repo>/.claude/skills/` (committed) — don't pollute the global namespace.

## 8. Maintaining this index

- Regenerate from actual frontmatter after adding/renaming/removing a skill or agent.
- `~/skills/bin/skills-lint.sh` should pass before every commit; extend it to flag a skill/agent with **no INDEX entry** so this
  file can't silently drift.
- One skill = one `SKILL.md` dir; one agent = one `agents/*.md`. Keep the 🟢/🔵/🟠/🔴 tag honest —
  it's the contract for "does this work in my repo?"
