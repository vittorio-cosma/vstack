# Example project profile — example-monorepo

Reference instance for a UK tax-software monorepo (an app and a marketing site) that calls the
regulator's APIs (HMRC, the UK tax authority). **Copy to `<repo>/.claude/project-profile.md`** in that project to reproduce
its exact workflow (HMRC reviewers, Supabase migrations, example-monorepo docs). Schema: [`project-profile.md`](project-profile.md).

- **code_paths:**
  - `ui_scope` ← `apps/app/app/(app)/**`, `apps/app/components/**`
  - `www_scope` ← `apps/www/**`
  - `api_only` ← `apps/app/app/api/**`, `lib/**` (server, no UI/www)
  - `auth_scope` ← Clerk, auth routes, JWT, session, middleware/proxy
  - `ai_scope` ← `lib/ai-*.ts`, prompts
- **domain_scopes:**
  - `compliance_scope` ← HMRC API, MTD, fraud headers, `callRegulatorApi`, VAT, ITSA
  - `migration_scope` ← `supabase/migrations/**`
- **domain_reviewers:**
  - `compliance_scope` → `/compliance-check` (placeholder: write your own domain skill)
  - `compliance_scope` | `ai_scope` | `auth_scope` → plain security pre-review (`/cso` retired)
- **compliance_checks:**
  - HMRC outbound fraud-header audit: `scripts/check-regulator-headers.mjs`
  - migration remote-sync: `scripts/cursor-skills/migration-sync-check.sh` (before/after `supabase db push`)
  - migration collision guard: `scripts/cursor-skills/migration-collision-check.sh`
- **doc_paths:** `docs/architecture/architecture.md`, `docs/architecture/db-tenant-map.md`,
  `docs/architecture/page-specs.md`, `docs/product/**`,
  `reference-tokens-layouts-and-ux-ui-best-practices` (UI/UX rules)
- **migration_paths:** `supabase/migrations/` (Supabase; next-number + collision + sync scripts)
- **default_branch:** `main`
- **integration_branch:** `dev`
- **worktree_root:** `~/example-worktrees/<slug>` (dedicated external root; **not** `.claude/worktrees/`, which
  are runtime partial copies that share the parent `.git`). Override with `--worktrees-root`.
- **session_scripts:** `scripts/cursor-skills/` — `verify-session-root.sh` (session-root gate),
  `agent-session.sh` / `worktree-new.sh` (worktree bootstrap + migration reserve), `next-migration-number.sh`
  + `migration-collision-check.sh` (migration guards), `ship-preflight.sh` + `operator-ship.sh` (push/PR auth
  gate), `verify-remote-branch-deleted.sh` (remote purge). These accelerate the generic git flow; a repo
  without them uses the plain-git fallbacks in `git-shipping-hygiene.md`.
