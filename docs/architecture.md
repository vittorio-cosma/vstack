# Vstack — architecture

Canonical since 2026-12-22 · Vittorio Cosma

**Vstack** is my personal development system for Claude Code: an orchestrator built on
[CCPM](https://github.com/automazeio/ccpm), the skill arsenal, a subagent tier, two meta-agents,
and a project template. This document is the system's law. A project that uses Vstack keeps only
its own specifics (its gate lints, its scope → tier map) in its own repo and points here for the
rest.

Operating principles (locked by the operator):

1. **Agents are autonomous end-to-end** — they plan, build, review, and **merge**, including
   money-math changes. Safety comes from *layered checks*, not from a human merge gate: the more
   important the topic, the stricter the review (multiple rounds of adversarial validation on
   different models). The operator's role moves post-merge: verification on the next data
   refresh, corrections, and direction.
2. **One interface: the orchestrator.** The operator talks only to the main orchestrator. It
   serves a clear overview (roadmap/gantt) and precise TLDRs — exhaustive on request.
3. **Subscription-only compute.** Everything runs on the Claude subscription via Claude Code
   sessions. **NEVER use the Anthropic API billed separately from the subscription** — no
   `ANTHROPIC_API_KEY` anywhere in Vstack.
4. **No paid GitHub features, no quota-burning free tiers.** PR checks run locally from the
   terminal, driven by agents; results are posted to the PR for audit.
5. **Models are stacked by layer, governed by an agent.** Run cheap, escalate when needed,
   orchestrate on the best available; every review uses a *different* model than the producer.

The stack has three names only: **Vstack** (the system), **skills** (the arsenal), **agents**
(the workers and meta-roles).

## Where everything lives

One repo, `vittorio-cosma/vstack`, cloned at `~/vstack`:

| Path | What it is |
| --- | --- |
| `orchestrator/ccpm/` | The L0 orchestrator skill (CCPM-derived; MIT licence kept alongside it). |
| `skills/` | The skill arsenal (L1), the shared contracts in `skills/_shared/` (including the live model policy `models.md`), the subagent definitions in `skills/agents/`, and the tools in `skills/bin/`. |
| `template/` | The scaffold a new project copies in on day one (`template/bootstrap.sh`). |
| `docs/architecture.md` | This file. |
| `install.sh` | Wires a machine: links `~/skills`, the global skills, the orchestrator skill, and the agents. |

Machine wiring (all symlinks, created by `install.sh`):

- `~/skills` → `~/vstack/skills`. Every skill and agent refers to shared files as
  `~/skills/...`; that path is the stable address and must keep resolving.
- `~/.claude/skills/<name>` → `~/skills/<name>` for each globally exposed skill
  (the set is listed in `skills/global-skills.txt`).
- `~/.claude/skills/ccpm` → `~/vstack/orchestrator/ccpm`.
- `~/.claude/agents/<name>.md` → `~/skills/agents/<name>.md`.

Projects consume Vstack by these links — nothing from this repo is vendored into a project.
This document is the law. To have every session read it, add a short summary under a "Vstack law"
heading in your own `~/.claude/CLAUDE.md`; other files here refer to that section. It is not
created by `install.sh`.

## Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│ L0 — ORCHESTRATOR (orchestrator/ccpm)                model: OPUS/SONNET│
│   single human interface · PRD → epic → tasks · routing · task-weight  │
│   classification · roadmap/gantt + TLDRs · usage pacing · QA decisions │
├────────────────────────────────────────────────────────────────────────┤
│ TRACK LEADS (only when several tracks run at once)    model: HEAVY     │
│   one sub-orchestrator per track: plans its epic, runs its L2 and L3   │
├────────────────────────────────────────────────────────────────────────┤
│ meta-agents (report to L0):                                            │
│   model-policy agent · learning agent                                  │
├────────────────────────────────────────────────────────────────────────┤
│ L1 — SKILL ARSENAL (skills/)                         (no model: tools) │
│   harness + design chain + QA tail, ALL model-invokable —              │
│   weapons any agent can wield                                          │
├────────────────────────────────────────────────────────────────────────┤
│ L2 — WORKER AGENTS                      model: CHEAPEST-CAPABLE, with  │
│   parallel, isolated: one worktree + one branch + one PR each;         │
│   escalation ladder cheap → mid → heavy when a task defeats the tier   │
├────────────────────────────────────────────────────────────────────────┤
│ L3 — REVIEW & VALIDATION                model: DIFFERENT from producer │
│   risk-tiered adversarial rounds; cross-model by rule; merge authority │
│   exercised by agents via the gate                                     │
└────────────────────────────────────────────────────────────────────────┘
```

| Layer | Role | Model rule |
| --- | --- | --- |
| L0 orchestrator | Decomposition, routing, pacing, reporting | **Opus or Sonnet**; Fable is called in for single hard questions |
| Track leads | Plan and run one track each, up to a merge-ready PR | heavy tier |
| Meta | model-policy agent, learning agent | mid tier; the policy agent may self-escalate for analyses |
| L2 workers | implementation, docs, mechanical work | **Cheapest that truly solves the task**, escalate on failure; money-path implementation is pinned to the heavy tier |
| L3 reviewers | adversarial validation, triage, cross-checks | **Never the producer's model** |

Exact model IDs are never written here. They live in `~/skills/_shared/models.md`, which is live
policy: read it each time, never assume an assignment. Per-agent and per-process overrides are
always possible — the policy is a default ladder, not a cage.

## The orchestrator

`orchestrator/ccpm/` started as the `automazeio/ccpm` skill and is now ours. It is the
orchestration spine, not a sidecar:

- **Work decomposition:** "I want to build X" → PRD (`.claude/prds/`) → technical epic → task
  files → GitHub epic issue + sub-issues (`gh-sub-issue` extension) → parallel agents launched.
- **Several tasks at once:** L0 splits the request into tracks and starts one `track-lead` per track, all
  planning at the same time. `fleet-plan.py` then compares the plans and prints launch waves, and L0
  settles any clash before code is written. Leads run their own workers and reviewers; L0 keeps the user,
  the shared budget and the merges, which happen one at a time. Contract: `ccpm/references/fleet.md`.
- **Our pipeline replaces CCPM's generic finish step:** a worker implements in its worktree,
  pushes a PR, the L3 review rounds run, and the **agent merges through the gate** (see Merge
  authority). `/plan` reviews, the QA chain, and `/update-state` reconciliation are task-lifecycle
  steps.
- **State spine:** epics/issues track *work in flight*. `master-state.md` (what shipped / what is
  broken) and `TODOS.md` remain the repo-side ledger of *outcomes*, reconciled by `/update-state`
  at merge time.
- **Reporting contract:** `standup` / `what's next` / `what's blocked` answered as tight TLDRs;
  "exhaustive" on request expands to the full per-epic, per-PR picture with links.
- **Task-weight classification is the orchestrator's call.** A one-liner is routed to a single
  low-cost worker without ceremony; a feature gets the full pipeline. The operator never chooses
  the workflow.
- **The QA tail is the orchestrator's call too** — `/browse`, `/mobile-audit`, `/qa`,
  `/benchmark` (plus any project-level QA skill) are model-invokable and fired when scope warrants (UI slice
  → `/ui-review` + `/mobile-audit`; prod-affecting → `/browse` verify), scaled to the merge tier
  and the usage budget. `/cso` is retired: auth/tenant scope gets a plain security audit of the
  diff instead.

Two deliberate divergences from upstream CCPM: epic worktrees live at
`.claude/worktrees/epic-<name>/` inside the repo (upstream's sibling `../epic-X/` paths violate
the repo fence), and epics never merge straight to main — they land through a PR and the tiered
gate. Upstream's optional Neon database-branching add-on was removed; our projects are on
Supabase.

Until a dedicated orchestrator session is running for a project, the working session carries the
orchestrator's authority and uses the same rules — it does not fall back to asking the operator.

## Merge authority — layered checks, agents merge

No operator merge gate. Agents merge **by convention**: the only path to `main` is the `/merge`
skill, which refuses unless the tier's full check stack is green and recorded on the PR.

| Tier | Scope | Required before an agent merges |
| --- | --- | --- |
| **T0** | docs, copy, test-only, chore | local gate green + 1 review round on a different model |
| **T1** | UI, non-money library code, API surface | local gate green + 1 adversarial round on a different model (+ design lints for UI scope) |
| **T2** | **money math**, database migrations, auth/tenant | local gate green + **≥2 adversarial rounds on two different models, at least one from a different model family than the producer** + cross-model consensus (both reviewers independently PASS; any blocking finding restarts the round after a fix) + the migration checklist when applicable + verify-on-refresh registered before merging |

Scope is intent, not just path — the higher tier wins. Each project maps its real directories
onto these tiers in its `.claude/project-profile.md`; the tier *law* is fixed here and is not
weakened per project.

Post-merge layers (they replace the old human gate; they are not skipped):

- **Verify-on-refresh:** every T2 merge registers a verification task — the next data refresh
  compares the live numbers against expectations; a mismatch alerts and the orchestrator opens a
  rollback/fix task.
- **Learning loop:** operator corrections after a merge are first-class input to the learning
  agent and to the model-policy agent's quality ledger.
- **Rollback playbook:** `main` is squash-merged; revert = one `git revert` PR, fast-tracked
  through T0.

Mechanics: agents merge directly with `gh pr merge --squash` once the gate passes. GitHub's
auto-merge feature is not used (it needs a paid plan on private repos).

A project may withhold merge authority (a site still being built, for example). That is recorded
in the global constitution as a per-repo override and it wins over this section.

## Model policy — layered, escalating, agent-governed

- **L0 orchestrator: Opus or Sonnet.** Fable is called in for single hard questions. Routing, decomposition, and pacing
  mistakes are the most expensive mistakes in the system.
- **L2 workers: cheapest model that truly solves the task.** "Truly solvable" is empirical — see
  the policy agent's feedback loop. Two limits from `models.md`: the cheap tier never produces
  code that goes through review (it is for mechanical, non-gated work), and implementation on
  the T2 money paths is pinned to the heavy tier.
- **Escalation stack:** a worker that fails its build/QA loop, or whose output is sent back by
  review, re-runs one tier up (cheap → mid → heavy). Escalation is logged.
- **Cross-model review rule (hard):** every review uses a different model from the producer.
  Model identity is exact-ID-granular: two versions of the same family are different models.
  The heavy tier is the adversarial tier; the alt-voice model is reserved for T2 rounds. On T2
  at least one round is cross-family (reviewers are lenient towards their own family's output).
- **Overrides:** any agent or process can be pinned (T2 adversarial rounds always include one
  heavy-tier reviewer regardless of cost optimisation).

**The model-policy agent** (`skills/agents/model-policy-agent.md`) owns this, so the operator
reviews it instead of freezing it:

- **Optimises downward constantly:** defaults every assignment to the cheapest tier.
- **Monitors quality upward:** tracks, per agent/process, how often reviewers send work back and
  the gravity of findings, plus escalation frequency and token spend.
- **Decides bumps:** send-back rate or severity above threshold → up a tier; sustained clean
  record → trial a tier down. Both directions logged with the evidence.
- **Ledger:** `skills/_shared/models.md` is the single source of assignments, with a dated
  changelog; `skills/bin/skills-lint.sh` validates every pin against it.

Invariants that never move, whatever `models.md` says:

- A reviewer never runs on the same model as the producer it reviews.
- T2 reviews keep a heavy-tier floor.
- The orchestrator runs on Opus or Sonnet, never the cheap tier.
- Never the separately-billed Anthropic API.

## Meta-agents

**Learning agent** (`skills/agents/learning-agent.md`). Keeps the per-project memory system (one
fact per file + index) as the lesson store — *not* CLAUDE.md appends. Weekly, and after any epic
closes, it reviews merged PRs, review threads, reverts, and **especially operator corrections**
(a correction in chat or on a PR outranks everything else). It distils non-obvious lessons into
memory files with `**Why:**` / `**How to apply:**`, links related memories, updates stale ones,
and deletes disproven ones. Its digest goes to the orchestrator so lessons change future routing.

**Model-policy agent.** As above — the cost/quality governor.

**Usage pacer** (`skills/_shared/usage-pacer.md`). The whole fleet shares one subscription's rolling
5h/7d windows. The orchestrator sizes waves, defers low-priority tasks and schedules multi-round T2 reviews
away from interactive hours. A script with a macOS timer (`skills/bin/usage-wakeup.py`), which uses no quota,
does the rest: it holds low-priority sessions back while usage is ahead, parks sessions that hit a limit,
wakes them after the 5-hour or weekly reset, and moves a session off a model that has reached its own limit.
Neither ever falls back to the separately-billed API.

## Skills — the arsenal

Every harness skill is a **model-invokable weapon**: agents wield them, the orchestrator decides
when they fire. `skills/INDEX.md` is the catalogue; the shape is:

| Group | Skills | Role in Vstack |
| --- | --- | --- |
| Planning | `/plan`, `/autoplan`, `plan-*-review`, `/bullet-proof` | PRD/epic/task lifecycle steps; scope classification feeds tier and routing |
| Build | `/implement` + the agent tier (implement-code-agent, build-test-agent, self-heal, triage) | the worker pipeline — fleet-parallel, per-worktree, escalation-aware |
| Landing | `/push`, `/review`, `/merge` | PR + gate + agent merge, tiered checks, cross-model rounds |
| Validation | `/validate`, adversarial-validator, post-validate-triage | the L3 review layer; multi-round consensus for T2 |
| QA tail | `/browse`, `/mobile-audit`, `/qa`, `/benchmark` | orchestrator-fired, selected by scope |
| Reporting | `/sync`, `/update-state`, `/handoff` | roadmap/gantt render, ledger reconciliation |
| Design chain | `/design-shotgun`, `/frontend-design`, `/ui-ux-pro-max`, `/ui-build`, `/ui-review`, `/shadcn-ui`, `/gsap-*`, reference-tokens | worker weapons for UI scope |
| Isolation | `/worktree-new`, `/worktree-cleanup` | fleet plumbing |
| Lenses | `/debug`, `/explain`, `/ai-slop-*`, `/study`, `/office-hours` | shared utilities (`/fallow`, a third-party static-analysis skill, is installed separately and is not in this repo) |

`skills/` also carries skills that are not part of the orchestration system (project working
sets, writing tools). They live here because one tree, one history, and one lint are simpler
than two.

### UI/design work (the pattern for every domain)

When a worker's task has UI scope:

| Phase / agent | Skills loaded | Wiring |
| --- | --- | --- |
| Decomposition (L0) | `/design-shotgun` variants attached to the epic; `plan-design-review` as a task step | orchestrator lifecycle |
| Worker (L2) | the reference-tokens skill + the project profile's design docs; **`/ui-ux-pro-max` and `/frontend-design` invoked before writing any new surface**; `/shadcn-ui`, `/gsap-*` situationally | profile + skill |
| Gate | the project's design and brand lints | gate script |
| Reviewer (L3, different model) | the project's design-honesty rules as validation criteria | reviewer contract |
| QA (orchestrator-fired) | `/ui-review` on the preview deployment, `/mobile-audit` | orchestrator rule |

Brand canon is a per-project binding (named in the project profile), machine-enforced by that
project's gate lints, never vendored into components.

## Parallelism & isolation (hard requirement)

- **One worktree, one branch, one PR per agent/task.** Worktrees under `.claude/worktrees/`. In a fleet the
  unit is the track: its workers share one worktree, branch and PR, and never edit the same files at once.
- Branch names unique per task; never share a branch between agents or sessions.
- Each worktree runs its **own dependency install** — a stale main-tree `node_modules` has
  already broken a lane. The pacer budgets this cost into fleet size.
- Parallel migration waves must not share a timestamp prefix.
- Merged worktrees are cleaned automatically (`/worktree-cleanup` as a post-merge step).

## PR checks — local, free, terminal-run

No Actions-based required checks. The gate runs locally, driven by agents:

- **The gate script** — a single `npm run gate` entrypoint (`template/scaffold/scripts/gate.mjs`
  is the starting point): the project's policy lints → build (the build is the typecheck; the
  test runner does not typecheck) → tests, fail-fast, with a dirty-tree guard.
- **Run by the merging agent** in the PR's worktree on the final tree; the summary is posted as a
  PR comment so every merge carries its audit trail.
- **`/merge` refuses** without a green gate record on the current head SHA — that convention IS
  the required check.
- **LLM review rounds also run locally** in subscription-billed sessions; verdicts and findings
  are posted to the PR via `gh`. Nothing LLM-shaped runs in GitHub Actions.
- A red `main` makes the gate dead on arrival — fix pre-existing red tests before relying on it.

For a repo with no build (this one): the gate is `skills/bin/skills-lint.sh` plus `bash -n` on
every script.

### Server-side enforcement — evaluated, not bought

| Option | Verdict |
| --- | --- |
| **Free plan + convention gate** (merge only via `/merge`, deny rules as backstop) | **Chosen.** £0, full control; the deny fence + single merge path + PR audit comments cover the realistic failure modes. |
| GitHub Pro | Only if a convention-bypass incident actually happens — it still would not run the local gate. |
| Public repos, GitLab, self-hosted forge | Rejected (source exposure; breaks the Vercel integration; infrastructure to babysit). |

## Permissions fence (`.claude/settings.json`)

The fence protects *how* things happen, not *who* (`template/scaffold/.claude/settings.json`):

```json
{
  "permissions": {
    "deny": [
      "Bash(git push --force*)",
      "Bash(gh repo delete *)",
      "Bash(vercel * --prod*)"
    ]
  }
}
```

- `gh pr merge` is **allowed** — merging is the agents' job; the control is the `/merge`-only
  convention plus the gate record. Deny rules match literal commands only, so they are a
  backstop, not the gate.
- Prod deploys happen only via the merge → auto-deploy path, never a manual `--prod` push.
- Database pushes follow the project's recipe (dry-run, then a plain push, never `--yes`) and
  ride inside T2 validation rather than a blanket deny.

## Tracking & roadmap

- **Live work:** epics/issues (+ `gh-sub-issue` hierarchy).
- **Roadmap:** `roadmap-publish.py` draws a gantt from the repo's plan file and its PRs, and keeps it
  current in the README (`ccpm/references/sync.md`). Nobody types dates.
- **Outcome ledger:** `master-state.md` + `TODOS.md` + memory, reconciled by `/update-state` at
  merge time.
- **The operator sees it through the orchestrator:** `/sync` opens with the **roadmap/gantt
  rendered in the terminal** (`roadmap.sh`) — phases on a timeline of their PRs — followed by the status TLDR (in flight / blocked / merged since
  last sync / corrections pending). No GitHub tab required.

## Daily flow

1. **`/sync`** → the gantt/roadmap + status TLDR.
2. Talk to the orchestrator in plain language, about one task or several: "I want to build X" → PRD → epic → tasks →
   parallel agents launched, each task or track in its own worktree/branch/PR.
3. **The orchestrator decides the workflow weight** — trivial request → straight to a
   low-cost worker; feature → full pipeline.
4. Workers implement (cheapest-capable model, escalating on failure). Reviews run cross-model;
   T2 scopes get ≥2 adversarial rounds.
5. **The merging agent runs the local gate, posts the audit comment, and merges.** T2 merges
   register verify-on-refresh checks.
6. **The QA tail fires when the orchestrator decides**, results fed back as tasks.
7. The learning agent digests merges and operator corrections into memory; the model-policy
   agent tunes assignments from the review ledger.
8. `standup` any time for the TLDR; corrections given in chat go to the learning agent.

## Starting a new project

```sh
bash ~/vstack/template/bootstrap.sh <TARGET_DIR> <REPO_NAME>
```

The scaffold gives the repo a `CLAUDE.md` skeleton, the project profile (scope → tier map to
fill in), the permissions fence, the gate script, and empty state seeds. See `template/README.md`.

The template was distilled from the first (private) project wired to Vstack.

## Decisions on record

| Idea | Decision |
| --- | --- |
| CCPM | **Adopted as the spine** — taken in, our skills integrate into it, we build on top. |
| Agent merge | **Adopted** through the tiered gate — `gh pr merge` by the agent once checks pass, not GitHub's auto-merge feature. |
| Third-party plugin fleets | Rejected — the skill arsenal covers it with model governance and lint. |
| LLM review in GitHub Actions | Rejected — reviews run locally on subscription sessions. |
| PASS/FAIL verdict file between workflow steps | Rejected — verdicts live as PR reviews/comments with the gate record. |
| Worktrees at `../epic-X/` | Re-pointed to `.claude/worktrees/`. |
| CLAUDE.md lesson-append | Rejected — the learning agent writes distilled lessons to memory. |
| One repo vs several | **One repo** (2026-12-22): orchestrator, skills, agents, model policy, template and this doc version together. |

## Build history

The system was assembled 2026-12-20 → 2026-12-22. All steps of the original migration plan are
complete: the global constitution rewritten; the CCPM skill taken in and its landing step
replaced with the tiered pipeline; the skills made model-invokable and the old base layer
retired (its archive was deleted 2026-12-14); the local gate built in the reference project; the
meta-agents and the pacer stood up; the roadmap wired to a GitHub Project (dropped 2026-12-30 for the README chart); the template
extracted. On 2026-12-22 the three separate pieces (a public fork of CCPM, an unpublished skills
repo, an unpublished template repo) were combined into one private repo. This public repo is a
cleaned copy of it and starts from a single commit.

## Limits to know

- **Everything is session-bound.** The orchestrator and its fleet live in Claude Code sessions;
  nothing is a daemon. The one exception is the usage pacer's macOS timer, which restarts parked
  sessions, also after a reboot. A session that was working, not parked, at shutdown stays down.
- **One subscription feeds everything** — orchestrator, workers, reviewers, meta-agents. T2
  multi-round reviews are the most expensive moments; the pacer schedules them deliberately.
- **The separately-billed Anthropic API is forbidden.** If the subscription window is exhausted,
  work queues until it rolls — no API fallback, ever.
- **Enforcement is convention + audit, not server-side:** the single merge path, the gate record
  on every PR, and the deny fence are the control surface.
- **Agents nest three layers deep** below the main session (Claude Code's default): lead, worker, helper. A
  lead therefore cannot start `implement-agent`, whose chain needs those layers itself.
- Each parallel worktree pays its own install + build; fleet size is a real cost knob.
- **Skills are live the moment they are edited.** `~/skills` is a link into the `~/vstack`
  checkout, so every session on the machine reads whatever branch is checked out there. Do skill
  work in a worktree and land it on `main`; do not leave `~/vstack` parked on a feature branch.
