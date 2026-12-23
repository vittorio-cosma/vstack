# Project profile — how skills adapt to the current project

The core skills (`/plan`, `/review`, `/validate`, `/study`, `/update-state`, `/implement`) are
**generic**. Everything project-specific — code paths, scope rules, domain reviewers, compliance
checks, doc locations, DB/migrations — comes from a **project profile**, so the same skills work
in any repo without talking about the wrong app.

## Discovery (first match wins)
1. `<repo>/.claude/project-profile.md` — the current project's profile (preferred).
2. `~/skills/_shared/project-profile.default.md` — generic fallback when the repo has none.

When a skill needs a project-specific value, it reads the active profile. If a field is missing,
use the default's value (usually "none" / auto-detect).

## Fields
- **code_paths** — globs that map to `SCOPE_STATE` flags (drives scope classification):
  `ui_scope`, `www_scope`, `api_only`, `auth_scope`, `ai_scope`, `docs_only` ← project globs.
- **domain_scopes** — extra project-specific scope flags beyond the generic set
  (e.g. `compliance_scope ← <globs/keywords>`). Optional; default: none.
- **domain_reviewers** — reviewers added to the generic roster when a domain scope fires
  (e.g. `compliance_scope → /compliance-check`). See `reviewer-roster.md`.
- **compliance_checks** — project-specific `/validate` steps (command + what it asserts).
  Default: none (generic validate = build, tests, regression hunt, blast-radius).
- **doc_paths** — architecture/product/spec docs to load in the docs-router
  (`/study`, `/plan` grounding). Default: README, docs/**, ARCHITECTURE.md.
- **migration_paths** — DB migration dir + tooling if any (Supabase/Prisma/Drizzle). Default: auto-detect.
- **default_branch / integration_branch** — e.g. `main` / `dev`. Default: `main` / `main`.
- **worktree_root** — where isolated feature worktrees live for this repo (e.g. `~/<project>-worktrees/`
  or Claude Code's `.claude/worktrees/`). Default: `.claude/worktrees/` (Claude Code) — a repo with a
  dedicated external root names it here. Skills read this instead of hardcoding a path.
- **session_scripts** — optional repo-provided helper scripts the git/ship skills *accelerate* with when
  present (session-root gate, agent-session bootstrap, migration next-number/collision, ship preflight,
  remote-branch verify). Default: **none** — when a script is not listed, the skill runs the equivalent
  plain-git logic inline (documented in `git-shipping-hygiene.md`). Skills must never hard-fail because a
  repo lacks these scripts; treat them as optimisations, not preconditions.

## For skill authors
Where a skill would hardcode a project value (an `apps/app/...` path, a compliance check, a
`docs/architecture/<app>-*` reference), reference the profile field instead — e.g.
*"…classify scope per the active project profile's `code_paths`…"*,
*"…run the profile's `compliance_checks`…"*, *"…load the profile's `doc_paths`…"*.
Keep the generic logic in the skill; keep the specifics in the profile.
`skills-lint` has no opinion on profiles, but keeping domain values out of core skills is the goal.

Related: [`project-profile.default.md`](project-profile.default.md) (generic),
[`project-profile.example-monorepo.md`](project-profile.example-monorepo.md) (UK tax-software monorepo — HMRC
domain, Supabase migrations, monorepo with external worktree root + `cursor-skills` scripts),
[`project-profile.example-saas.md`](project-profile.example-saas.md) (multi-tenant SaaS
— Supabase RLS, `.claude/worktrees/`, plain-git shipping, no repo helper scripts).
