# Example project profile — example-saas (multi-tenant)

Reference instance for a **multi-tenant SaaS from day one**, Next.js App Router surfaces over Supabase (system of record) with a
tenant-scoping RLS wall. **Copy to `<repo>/.claude/project-profile.md`** to reproduce its workflow
(import-fence lanes, Supabase RLS/pgTAP, design-token gate). Schema: [`project-profile.md`](project-profile.md).

Contrast with [`project-profile.example-monorepo.md`](project-profile.example-monorepo.md): no regulated domain, no
external worktree root, no `cursor-skills` helper scripts — example-saas ships with plain git + Claude
Code worktrees.

- **code_paths:**
  - `ui_scope` ← `app/**` (Next.js App Router routes/pages), `components/**`
  - `www_scope` ← none in-repo (the public marketing site is a separate auth-free project)
  - `api_only` ← `app/api/**`, `lib/**` (server; services, connectors — no UI)
  - `auth_scope` ← Supabase Auth JWT, `lib/auth/**`, per-request RLS clients, middleware
  - `ai_scope` ← `lib/ai/**`, prompts
  - `docs_only` ← `docs/**`, root `*.md`, `.claude/**`
- **domain_scopes:**
  - `tenant_scope` ← the tenant wall: `tenant` column + RESTRICTIVE `tenant = <caller>` RLS, `(tenant, …)` keys,
    the service-role / background-writer binding
  - `lane_scope` ← privileged server code (e.g. `lib/admin/**`, `lib/connectors/**`) fenced by `npm run lint:import-fence`
  - `migration_scope` ← `supabase/migrations/**` (+ pgTAP tests in `supabase/tests/**`)
- **domain_reviewers:**
  - `tenant_scope` | `lane_scope` | `auth_scope` | `ai_scope` → plain security pre-review (tenant-wall / RLS / lane fences — `/cso` retired)
  - `migration_scope` → eng reviewer with the DB migration checklist (timestamp uniqueness, RLS, pgTAP)
- **compliance_checks:**
  - `npm run build` (type-check + compile), `npm run lint`, `npm test` (Vitest)
  - `npm run lint:import-fence` (privileged code — tenant-wall guarantee)
  - `npm run lint:design` (tokens-only colours; every `app/**/page.tsx` declares its `@design-template TN`)
  - `npm run lint:naming` (file-naming/placement over `docs/**` + root `*.md`)
  - `npm run lint:migrations` (migration naming/ordering)
  - `npm run db:test` (pgTAP; the authoritative migration gate — CI `supabase-tests.yml`)
- **doc_paths:** `docs/architecture/foundations.md` (the contract of record — read first),
  `docs/architecture/master-state.md` (links everything; §2–§4 = Active tier), `CLAUDE.md`, `AGENTS.md`,
  `docs/design/` (`design-principles.md` → `design-tokens.md` → `screen-templates.md` — design gate),
  `docs/architecture/naming-and-folder-conventions.md`, `docs/architecture/decisions.md`, `TODOS.md`
- **migration_paths:** `supabase/migrations/` (Supabase; timestamp-prefix `YYYYMMDDHHmmss_<name>.sql`; parallel
  waves must not share a prefix; `npm run db:test` pgTAP is the real executor — no local Docker needed)
- **default_branch:** `main`
- **integration_branch:** `main` (no separate integration branch — feature PRs land straight to `main`)
- **worktree_root:** `.claude/worktrees/` (Claude Code's `EnterWorktree`; no dedicated external root)
- **session_scripts:** none — plain git + the Claude Code worktree tools. No `cursor-skills` scripts in this
  repo; the git/ship skills use the plain-git fallbacks in `git-shipping-hygiene.md`.
