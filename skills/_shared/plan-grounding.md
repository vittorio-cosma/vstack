# Shared plan grounding (read-only)

Referenced by **`/plan`**, **`/bullet-proof`** (Phase A), and **`/study`** when drafting checklists. Do not duplicate this block in each skill body.

## Doc router

The concrete docs to read come from the **active project profile's `doc_paths`** (discovered as `<repo>/.claude/project-profile.md`, else `~/skills/_shared/project-profile.default.md`; schema in `~/skills/_shared/project-profile.md`). Load `doc_paths` and pick what matches the task; the steps below are the generic ordering the profile's docs slot into.

1. **Architecture / master-state doc** (the profile's top-level state doc, e.g. `docs/architecture/master-state.md`) — scoped read of the state/decisions/changelog sections first; full file only if ambiguous.
2. **`~/skills/_shared/project-state.md`** — state ladder (`/sync`, `/update-state`, `TODOS.md` deferrals) when planning session closeout or CEO-review deferrals.
3. Domain reads (pick what matches the task, from the profile's `doc_paths`):
   - **Domain / compliance** → the profile's domain docs for any `domain_scopes` the task touches (e.g. the example-monorepo profile routes tax rules, page specs and external connectors — see `~/skills/_shared/project-profile.example-monorepo.md`).
   - **Features & scope / ICP / positioning** → the profile's product/roadmap docs.
   - **User flows** → the profile's user-journey docs.
   - **Styling/layout** → `~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md`, then the profile's design docs (`DESIGN.md`, UI/UX guidelines) it routes to.
   - **Marketing site (`www_scope`)** → the profile's marketing-site design/UX docs (normative scroll/hero laws first, then `DESIGN.md`, then site UI best-practices), per `doc_paths`.
   - **Data/DB** → the profile's architecture + schema/tenant-map docs.

## Do not read (context guard)

Load only the `doc_paths` that match the task's scope; skip docs for scopes the task does not touch unless it explicitly crosses domains. Generic guards:

| Task shape | Skip (unless explicitly in scope) |
|------------|-----------------------------------|
| **Marketing-site UI only (`www_scope`)** | domain/compliance docs, in-app product specs, DB/schema docs |
| **Backend / domain / API (no site UI)** | site UI best-practices, `DESIGN.md`, product-page specs unless a page's UI is in scope |
| **Skills / rules / agent docs chore** | domain/compliance corpus; read the architecture doc's state/changelog sections + files you will edit only |
| **In-app product UI only** | marketing-site `DESIGN.md` unless bridging shared site patterns |

Where a task touches a `domain_scope` the profile defines (e.g. example-monorepo `compliance_scope`), consult that profile's example (`~/skills/_shared/project-profile.example-monorepo.md`) for the specific skip rules its docs imply.

## Doc delta (plan output contract)

Referenced by **`/plan`**, **`/bullet-proof`** (Phase A), **`/implement`**, **`/update-state`**, and **`/validate`**. Do not duplicate this block in each skill body.

- Every **`/plan`** and **`/bullet-proof`** Phase A output includes **`### Doc delta`** immediately after **`### What I read`**.
- Each line: `` `path` — one-line invariant or correction `` (what future agents must not break).
- If no doc changes: **`None — behaviour already documented in <path>`**.
- When any doc file appears in Doc delta, add a **main checklist slice** titled **Documentation hardening** (not only sub-bullets under implementation).
- **Bugfix / regression** plans: Doc delta **must** include the profile's architecture/master-state doc's changelog section with a dated entry citing **introducing commit** + **fix intent**.
- **Normative-spec touchpoints:** when a change touches a doc the active profile flags as a normative spec (e.g. the example-monorepo profile's www homepage hero-scroll law), Doc delta **must** cite that doc and flag any diff that reintroduces its forbidden patterns.
- **`/implement`**: Doc delta from the approved plan is **binding** — complete the Documentation slice before session-complete.
- **`/update-state`**: Reconcile every Doc delta path (updated, or explicit “no change” with reason).
- **Plan defers scope to TODOS:** include **`TODOS.md`** (and **`TODOS-archive.md`** only if moving completed history) in Doc delta when the checklist adds or closes deferred items.

## Checklist quality bar

- Specific, ordered, testable (`npm run build` after implementation slices).
- **Host task lists:** slice titles match bold checklist headings (Cursor TodoWrite or Claude Code equivalent).
- **PIV plans with main slices** that touch product code, UI, migrations, auth, or any domain scope the active profile defines (e.g. filing specs): each **main** slice closes with **`/adversarial-validator`** → **`/post-validate-triage`** → **`/self-heal`** if triage **RUN** → **`/update-state`** when triage succeeds.
- **Policy / docs / skills-rules-only** plans (or labelled **light** by the user): run the validator chain **once** at the end of the checklist, or **skip** when the user has scoped the task as trivial read-only workflow text only — see the **Light Task Rule** in **`~/skills/_shared/workflow-qa-chain.md`** and **`CLAUDE.md`**.

## Shipping: branches, PRs, CI, and migration parity

Use this section whenever a checklist touches **shipping** (merging to the integration/default branch), **migrations**, or **CI / GitHub Actions** contract checks. The **branch names, migration tooling, and compliance/CI checks** come from the active project profile (`default_branch` / `integration_branch`, `migration_paths`, `compliance_checks` — see `~/skills/_shared/project-profile.md`); the rules below are the generic shipping logic those values slot into.

1. **Branching:** Every **`/plan`** emits **`### PR strategy`** with the **exact branch name**, **one PR** (or an explicit **stacked PR** series), and **`push_target:`** expected pushes (typically **1–2** per PR — see **`~/skills/_shared/push-cadence.md`**; absent on legacy plans → default ≤2). Create that branch via **`agent-session.sh`** from the up-to-date parent default branch (`git pull --ff-only origin <default_branch>` on parent, then worktree). **`verify-session-root.sh`** (§0) before commits. Do not mix unrelated features on one branch. **Normative:** **`CLAUDE.md`**, **`WORKTREES.md`**, **`git-shipping-hygiene.md`**. Mixed slices → split into separate branches skill.
2. **Dirty tree:** Before push or PR, agents **must** run **`git status`** + **`git diff`** and **HALT** if scope is mixed (**git-shipping-hygiene.md** §10).
3. **Commits:** Stage **named paths or hunks only** — never `git add -A`. Prefer one PR scope per commit series when practical.
4. **Ship to PR:** Push only per **`~/skills/_shared/push-cadence.md`** (milestone or **`/push`**, not every commit). When a push trigger applies, run **PR reconcile** and `git push -u origin HEAD` — report the PR URL. Skip for commit-only / local-only, mid-slice WIP, or mixed unrelated trees. **`/push`** additionally applies the profile's migrations when needed. **Merge** to the default branch: agents follow **git-shipping-hygiene.md** (merge-readiness, stacked PR updates, post-merge default-branch sync). **`/merge`** is **`integration_branch` → `default_branch`** integration only (per the profile). PRs should pass **required** GitHub checks before merge.
5. **Migrations:** When the diff touches the profile's `migration_paths`, follow that profile's **`migration_paths` + `compliance_checks`** (e.g. the example-monorepo profile uses `~/skills/_shared/migration-remote-sync.md` with Supabase sync/collision scripts). Generic rules that hold regardless of tooling: **each migration version `NNN` must be unique** in the tree (no two files sharing the same numeric prefix); new migrations continue sequential **`NNN_*.sql`** numbering; existing migration filenames are **immutable** (no drive-by renames). **Dual guard for parallel branches:** reserve the next safe **`N`** at branch creation (the profile's next-number tool, called automatically by **`/worktree-new`**, or invoke manually); **PR reconcile** runs the profile's collision guard before push when the diff touches `migration_paths` — fails if any new prefix collides with the default branch or another open PR. **Ship preflight:** before push, confirm push/PR auth per **git-shipping-hygiene.md** Auth blockers — the profile's preflight script when defined (example-monorepo: `ship-preflight.sh` → operator `operator-ship.sh`), else the inline `gh auth status` / `git remote -v` check.
6. **Domain CI / data-parity checks:** When work touches an area the active profile's `compliance_checks` guard (e.g. the example-monorepo profile's doc-parity check), run the profile's specified command and satisfy its CI contract before calling the PR merge-ready. Projects with no such checks skip this step.
7. **Parallel features:** **One branch per feature**. Use **`/worktree-new`** (git worktrees) for simultaneous checkouts, or **stacked PRs** when slice B truly depends on slice A. After each stacked PR merges, merge the default branch into remaining open PR branches before the next merge (**git-shipping-hygiene.md** §6). Do not commit conflicting migration numbers to the default branch; order migrations so every clone applies a linear sequence; use the profile's next-number + collision-guard tools when multiple agents may add migrations.

```mermaid
flowchart LR
  main[main_updated]
  branch[feature_branch]
  commit[commit_scoped]
  pr[pull_request]
  ci[required_checks]
  merge[merge]
  main --> branch
  branch --> commit
  commit --> pr
  pr --> ci
  ci --> merge
  merge --> main
```
