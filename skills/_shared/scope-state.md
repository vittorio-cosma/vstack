# SCOPE_STATE — canonical scope-classification schema

**(formerly `PLAN_STATE` / `REVIEW_STATE` — unified into one schema; both old names are retired.)**

Single source of truth for the scope-classification block shared by the plan side and the code-review side. One schema, one name: **`SCOPE_STATE`**.

**Emitted by:**
- `/plan` **Phase 0** (scope classification, see `~/skills/plan/SKILL.md`) — populates the scope booleans + `reviewers_needed`; the diff-target fields (`target`, `merge_base`, `files_changed`, `lenses_selected`) are left unset / `n/a` at plan time.
- `/review` **R0** (target resolution + scope classification, see `~/skills/review/SKILL.md`) — populates the diff-target fields + `lenses_selected` + the scope booleans; `plan_source`, `reviewers_needed`, and the plan-only scope fields may be left unset / `n/a` at review time.

**Consumed by:**
- **plan reviewers** (`plan-agent`, `plan-review-agent`, the `/plan /teams` roster) — read the scope booleans + `reviewers_needed`.
- **`/implement` Phase 4** (pipeline tail, see `~/skills/_shared/workflow-harness.md`) — reads the scope booleans to decide which tail steps fire.
- **`/review` lens selection** (R1) — reads the scope booleans to pick `lenses_selected`.

Both sides share one vocabulary: the same field name means the same thing whether it was set by `/plan` or `/review`. Not every emitter fills every field — an emitter leaves fields it does not use unset (or `n/a`); no consumer should assume a plan-only or review-only field is present when the block came from the other side.

**Project binding:** the field *names* below are fixed, but the paths/keywords that make each flag `yes` come from the **active project profile** — its `code_paths` (generic scopes like `ui_scope`, `www_scope`, `api_only`, `auth_scope`, `ai_scope`, `docs_only`) and its `domain_scopes` (project-specific flags like `compliance_scope`, `migration_scope`). See `~/skills/_shared/project-profile.md` (discovered as `<repo>/.claude/project-profile.md`, else `~/skills/_shared/project-profile.default.md`). A **domain scope** absent from the active profile is always `no`.

---

## Schema

```
SCOPE_STATE
plan_source: chat|plan_file|none   — where the plan came from (plan side; n/a for /review)
target: <PR#142 | branch feat/x | current HEAD vs main | n/a>   — what is under review (review side; n/a for /plan)
merge_base: <sha | n/a>            — merge-base SHA of the reviewed diff (review side)
files_changed: <n | n/a>           — count of files in the reviewed diff (review side)
ui_scope: yes|no        — front-end / UI changes, per profile `code_paths.ui_scope`
www_scope: yes|no       — public marketing-site changes, per profile `code_paths.www_scope`
compliance_scope: yes|no      — DOMAIN scope; yes only if the active profile defines `compliance_scope` in `domain_scopes` and its globs/keywords match (else always no)
ai_scope: yes|no        — AI/LLM/prompt code, per profile `code_paths.ai_scope`
auth_scope: yes|no      — auth / middleware / session / JWT, per profile `code_paths.auth_scope`
dx_scope: yes|no        — ~/skills/, ~/skills/agents/, CLAUDE.md / AGENTS.md, .claude/ — dev-experience/tooling (plan side)
migration_scope: yes|no — DOMAIN scope; yes only if the active profile defines `migration_scope` in `domain_scopes` (else always no)
email_scope: yes|no     — DOMAIN scope; yes only if the active profile defines `email_scope` in `domain_scopes` (else always no)
api_only: yes|no        — only server code (no UI, no www), per profile `code_paths.api_only` (plan side)
docs_only: yes|no       — only docs / CLAUDE.md / AGENTS.md / .claude/, per profile `code_paths.docs_only` (no product code)
strategy_change: yes|no — new product feature category, ICP, positioning, GTM (plan side)
reviewers_needed: <comma-sep list from ~/skills/_shared/reviewer-roster.md>   — plan-side roster
lenses_selected: <comma-sep list from ~/skills/review/SKILL.md R1>            — review-side lenses
teams_mode: yes|no      — set yes when /teams modifier present (review side additionally: AND ≥2 lenses/reviewers)
```

### Field origin (for continuity)

| Field | Was in PLAN_STATE | Was in REVIEW_STATE |
|-------|:-:|:-:|
| `plan_source` | ✓ | |
| `target` | | ✓ |
| `merge_base` | | ✓ |
| `files_changed` | | ✓ |
| `ui_scope` | ✓ | ✓ |
| `www_scope` | ✓ | ✓ |
| `compliance_scope` | ✓ | ✓ |
| `ai_scope` | ✓ | ✓ |
| `auth_scope` | ✓ | ✓ |
| `dx_scope` | ✓ | *(newly available on review side)* |
| `migration_scope` | ✓ | ✓ |
| `email_scope` | ✓ | *(newly available on review side)* |
| `api_only` | ✓ | *(newly available on review side)* |
| `docs_only` | ✓ | ✓ |
| `strategy_change` | ✓ | *(newly available on review side)* |
| `reviewers_needed` | ✓ | |
| `lenses_selected` | | ✓ |
| `teams_mode` | ✓ | ✓ |

`REVIEW_STATE` previously dropped `dx_scope`, `email_scope`, `api_only`, and `strategy_change`. Under the unified `SCOPE_STATE` schema these fields are available to `/review` too (lens selection is unchanged — it still keys off the same fields it always read; it merely gains access to the previously-dropped ones).
