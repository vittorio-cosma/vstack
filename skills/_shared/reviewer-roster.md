# Reviewer roster — single source of truth

Canonical definition of **which reviewer fires for which scope**, the **trigger predicate**, the **skill each reviewer invokes**, and the **sequential execution order**. All `/plan`, `/teams`, and agent files reference this file instead of re-listing the roster. Do not duplicate these tables elsewhere — point at this file.

Reviewers are selected from `SCOPE_STATE` (produced by `/plan` Phase 0, see `~/skills/plan/SKILL.md`; schema in `~/skills/_shared/scope-state.md`). The roster has two groups: **generic reviewers** (below, always available) and **domain reviewers** supplied by the active project profile's `domain_reviewers` (see `~/skills/_shared/project-profile.md`). **Omit any reviewer whose trigger is not met**, and — for domain reviewers — omit entirely when the active profile defines none.

---

## Group 1 — generic reviewers (always available)

| Reviewer | Trigger condition | Skill it invokes |
|----------|-------------------|------------------|
| `ceo-reviewer` | `ui_scope` OR `www_scope` OR `strategy_change` | `/plan-ceo-review` |
| `design-reviewer` | `ui_scope` OR `www_scope` | `/plan-design-review` |
| `devex-reviewer` | `dx_scope` | `/plan-devex-review` |
| `seo-reviewer` | `www_scope` | `/seo-geo-consultant` **(optional — skill not installed; SKIP unless `/seo-geo-consultant` exists)** |
| `eng-reviewer` | **ALWAYS** (never skipped) | `/plan-eng-review` |

Notes:
- **`eng-reviewer` is mandatory** — always selected regardless of scope; never skip it.
- **`seo-reviewer` is skip-if-absent.** The `/seo-geo-consultant` skill is **not installed** anywhere. Do **not** dispatch it: if the skill file is absent, SKIP the reviewer silently (this is a normal SKIP, **not** a missing-file ESCALATION). Only spawn it if `/seo-geo-consultant` is actually present on disk. Its `www_scope` trigger stays defined here so the reviewer becomes active the moment the skill is installed.
- **`devex-reviewer` → `/plan-devex-review` is installed and active** (at `~/skills/plan-devex-review/SKILL.md`).
- Trigger reconciliation: where earlier copies disagreed, this table follows `~/skills/plan/SKILL.md`. (Only `devex-reviewer`'s invoked skill was normalised — from the bare `plan-devex-review` pack name to the `/plan-devex-review` slash form — with no change to when it fires.)

## Group 2 — domain reviewers (supplied by the active project profile)

Extra reviewers added to the roster when a **domain scope** fires, per the active project profile's `domain_reviewers` (see `~/skills/_shared/project-profile.md`). A project with **no** profile (or a profile with no `domain_reviewers`) adds nothing here.

Example — the **example-monorepo** profile (`~/skills/_shared/project-profile.example-monorepo.md`) adds:

| Reviewer | Trigger condition | Skill it invokes |
|----------|-------------------|------------------|
| `compliance-reviewer` | `compliance_scope` | `/compliance-check` *(placeholder: supply your own)* |
| `security-pre-reviewer` | `compliance_scope` OR `ai_scope` OR `auth_scope` | plain security pre-review (plan-stage read — `/cso` retired) |

### Worked examples

- **Pure backend / `api_only: yes`** → `eng-reviewer` only. No design, no CEO.
- **New UI page (`ui_scope: yes`)** → `eng-reviewer`, `ceo-reviewer`, `design-reviewer`.
- **Marketing page (`www_scope: yes`)** → `eng-reviewer`, `ceo-reviewer`, `design-reviewer`, `seo-reviewer` *(gated — only if skill installed)*.
- **Domain example (example-monorepo `compliance_scope: yes`)** → `eng-reviewer` plus the profile's domain reviewers `compliance-reviewer`, `security-pre-reviewer`.

---

## Sequential execution order

When reviews run sequentially, dispatch reviewers in this order (omit any not in `reviewers_needed`):

```
[domain / compliance / security reviewers] → ceo-reviewer → design-reviewer → eng-reviewer → devex-reviewer
```

The leading band is the active profile's `domain_reviewers` (e.g. for the example-monorepo profile: `compliance-reviewer → security-pre-reviewer`); it is empty when the project has no profile or no domain reviewers.

*(seo-reviewer, when present and triggered, runs alongside the design/ceo band; it is skipped entirely when the skill is absent.)*

**Rationale:** domain, compliance, and security reviewers run **first** so the architect and designer can incorporate their constraints; **`eng-reviewer` runs last** so it reviews with the fullest picture. Each review updates the plan file, and the next reviewer reads the updated version.

---

## Modes: sequential vs parallel

**Default mode is chosen by reviewer count:** when `reviewers_needed` has **3 or more** reviewers, the default is **parallel** (`/teams`); with **fewer than 3**, the default is **sequential**. The user overrides either way — adding `/teams` always forces parallel; a bare `/plan` still lets the user request sequential explicitly.

- **Sequential — default for <3 reviewers (or user-forced).** `plan-agent` (`~/skills/agents/plan-agent.md`) runs `plan-review-agent` once per reviewer in the order above. Each review updates the plan file before the next reviewer reads it.
- **Parallel — default for ≥3 reviewers (or `/plan /teams`).** The `/teams` lead (`~/skills/teams/SKILL.md`, `### /plan /teams` combo) spawns one read-only teammate per reviewer in `reviewers_needed`, all at once. Reviewers challenge each other via mailbox; the lead synthesises into one `REVIEW_COMPLETE`. No worktrees (all reviewers are read-only).
  - **Tradeoff:** parallel reviewers do NOT see each other's plan-file edits (they exchange findings via mailbox), so the sequential "compliance/security constraints feed the architect via the updated plan file" ordering is relaxed — constraints still travel, but as messages rather than plan-file edits the next reviewer reads.

**The roster is identical across modes — only the execution mode changes.** In both modes, `seo-reviewer` is skipped when `/seo-geo-consultant` is not installed.
