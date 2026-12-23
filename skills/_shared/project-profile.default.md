# Default project profile (generic fallback)

Used when a repo has no `<repo>/.claude/project-profile.md`. Domain-agnostic — makes the core
skills work in any codebase without inventing domain specifics. Schema: [`project-profile.md`](project-profile.md).

- **code_paths:**
  - `ui_scope` ← `app/**`, `src/app/**`, `src/**/components/**`, `components/**` (front-end / UI)
  - `www_scope` ← `www/**`, `marketing/**`, `site/**` (public marketing site, if separate)
  - `api_only` ← `app/api/**`, `src/server/**`, `lib/**`, `server/**` (server code, no UI)
  - `auth_scope` ← files touching auth / middleware / session / JWT
  - `ai_scope` ← files touching `lib/ai*`, prompts, model/LLM calls
  - `docs_only` ← `docs/**`, `*.md`, `.claude/**`
- **domain_scopes:** none
- **domain_reviewers:** none — generic roster only (eng always; ceo/design on `ui_scope`/`www_scope`;
  cso/security on `auth_scope`/`ai_scope`).
- **compliance_checks:** none — generic `/validate` = build, run tests, regression hunt, blast-radius review.
- **doc_paths:** `README.md`, `docs/**`, `ARCHITECTURE.md`, `CLAUDE.md` / `AGENTS.md`.
- **migration_paths:** auto-detect — use `prisma/migrations/`, `supabase/migrations/`, or `drizzle/` if present; else none.
- **default_branch:** `main`
- **integration_branch:** `main` (no separate integration branch by default)
- **worktree_root:** `.claude/worktrees/` (Claude Code's built-in isolated checkouts) — no external root by default.
- **session_scripts:** none — the git/ship skills run plain-git logic inline (session-root gate, branch
  creation, migration numbering, ship preflight, remote-branch verify). No repo helper scripts assumed.
