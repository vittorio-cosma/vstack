---
name: db
description: "Query, migrate, backfill or repair a Supabase database with the credentials in .env.local."
---

# Database work

1. Read the project's data-model doc (`.claude/project-profile.md` names it) and the migrations for
   the tables involved. Confirm which project and which tenant you are pointed at.
2. Load credentials from `.env.local`. Never print them, and never put the service role key in client
   code or a `NEXT_PUBLIC_*` variable.
3. Go in order: look, count or sample what would change, change, check again. Batch large updates and
   make them safe to run twice.
4. Ask before anything you cannot undo: `DELETE`, `TRUNCATE`, dropping, overwriting.
5. Schema changes are migration files, not ad hoc SQL: see "Migrations" in
   `~/skills/_shared/git-shipping-hygiene.md`.

Report the tables, what ran, rows before and after, and any remaining risk. No secrets.
