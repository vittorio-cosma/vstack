---
name: self-heal
description: "Applies /validate fixes and re-validates. Auto-chains from post-validate-triage when Auto self-heal: RUN. Use when the user runs /self-heal or grants permission after /validate."
---

# Self-heal (fix + re-validate)

## Goal

Turn the most recent **`/validate`** (or equivalent adversarial-validator) report **and/or** the latest **post-validate-triage** output into actual fixes, then re-run **`/validate`** to confirm the repo is clean. After a successful re-validation when triage mandates closeout, run **`/update-state`** per **`~/skills/_shared/project-state.md`** (including **`TODOS.md`** when deferrals changed).

## Preconditions

**Path A — classic (user-triggered)**

- The most recent assistant output in the conversation is a `/validate` report that ends by asking permission to self-heal.
- The user has now explicitly granted that permission by running `/self-heal` (or saying “yes, self-heal”).

**Path B — triage auto-chain (no separate user `/self-heal`)**

- The assistant is continuing **immediately** after emitting a complete **post-validate-triage** report (see **`~/skills/agents/post-validate-triage.md`**).
- That triage’s **final line** is **`Auto self-heal: RUN`** (not **`Auto self-heal: SKIP`**).

When **Path B** applies, treat triage as **approval to fix**—do not wait for the user to type `/self-heal`.

## Instructions

When **Path A** or **Path B** applies:

1. **Treat this as approval to fix**
   - Do not ask for approval again before making code changes.
   - **Scope boundary:**
     - **Path A:** Use the **top 1–3** fixes proposed in the last **`/validate`** report.
     - **Path B:** Use the **Self-heal bundle** (section **4)** from the triage report as the primary scope (**top 1–3** bullets there); use the triage **Ordered action list** (section **3)** for sequencing and de-duplication when it extends beyond those three items.

2. **Pending migrations on remote (`/db` workflow)**
   - **If** the relevant validator output showed **Migration sync: PASS** or **SKIPPED** (and triage did not flag pending-remote migration work), **skip this entire step** — do not run `supabase db push`.
   - **If** the relevant validator output reported **Migration sync: PENDING ON REMOTE** (or equivalent numbered items), or triage’s ordered actions explicitly require applying existing migrations to the linked remote, treat that as **in scope** for self-heal (even if it was not in the “top 1–3” code fixes).
   - Read **`~/skills/db/SKILL.md`** and **`~/skills/_shared/migration-remote-sync.md`** (credentials from `.env.local`, no secret leakage, confirm before destructive data ops).
   - **Apply only what already exists in `supabase/migrations/`** — do not invent new migration files unless the validate or triage output explicitly required a schema fix that needs a new migration (then add a migration file and still apply via push).
   - From **repo root**, run **`supabase db push`** against the **linked** project to apply pending migrations (additive DDL). This is the normal fix for “Local has version N, Remote blank”.
   - If **`db push` fails** (not linked, auth, drift, or destructive conflict): stop short of guessing; report the error and tell the user to link the project, fix migration history, or apply in Supabase Dashboard for that environment.
   - Re-run **`bash scripts/cursor-skills/migration-sync-check.sh`** and confirm **`MIGRATION_SYNC_STATUS=PASS`** before claiming the migration gap is fixed.
   - **Multi-environment note:** `db push` targets **one** linked remote; staging/production may each need a separate apply — call that out in the self-heal summary if relevant.

3. **Self-heal (apply code/docs fixes)**
   - Implement the remaining fixes incrementally, staying inside repo rules (`.cursorrules`). For **UI, tokens, themes, or layout** fixes, re-check **`~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md`** and the product guideline sections it routes to before claiming parity with design law.
   - If fixes touch **migrations**, **tenant-scoped tables**, or **`organisation_id`**: read **`docs/architecture/db-tenant-map.md`** and **update it** if you add/rename scoped tables.
   - After each substantive fix, ensure TypeScript and lint issues introduced by your changes are resolved.

4. **Build gate**
   - Run `npm run build`.
   - If it fails, fix the build issues and run `npm run build` again until it passes.

5. **Re-run validation (double-check)**
   - Immediately run the full `/validate` workflow again against the updated codebase.
   - Output the same `/validate` sections (including **Migration sync** when migrations are in scope, **Build result**, **Red team report**, etc.).
   - Add a final section to the end of this second `/validate` output:
     - **“Self-heal decision”**: Decide whether the self-healing process was good enough to move forward, or whether another self-healing loop is necessary.
     - If **good enough**: state “good enough to move forward”, commit and list any remaining non-blocking nits (if any).
     - If **another loop is needed**: state “another self-healing loop is necessary”, list the top 1–3 fixes to do next; if **Path B** is still in effect (another triage with **Auto self-heal: RUN**), chain again without asking for a separate user `/self-heal`; otherwise ask for permission to self-heal again per **`/validate`**.
     - Enforce strict quality standards. Prioritize immediate remediation over postponing fixes.

## Output template

### Self-heal summary
- **Fixes applied**: <1–3 bullets; include **`supabase db push`** + verified **`supabase migration list`** if migration drift was healed>
- **Risk notes**: <anything that could still be risky>

### Re-validation (post self-heal)
<paste the `/validate` output sections here>
