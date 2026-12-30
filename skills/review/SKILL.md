---
name: review
description: "Scope-driven code review: classify the diff (SCOPE_STATE), select only the review lenses the change warrants, dispatch via /teams when ≥2 apply (inline when 1), then post-validate-triage → /self-heal if RUN. The post-code counterpart to /plan Phase 2, and the engine of the Vstack tier-gate review rounds. Use when the user runs /review, before landing a PR, or when the orchestrator fires a review round."
argument-hint: "[PR# | branch | (empty = current diff vs base branch, default main)]"
---

# Review (scope-driven code review)

> **Naming note (intentional shadow):** Claude Code ships a built-in `/review` ("review a pull request") and a `/code-review`. This project skill **deliberately shadows** the built-in `/review` in this repo — it is strictly more capable (scope classification + lens selection + team dispatch + triage). The built-in `/code-review` is reused *inside* this skill as the `code-reviewer` lens (step R1). Do not rename without updating `~/skills/teams/SKILL.md`.

## Goal

Do for **committed code** (a diff / branch / PR) what `/plan` Phase 2 does for a **plan file**: look at what actually changed, run only the reviewers the change warrants, and synthesise their findings through the existing canonical chain — instead of always running the same fixed roster (`/validate`, the fixed review triad, `/merge /teams`). The fixed triad itself is still reachable on demand via `/review /teams roster=fixed`.

This skill is a thin **dispatcher**. It invents no new review machinery: it reuses the existing reviewer skills/agents and the canonical `post-validate-triage → /self-heal` chain. The only new artifact is the **scope → lens map** in R1.

`/review` is model-invokable: the orchestrator (or the session carrying its authority) fires it as the **review rounds of the Vstack tier gate** — T0 = 1 cross-model review, T1 = 1 adversarial round, T2 = ≥2 adversarial rounds on two different models + consensus (see `~/skills/merge/SKILL.md`). **Cross-model law:** when a round gates a merge, the reviewing model must differ from the producer's model — read `~/skills/_shared/models.md` fresh each run, and post the verdict as a PR comment naming the model. Operators can also run it any time for a deliberate, team-capable review of a diff.

---

## Phase R0 — Resolve target + classify scope

**1. Resolve what is under review** (in priority order). `<base>` is the active profile's `default_branch` (default `main`):

| Argument | Target | How to read the diff |
|----------|--------|----------------------|
| `PR#` (e.g. `/review 142`) | that PR | `gh pr diff <n>` (+ `gh pr view <n> --json files`) — already merge-base–correct |
| `branch` (e.g. `/review feat/x`) | branch vs `<base>` | `MB=$(git merge-base origin/<base> <branch>); git diff "$MB"...<branch>` |
| *(empty)* | current branch vs `<base>` | `MB=$(git merge-base origin/<base> HEAD); git diff "$MB"...HEAD` |

**Always diff against the MERGE BASE, never the raw base tip.** Resolve `MB = git merge-base origin/<base> <target-ref>` and diff `git diff "$MB"...<target-ref>` (or use `gh pr diff`, which already does this). Diffing against the advanced tip of `<base>` (e.g. `git diff origin/<base> HEAD`, or a stale local base) surfaces **phantom deletions** — files that others removed on the base branch *after* this branch forked appear in the diff as if this change deleted them, generating false-positive findings. The merge-base pins the diff to the true fork point so only *this* branch's changes are reviewed.

State the resolved `target`, `merge_base` (the resolved `MB` sha), and `files_changed` count before classifying. If the working tree mixes unrelated features (compare against the last `/plan` scope, or eyeball the file list), **say so** — do not silently review a stale or polluted tree.

**2. Emit a `SCOPE_STATE` block** — the same canonical schema `/plan` emits, so plan-side and code-side share one vocabulary. Full field schema: **`~/skills/_shared/scope-state.md`** (single source).

**Project binding:** the field *names* are fixed, but the paths/keywords that make each flag `yes` come from the **active project profile** — discovered as `<cwd>/.claude/project-profile.md`, else `~/skills/_shared/project-profile.default.md` (schema: `~/skills/_shared/project-profile.md`). Read the profile's `code_paths` for the generic scopes (`ui_scope`, `www_scope`, `api_only`, `auth_scope`, `ai_scope`, `docs_only`) and its `domain_scopes` for project-specific flags (e.g. `compliance_scope`, `migration_scope`). **A domain scope absent from the active profile is always `no`** — a repo with no profile classifies only the generic scopes.

At review time, populate the diff-target fields (`target`, `merge_base`, `files_changed`), the scope booleans (per the active profile), `lenses_selected` (from R1), and `teams_mode` (yes when `/teams` modifier present AND ≥2 lenses). Plan-only fields (`plan_source`, `reviewers_needed`) are left `n/a`; the previously-dropped `dx_scope` / `email_scope` / `api_only` / `strategy_change` fields are now available too — classify them from the diff when relevant.

```
SCOPE_STATE
target: <PR#142 | branch feat/x | current HEAD vs <base>>
merge_base: <sha>
files_changed: <n>
ui_scope: yes|no        — front-end / UI changes, per profile code_paths.ui_scope
www_scope: yes|no       — public marketing-site changes, per profile code_paths.www_scope
compliance_scope: yes|no      — DOMAIN scope; yes only if the profile defines compliance_scope in domain_scopes and its globs/keywords match (else no)
ai_scope: yes|no        — AI/LLM/prompt code, per profile code_paths.ai_scope
auth_scope: yes|no      — auth / middleware / session / JWT, per profile code_paths.auth_scope
migration_scope: yes|no — DOMAIN scope; yes only if the profile defines migration_scope in domain_scopes (else no)
docs_only: yes|no       — only docs / CLAUDE.md / AGENTS.md / .cursorrules / .cursor/, per profile code_paths.docs_only
lenses_selected: <comma-sep from R1>
teams_mode: yes|no      — set yes when /teams modifier present AND ≥2 lenses
```

(Fields shown are the review-relevant subset of the full `SCOPE_STATE` schema; see `~/skills/_shared/scope-state.md` for every field, and `~/skills/_shared/project-profile.md` for how each flag binds to the active profile.)

---

## Phase R1 — Roster selection (the new artifact)

Select lenses from `SCOPE_STATE`. **`code-reviewer` is ALWAYS selected; never skip it. Do not add generic lenses outside this table.**

**Generic lenses** (always available, project-independent — they key off the generic scope booleans, which the active profile has already bound to real paths):

| Lens | Triggered when | Runs |
|------|----------------|------|
| `code-reviewer` | **ALWAYS** | `adversarial-validator` (blast radius, regressions, scope creep) + `/code-review` |
| `security-reviewer` | `ai_scope` OR `auth_scope` OR `migration_scope` OR any firing `domain_scope` the profile routes to security | a **plain security audit of the diff** — read the changed files and directly hunt injection, authz/tenancy bypass, secret leakage, unsafe deserialization, SSRF (no dedicated skill: upstream's eval showed a plain audit request finds MORE real advisories than the retired `/cso` did, 13:7 on 52 published CVEs) |
| `browser-reviewer` | `ui_scope` OR `www_scope` | `/browse` + `/qa` (Quick for `ui`, Standard for `www`) |
| `mobile-reviewer` | `ui_scope` OR `www_scope` | `/mobile-audit` — run **after** `browser-reviewer` `/browse` when both apply (matches Phase 4 tail) |
| `perf-reviewer` | `ui_scope` OR `www_scope` | `/benchmark` |
| `seo-reviewer` | `ui_scope` OR `www_scope` | `/seo-geo-consultant` **(optional — skill not installed; SKIP unless `/seo-geo-consultant` exists. Gated even when present — confirm before spawning)**; app = GEO/metadata; www = full crawl |
| `migration-reviewer` | `migration_scope` | migration cross-check (tenant/table-role map, text-vs-uuid) + migration-number collision check, per the profile's `migration_paths` / `compliance_checks` |

**Domain lenses** (project-specific — present **only when the active project profile defines them**). For each `domain_scope` that fired in R0, add the reviewer the profile's `domain_reviewers` maps it to, and run any matching `compliance_checks`. **A repo without a profile (or without that domain scope) runs the generic lenses only.** Example, when the active profile is the example-monorepo one (`~/skills/_shared/project-profile.example-monorepo.md`):

| Domain lens (from profile) | Triggered when | Runs (from profile) |
|----------------------------|----------------|---------------------|
| `compliance-reviewer` | `compliance_scope` (profile `domain_scopes`) | profile `domain_reviewers.compliance_scope` (`/compliance-check`) + the profile's `compliance_checks`; the profile also routes `compliance_scope` → `security-reviewer` (plain security audit) |

If the profile also defines `domain_reviewers` such as `compliance_scope → security-reviewer`, fold that into `security-reviewer`'s trigger (as reflected in its row above). Do not invent domain lenses the profile does not declare.

**Examples**
- Pure API route → `code-reviewer` only (inline).
- Tax API fix, **profile defines `compliance_scope`** → `code-reviewer` + `compliance-reviewer` + `security-reviewer` (team). *Same diff in a repo with no such profile → `code-reviewer` only.*
- New app UI page → `code-reviewer` + `browser-reviewer` + `mobile-reviewer` + `perf-reviewer` (team; `mobile-reviewer` after `browser-reviewer`).
- Marketing page → `code-reviewer` + `browser-reviewer` + `mobile-reviewer` + `perf-reviewer` + `seo-reviewer`(gated) (team).
- Docs-only change → `code-reviewer` only, scoped to dead links / contradictory instructions (inline).

---

## Phase R2 — Dispatch

**Reviewer-model rule (both paths):** the invariant binds at the **exact model ID** (models.md "Model identity binds at the exact model ID"). `adversarial-validator` is pinned `claude-opus-5-6` in `~/skills/_shared/models.md`. If the producer of the diff ran on `claude-opus-5-6` exactly (inline edits from an Opus 5.6 session, or an Opus-pinned agent), launch the validator with an explicit `model` alias from the models.md review-slot table — the launch param overrides the pin — e.g. `model: "sonnet"`. A producer on a *different version* of the same family (e.g. an interactive session pinned to `claude-opus-5-5`) already differs from the validator's ID — no override needed. **T2 second round:** dispatch `second-voice-reviewer` (pinned to the alt-voice model) with no `model` parameter when the models.md table names the alt-voice. If a named model is unavailable, substitute per models.md; never wait for one. Never run a reviewer on the producer's exact model ID.

**Decision:** count `lenses_selected`.

- **Exactly 1 lens** (always `code-reviewer`) → **run inline**. No team. Run `adversarial-validator` + `/code-review` directly, collect findings, go to R3.
- **≥2 lenses** → **propose a `/teams` team** per `~/skills/teams/SKILL.md` `### /review /teams`:
  - One **read-only** teammate per selected lens (per the `/teams` reviewer convention — reviewers append/report only, never edit code).
  - **No worktrees** (all reviewers are read-only).
  - Teammates may message each other to challenge overlapping findings, then report to the lead.
  - **Print lens count + rough token cost and confirm before spawning** (`/teams` rule: do not spawn until the user confirms). `seo-reviewer` is additionally gated.

If `/teams` is unavailable or the user declines the team, fall back to running the lenses inline, sequentially.

---

## Phase R3 — Synthesis

**1. Self-verification gate (run FIRST, before building the table).** Every finding MUST quote an exact `file:line` that the reviewer has **actually read** — not inferred from a filename, a framework assumption, or "this is usually how X works." For each candidate finding, confirm the reviewer opened that file and the cited line reads as claimed. Any finding that cannot cite a verified `file:line` (or whose cited line does not actually say what the finding claims) is **downgraded to low confidence and suppressed from the main report** — list such items only in a separate "Unverified / low-confidence" note so the reader knows they were considered and dropped. This gate exists to kill framework-assumption false positives (e.g. "this Next.js API must lack auth" asserted without reading the route). No `file:line`, no place in the findings table.

**2. Merge** every surviving (verified) finding into one table (the `/teams` "Review report" deliverable format):

```markdown
| # | Lens | File | Line | Issue | Severity | Recommendation | Blocking? |
|---|------|------|------|-------|----------|----------------|-----------|
```

The `File` + `Line` columns must be the verified `file:line` from the gate above. De-duplicate findings raised by more than one lens. Rank by severity (Critical → High → Medium → Low).

---

## Phase R4 — Triage + heal

1. Hand the merged findings to **`post-validate-triage`** (severity triage, ship/merge gate, plain-language summary, self-heal mandate).
2. If triage emits **`Auto self-heal: RUN`** → run **`/self-heal`** (applies top fixes, re-builds). This is the **only** step in `/review` that writes code.
3. Otherwise → present findings and stop. **Never auto-merge.**

---

## Output template

```
REVIEW_REPORT
target: <PR#142 | branch | HEAD vs <base>>
lenses_run: <comma-sep>
blocking_count: <n>
net_recommendation: ship | fix-first | hold
self_heal: RUN | SKIP
```

Followed by the R3 findings table and a 2–3 sentence plain-language summary (problems found, what's blocking, what's optional).

---

## Constraints (always enforce)

1. **Dispatcher only** — reuse existing reviewer skills + the canonical `post-validate-triage → /self-heal` chain; the only new logic is the R1 scope→lens map and R0 target resolution.
2. **Read-only reviewers** — every spawned reviewer is read-only; the sole write path is the optional R4 `/self-heal`. `/review` never writes product code itself.
3. **`code-reviewer` is mandatory** — always selected; never skipped regardless of scope.
4. **No scope inflation** — select generic lenses only from the R1 table; add a domain lens only when the active project profile declares it (`domain_scopes` + `domain_reviewers`). Never invent reviewers or domain lenses the profile does not define.
5. **Honest target** — resolve the diff against the **merge base** (`git merge-base origin/<base> <ref>`), never the raw base tip (raw tip → phantom deletions); state `merge_base`, `target`, and `files_changed`; flag a mixed/stale tree rather than reviewing it silently.
6. **Verified `file:line` only** — every reported finding must quote an exact `file:line` the reviewer actually read (R3 self-verification gate); unverifiable / framework-assumption findings are downgraded to low confidence and suppressed from the main report.
7. **Token-cost gate** — print lens count + rough cost. In an interactive `/teams` run, confirm before spawning; when the orchestrator fires `/review` as a tier-gate round, the tier policy + usage pacing replace the interactive confirm (state the cost, don't block on a question). `seo-reviewer` always gated.
8. **Cross-model when gating** — a review round that gates a merge never runs on the producer's model; model assignments come from `~/skills/_shared/models.md`, read fresh each run. Merge authority itself lives in `/merge`'s tier gate — `/review` reports, it never merges.

---

## Related

| Doc / skill | Role |
|-------------|------|
| `/plan` (Phase 2) | The plan-side pattern this skill mirrors (`workflow-harness.md` Phase 2 scope-driven roster) |
| `/validate` + `adversarial-validator` | Core of the `code-reviewer` lens (and any domain lens the profile routes through `/validate`) |
| `post-validate-triage` | R4 severity triage + self-heal mandate |
| `/self-heal` | R4 fix application (only when triage says `RUN`) |
| `/teams` (`### /review /teams`) | R2 parallel dispatch (≥2 lenses) |
| plain security audit · `/browse` · `/mobile-audit` · `/qa` · `/benchmark` · `/seo-geo-consultant` | Generic per-lens reviewers (the `/cso` skill is retired — a plain audit request beat it on upstream's own eval) |
| Profile `domain_reviewers` / `compliance_checks` | Domain lenses (e.g. your own `/compliance-check`) — only when the active profile declares them |
| `~/skills/_shared/project-profile.md` | Project-profile schema (`code_paths`, `domain_scopes`, `domain_reviewers`, `compliance_checks`, `doc_paths`); binds scopes + lenses to the current repo |
| `~/skills/_shared/scope-state.md` | SCOPE_STATE field schema (shared with `/plan`) |
| `~/skills/_shared/reviewer-roster.md` | Plan-side reviewer/lens roster (single source for scope → reviewer) |
| `~/skills/_shared/workflow-harness.md` | Phase 4 tail (the autonomous counterpart) |
