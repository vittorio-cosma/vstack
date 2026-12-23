---
name: db
description: "Supabase DB operator: query, migrate, backfill, repair using .env.local credentials. Use when the user runs /db or asks to work with database data or schema."
---

# /db Supabase Database Operator

## Required reads (tenant / schema work)

Before queries, migrations, backfills, or fixes that touch **tenant-scoped tables** or the repo's tenant key, read the **active project profile's** DB/tenant + architecture docs (its `doc_paths`; see **`~/skills/_shared/project-profile.md`**). **The two reads below are the example-monorepo profile's worked example** — substitute your profile's docs (e.g. example-saas: `docs/architecture/master-state.md` + the tenant-wall invariants in `CLAUDE.md`/`AGENTS.md`, `docs/architecture/decisions.md`):

1. **`docs/architecture/db-tenant-map.md`** — which tables use **text vs uuid** tenant keys, FKs, dual stores, retention behaviour.
2. **`docs/architecture/architecture.md` § 0** — **Account / Person / Company**.

If you add a new **tenant-scoped** table in a migration, update the profile's DB/tenant-map doc in the same change set.

## Purpose

Use this skill to execute Supabase database work end-to-end (read, write, schema, and data operations) with project credentials from `.env.local`.

## Trigger

Apply this skill when:
- The user runs `/db`
- The user asks to query or modify Supabase data
- The user asks to run migrations, backfills, or data repair tasks

## Non-Negotiable Rules

1. Load credentials from `.env.local` only.
2. Never print or expose secrets in responses.
3. Never put service role keys into client code or `NEXT_PUBLIC_*`.
4. Use Supabase JS client (no Prisma/Drizzle/ORM).
5. Ask for explicit confirmation before destructive operations:
   - `DELETE`, `TRUNCATE`, dropping tables/columns, irreversible data rewrites.
6. For changes that affect data integrity, do a safe sequence:
   - inspect -> dry-run/select sample -> execute -> verify.

## Standard Workflow

Copy this checklist and keep it updated while working:

```markdown
DB Task Progress:
- [ ] Understand requested DB change/query
- [ ] Read the profile's DB/tenant + architecture docs (example-monorepo example: **`docs/architecture/db-tenant-map.md`** + **`docs/architecture/architecture.md` § 0**) when work is tenant-scoped or touches the repo's tenant key / identity model
- [ ] When applying migrations, run the profile's migration guards if defined (example-monorepo `session_scripts`: **`migration-sync-check.sh`** before/after the DB push — see **`~/skills/_shared/migration-remote-sync.md`**); a repo without them relies on its migration CI (e.g. example-saas's `npm run db:test` pgTAP gate)
- [ ] Before adding a new migration file, reserve the next safe number and check for collisions — the profile's scripts when defined (example-monorepo: **`next-migration-number.sh`** / **`migration-collision-check.sh`**, see **pr-reconcile.md**), else inspect the migrations dir and pick a unique, sequential prefix/timestamp manually
- [ ] Load env credentials from `.env.local` (without exposing values)
- [ ] Validate target org/user/scope
- [ ] Run read/diagnostic query first
- [ ] Execute change (if approved)
- [ ] Verify result with follow-up query
- [ ] Summarize what changed and any residual risk
```

## Execution Pattern

1. **Read context first**
   - Confirm exact target tables/rows and expected outcome.
   - For tenant-scoped work, read the profile's DB/tenant + architecture docs so you use the repo's own identity/tenant vocabulary and key conventions (example-monorepo example: **`db-tenant-map.md`** + **`architecture.md` § 0** → **Account / Person / Company**, and whether **`organisation_id`** is **text vs uuid** per table; example-saas example: the `tenant` column + RESTRICTIVE RLS wall per `AGENTS.md`/the decision log).
   - Check existing schema in `supabase/migrations/` when relevant.

2. **Connect using env credentials**
   - Use server-side code/commands only.
   - Use `SUPABASE_SERVICE_ROLE_KEY` for server/admin operations.
   - Keep keys out of logs and responses.

3. **Run operations safely**
   - Prefer idempotent updates.
   - Batch large updates.
   - Capture before/after counts.

4. **Verify**
   - Re-query affected rows.
   - Confirm no unintended records changed.

5. **Report**
   - State what was executed, what changed, and validation evidence.
   - If anything is risky or partial, state it clearly.

## Response Format

When completing `/db` tasks, respond with:

- **Scope**: tables/records targeted
- **Actions**: queries or operations performed (high-level, no secrets)
- **Result**: rows impacted and verification checks
- **Next step**: follow-up recommendation (if any)

