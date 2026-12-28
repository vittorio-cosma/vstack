---
name: validate
description: "Attack the latest changes: build, regressions, callers, project checks, migrations. Report only."
disable-model-invocation: true
---

# Validate

Try to prove the change is broken. Use a different model than the one that wrote it.

1. Run the build and tests first. If they fail, report that and stop.
2. Compare the diff with the approved plan and its "Doc delta": missing work, extra work, stale docs.
3. Find every caller of what changed and check that it still holds: types, return shape, side effects.
4. Run the `compliance_checks` in `.claude/project-profile.md`, if any. For migrations, compare local
   and remote with `supabase migration list`.
5. For UI, open the affected pages with `/browse`.
6. Report as `~/skills/_shared/red-team-closeout.md` describes.
