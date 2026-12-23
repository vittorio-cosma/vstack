# Shared: linked-remote migration sync

Referenced by **`/validate`**, **`/self-heal`**, **`/push`**, and **`/db`** — do not duplicate prose in each skill.

## When to run

- Diff touches **`supabase/migrations/`**, or runtime depends on objects from new migrations.
- After **`supabase db push`** to confirm healing.

## Before you create a new migration file

Run **`bash scripts/cursor-skills/next-migration-number.sh`** (read-only; prints the next safe **`NNN`** prefix). **`/worktree-new`** embeds this in **`.worktree-handoff.md`** automatically. Push-time enforcement: **`migration-collision-check.sh`** via **pr-reconcile.md**.

## Deterministic check (preferred)

From repo root:

```bash
bash scripts/cursor-skills/migration-sync-check.sh
```

Interpret **`MIGRATION_SYNC_STATUS`**: `PASS` | `PENDING` | `SKIPPED`.

## Apply pending

| Path | When |
|------|------|
| **Local (linked CLI)** | **`/push`**, **`operator-ship.sh --with-db-push`**, **`/self-heal`** (when triage flagged drift), or **`/db`** after confirmation. Command: **`supabase db push`** (never print secrets). Re-run **`migration-sync-check.sh`** after push. |
| **CI on merge to `main`** | **`.github/workflows/supabase-migrations-push.yml`** when `supabase/migrations/**` lands on **`main`** and GitHub secrets are set — see **`supabase/REMOTE_PUSH.md`**. |

Before local **`db push`**, run the ship-preflight `SHIP_READY` HALT gate in **`~/skills/_shared/git-shipping-hygiene.md`** (Auth blockers section) — agents **HALT** when **`SHIP_READY=0`**.

## Report wording

- **PASS** — Local and Remote aligned on linked project.
- **PENDING ON REMOTE** — list version numbers from script output; often blocking for RPC/middleware.
- **SKIPPED** — CLI missing, not linked, or command failed; manual Dashboard verify required.
