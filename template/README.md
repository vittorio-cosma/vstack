# Vstack project template

A scaffold so **new projects start whole** under Vstack —
the orchestration system where agents decide task weight, fire QA, and merge their own PRs through a
local tier gate (no GitHub Actions, no paid checks, subscription compute only).

> This is the `template/` directory of the Vstack repo (`vittorio-cosma/vstack`), consumed locally
> from `~/vstack/template`. Another operator would repoint the `~/vstack` clone to their own copy.

This directory is **not** a product. It is the starting tree every new Vstack project copies in on day one:
the per-repo profile, the permissions fence, the local gate, a `CLAUDE.md` skeleton, and empty
`master-state.md` / `TODOS.md` state seeds. Run `bootstrap.sh`, fill the placeholders, and
the new repo is wired into Vstack before the first line of product code.

## What you get

Everything under `scaffold/` is dropped at the new repo's root:

| Path | What it is |
| --- | --- |
| `CLAUDE.md` | The repo's operating law — repo-scope fence + the Vstack tier summary. `@AGENTS.md` import. |
| `AGENTS.md` | Placeholder (Next.js regenerates it via `next dev`; others edit or drop the import). |
| `.claude/project-profile.md` | The scope → **tier** (T0/T1/T2) → review/QA map the orchestrator reads. **Fill in your paths.** |
| `.claude/settings.json` | The agent-merge-era permissions fence (force-push / repo-delete / prod-deploy denied). Reusable as-is. |
| `.claude/README.md` | How the global **CCPM skill** is wired (symlink, not vendored). |
| `scripts/gate.mjs` | The `npm run gate` entrypoint: policy lints → build (typecheck) → tests, fail-fast, with a dirty-tree guard and a copy-paste **gate record**. |
| `docs/package-gate-wiring.md` | The `package.json` `scripts` block to merge in. |
| `master-state.md` / `TODOS.md` / `TODOS-archive.md` | Empty state seeds with the section skeletons. |

## Bootstrap a new project

```sh
# from anywhere; TARGET is the new/empty repo root, NAME is its short slug
bash ~/vstack/template/bootstrap.sh <TARGET_DIR> <REPO_NAME>
```

`bootstrap.sh` is idempotent and non-destructive: it refuses to clobber existing scaffold files unless
you pass `--force`. It copies `scaffold/.` into the target, substitutes `{{REPO_NAME}}` / `{{REPO_PATH}}`,
and prints the three manual follow-ups it cannot safely do for you:

1. **Wire the CCPM skill** — it is a *global* skill, installed once per machine as a symlink
   (`~/.claude/skills/ccpm → ~/vstack/orchestrator/ccpm`), not vendored per-project. `bash ~/vstack/install.sh`
   creates it (with the skill and agent links); `bootstrap.sh --link-ccpm` creates just this one link.
2. **Merge the gate wiring** into `package.json` (see `docs/package-gate-wiring.md`) and add the
   project-specific policy lints to `scripts/gate.mjs`'s `STEPS` array.
3. **Customise `.claude/project-profile.md`** — map your real `lib/**` paths onto the T0/T1/T2 tiers
   (the money-math / migrations / auth set is **always T2**; the structure is filled, the paths are yours).

## The tier law (fixed — do not edit per project)

- **T0** docs / copy / tests / chore: gate green + **1 cross-model review**.
- **T1** UI / non-money lib / API surface: gate green + **1 adversarial round** on a different model.
- **T2** money math, `supabase/migrations/**`, auth/tenant: gate green + **≥2 adversarial rounds on two
  different models** + cross-model consensus + a **verify-on-refresh** task registered before merge.

A reviewer **never** runs on the producer's model; T2 keeps a heavy-tier floor; the orchestrator runs on
the highest available model. Scope is **intent, not just path** — higher tier wins. Canonical plan:
`~/vstack/docs/architecture.md` (reference it; do not copy it into the project).

## Keeping the template current

The gate script, profile structure, and settings fence are distilled from real use in a
reference project. When that wiring changes materially, update `scaffold/` here so new
projects inherit the current shape. The CCPM skill is **never** copied in — it lives in
`~/vstack/orchestrator/ccpm` and is consumed by symlink, so it cannot drift.
