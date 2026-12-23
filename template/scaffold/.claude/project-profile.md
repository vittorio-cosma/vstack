# Vstack project profile — `{{REPO_NAME}}`

The per-repo profile the Vstack orchestrator and its workers read to classify a task's **scope →
risk tier → review/QA requirements**, and to load the right **design canon** for UI work. It
*operationalises* the canonical plan for this repo; where the two ever disagree, the plan wins:
`~/vstack/docs/architecture.md`. The merge tiers here are the same T0/T1/T2 the repo `CLAUDE.md` and
`~/.claude/CLAUDE.md` state.

> **Fill me in.** The tier *law* below is fixed (do not weaken it). The scope → **path** tables are
> placeholders — replace them with this repo's real directories. The money-math / migrations /
> auth set is **always T2**. When path tier and scope intent disagree, take the **higher** tier.

## Repo identity & fence

- **The only writable repo is this one** (`{{REPO_PATH}}`). Every `Edit` / `Write` / `git` /
  file-mutating command targets a path under it. Sibling repos are **read-only** — reads/inspection
  fine, mutation needs explicit per-task operator confirmation first.
- Isolation: one worktree / one branch / one PR per agent; worktrees under `.claude/worktrees/`
  (gitignored, own install). Never share the main tree's index.
- Deploy target: `TODO — e.g. <domain> via the GitHub-integrated Vercel project <name>` (auto-deploys
  `main` on merge).

## Scope → tier map (SCOPE_STATE routing)

Scope is **intent, not just path**: a change that alters how an *authoritative money/critical surface*
is **computed** is T2 even when the edited file sits outside the T2 path set below.

### T2 — money math · migrations · auth/tenant (the law's named set)

> gate green + **≥2 adversarial rounds on two different models** + cross-model consensus (both
> reviewers independently PASS; any blocking finding restarts the round after a fix) + migration
> checklist when applicable + a **verify-on-refresh** task registered before merge.

| Scope | Paths |
| --- | --- |
| money math (the authoritative figures) | `TODO — e.g. lib/billing/**, lib/pricing/**` |
| external money-moving data in (connectors) | `TODO — e.g. lib/connectors/**` (tokens/credentials, OAuth, egress) |
| migrations (RLS / audit / security substrate) | `supabase/migrations/**` — **always T2, under any scope** |
| auth / tenant | `TODO — e.g. lib/auth/**, lib/supabase/**` + any RLS migration |

### T1 — UI · non-money `lib/**` · API surface

> gate green + 1 adversarial round (different model) + design lints for `ui_scope`.

| Scope | Paths |
| --- | --- |
| derived (non-authoritative) libs | `TODO — e.g. lib/reports/**` |
| read-path / presentation libs | `TODO — e.g. lib/dashboard/**` |
| UI / API surface | `app/**` (routes, pages, handlers), `components/**` |

### T0 — docs · copy · tests · chore

> gate green + 1 review round (different model).

`docs/**`, any `*.md`, `__tests__/**` and `*.test.ts(x)`, config/chore edits with no runtime
behaviour change.

### `ui_scope: yes` flag

Any task touching render surfaces (`components/**`, `app/**` screens). Adds, on top of the tier:
load the **design canon** below *before writing any new surface*; the gate's design/brand lints must
pass; QA fires the UI lenses.

## QA tail (orchestrator-fired, scope-selected)

Model-invokable; the orchestrator fires scaled to scope + usage budget — not on trivial diffs, not
operator-gated. For auth/tenant/connector diffs run a **plain security audit of the diff**.

| Scope signal | Lenses |
| --- | --- |
| `ui_scope` | `/ui-review` (preview) + `/mobile-audit` |
| auth / tenant / connector | plain security audit (diff-only; deep for new surfaces) |
| prod-affecting critical surface | authed prod-verify (`/browse`) |
| perf-sensitive | `/benchmark`, `/qa` |

## Design canon (`design_docs` — load for `ui_scope`)

`TODO` — list this repo's design sources in load order (brand token package, brand guidelines,
in-repo design spec, `docs/design/`), plus the pre-surface skills to run.

## Compliance = the gate

The single required check is **`npm run gate`** (`scripts/gate.mjs`): the policy lints → build (the
typecheck) → test run, fail-fast, with a **dirty-tree guard** (uncommitted edits to *tracked* files
withhold the merge-valid verdict). It emits a copy-paste **gate record**; `/merge` refuses to land a
PR without a green record on the current head SHA, posted as a PR comment — that comment IS the audit
trail. No GitHub Actions, no paid checks.

List this repo's gate steps here as you add them to `scripts/gate.mjs`'s `STEPS` array.

## Verify-on-refresh (every T2 merge)

Register a verification task before merging: the next cron/refresh compares the live critical numbers
against expectation; a mismatch pages the alert lane and the orchestrator opens a rollback/fix task.
(N/A only when a T2-pathed PR changes no critical *behaviour* — e.g. a test-only correction — stated
explicitly in the gate record.)

## How this file is used

- **Orchestrator (L0):** classify each task's scope → set its tier → attach the required review
  rounds, migration checklist, QA lenses, and (T2) verify-on-refresh task.
- **Workers (L2):** on `ui_scope`, load the design canon before writing any surface; obey the fence;
  run the gate on the final tree.
- **Reviewers (L3):** never the producer's model; T2 keeps a heavy-tier floor on ≥1 round.
- Model assignments live in `~/skills/_shared/models.md` (agent-governed) — read it each time, never
  assume a static pin.
