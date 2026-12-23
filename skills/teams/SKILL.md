---
name: teams
description: "Orchestrate agent teams for parallel, role-based work: enable, configure, wire to existing project skills (implement, ship, SEO, QA, and any domain skills the repo defines), enforce file ownership and branch isolation. Use when the user runs /teams or asks to 'run this as a team'."
argument-hint: "[use-case description]"
---

# Agent Teams (`/teams`)

## Goal

Spin up a coordinated multi-agent team where each teammate owns a distinct role, communicates via mailbox, claims tasks from a shared list, and operates on an isolated branch. The lead orchestrates; teammates implement, review, or research in parallel without clobbering each other.

**`/teams` also works as a modifier on other skills.** When the user invokes two or more skills together — `/plan /teams`, `/implement /teams`, `/push /qa /teams` — this skill intercepts first, looks up each named skill in the Skill Family Map, selects the matching combo from the SKILL+SKILL Dispatch Table, and proposes a team structure before anything runs.

---

## Skill Combo Detection

When the user types multiple skill names together (e.g. `/plan /teams`, `/implement /plan /teams`, `/push /qa /teams`):

1. **Strip `/teams` from the list** — the remaining skills are the combo key.
2. **Look up each skill in the Skill Family Map** (below). Identify which family it belongs to.
3. **Match a combo** in the SKILL+SKILL Dispatch Table (below). If no exact match, apply the fallback rule.
4. **Propose the team structure** to the user — one sentence per phase, with teammate names, roles, and parallelism. **Do not spawn until the user confirms.**
5. **Run the combo** — each phase in order; parallel phases spawn teammates simultaneously, sequential phases wait for the prior phase to complete and gate on its output.

### Fallback rule (no exact combo match)

When the combo is not in the dispatch table, derive orchestration from IO contracts:
- Skills with **read-only output** (no file writes, no commits): run in **parallel** as teammates.
- Skills that **write code or commit**: run **sequentially** in dependency order; assign worktrees per coding role.
- Skills that need the **output of another** to start: make the producer run first, gate the consumer on its completion signal.

Always confirm with the user before spawning.

---

## Enable Agent Teams (one-time setup)

Agent teams are **experimental and disabled by default**. Enable by adding to your **user** settings file at `~/.claude/settings.json` (or project `.claude/settings.local.json`):

```json
{
  "env": {
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"
  }
}
```

Requires **Claude Code v2.1.32 or later**. Verify with `claude --version`.

### Display mode

The default (`"auto"`) uses split panes if running inside tmux, otherwise in-process. Override in `~/.claude/settings.json`:

```json
{
  "teammateMode": "in-process"
}
```

| Mode | Terminal requirement | How to interact |
|------|---------------------|-----------------|
| `in-process` | Any terminal | Shift+Down to cycle teammates; type to message |
| `tmux` | tmux or iTerm2 + `it2` CLI | Each teammate in its own split pane |

**Cursor note:** Agent teams are a Claude Code (CLI) feature. In Cursor, use the Task tool with `working_directory` set to a worktree path as the nearest equivalent (see **Worktree Integration** below).

---

## When to Use Agent Teams

Choose the right coordination model before spawning anything.

| Signal | Use |
|--------|-----|
| Teammates need to **message each other** to share findings, challenge theories, or hand off artefacts | **Agent teams** |
| Tasks are **independent** and only the final result matters | **Subagents** (Agent tool / Task tool) |
| **Sequential** work with heavy dependencies | **Single session** with inline subagents |
| Two implementations running **simultaneously** with no cross-talk needed | **Worktrees** (`/worktree-new` per slice) |
| Research, review, debugging with **competing hypotheses** | **Agent teams** |
| Cross-layer changes (frontend + backend + tests + DB) each owned by a different role | **Agent teams** |

**Token cost warning:** each teammate is a full Claude instance. A 5-teammate team can cost 5× a single session. Start with 3 teammates; scale up only when parallelism clearly justifies it.

---

## Team Setup Protocol

### Step 1 — Dirty tree pre-flight (mandatory before spawning)

```bash
git status
git diff
git diff --cached
```

If the tree mixes unrelated features, **HALT** — stash or split it into separate branches first. Never spawn a team from a polluted tree.

### Step 2 — Define the team in natural language

Tell the lead the team structure and branch isolation strategy. Example:

```text
Create an agent team for the checkout refactor on branch feat/checkout-v2.
Spawn three teammates:
- Backend Dev: owns apps/app/app/api/ — implement the new /api/checkout routes
- Frontend Dev: owns apps/app/app/(app)/checkout/ — wire the UI to the new API
- QA Agent: wait for Backend and Frontend to signal done, then run the full QA chain
Each teammate works on branch feat/checkout-v2 (already checked out in their worktree).
Require plan approval before Backend Dev makes any schema changes.
```

### Step 3 — Name teammates explicitly

Give predictable names so you can reference them in follow-up messages:

```text
Name them: backend-dev, frontend-dev, qa-agent
```

### Step 4 — Specify model (optional)

```text
Use Sonnet for all teammates.
```

Teammates do not inherit the lead's `/model` by default. Set **Default teammate model** in `/config` to match the lead's model if you want consistency.

---

## Task Management & Workflow Protocols

### Shared task list

All agents (lead + teammates) share a task list stored at `~/.claude/tasks/{team-name}/`. Tasks have three states: `pending → in_progress → completed`. A task with unresolved dependencies cannot be claimed.

**Task sizing rules:**
- Aim for **5–6 tasks per teammate** — keeps everyone productive without excessive context switching.
- Too small (< 15 min): coordination overhead > benefit — merge into a larger task.
- Too large (> 2 h): add intermediate check-ins or split into sub-tasks.
- Each task should produce a **clear deliverable**: a function, a test file, a review report, a migration, a page component.

### Dependency mapping

State dependencies explicitly in the spawn prompt:

```text
Tasks:
1. [backend-dev] Implement POST /api/checkout — no deps
2. [frontend-dev] Build CheckoutForm component — no deps
3. [qa-agent] Run adversarial-validator and post-validate-triage — DEPENDS ON tasks 1 AND 2 completing
4. [lead] Synthesize findings and open PR — DEPENDS ON task 3
```

The task system enforces dep ordering via file locking. Still, **state the sequence explicitly** so teammates never start on incomplete inputs.

### Self-claim vs explicit assignment

- **Explicit:** tell the lead "assign task X to backend-dev" for critical-path work.
- **Self-claim:** after finishing, a free teammate picks up the next unblocked task. Preferred for research and review tasks where any teammate can do the work.

### Quality gate between slices

After each implementation slice completes, the QA agent (or the lead) must run the canonical QA chain before the next slice can proceed:

```
adversarial-validator → post-validate-triage → /self-heal (if RUN) → /update-state
```

No slice is "done" until the QA chain passes. See **`~/skills/_shared/workflow-qa-chain.md`**.

---

## Communication Rules

### Hierarchy (information flow)

```
teammate ←→ teammate   (direct P2P via mailbox — for implementation details, API contracts, findings)
teammate → lead        (for status updates, blockers, plan-approval requests, completion signals)
lead ↔ user            (for high-level direction, approval gates, re-delegation)
```

**Rules:**
- Teammates communicate **directly** for: sharing API shapes, notifying that a dependency is ready, handing off a file path or migration number, flagging a conflict.
- Teammates notify the **lead** for: task completion, blockers that need re-delegation, plan approval requests, shutdown readiness.
- The **lead** contacts the **user** for: approvals, ambiguous scope, blocking decisions, final sign-off.
- Never route implementation-level detail through the lead — it becomes a bottleneck. Backend Dev tells Frontend Dev directly "POST /api/checkout is ready at `/app/api/checkout/route.ts`, accepts `{ lineItems, orgId }`."

### When a teammate must escalate

A teammate escalates to the **lead** (not the user) when:

- Scope expansion is required beyond the approved plan slice.
- A file conflict requires permission to modify outside assigned scope.
- A dependency task is stuck and blocking progress.
- A migration number collision is detected.
- A build failure cannot be resolved within the teammate's file ownership boundary.

Escalation format (teammate → lead mailbox):

```
ESCALATION
topic: <one line>
attempted: <what was tried>
blocker: <what is missing or ambiguous>
options: <A/B choices if known>
files: <paths touched or read>
```

The lead resolves or asks the user once, then re-delegates.

---

## Permissions

### Pre-approve common operations

Teammate permission prompts bubble up to the lead, creating friction. Pre-approve common read/write/shell operations before spawning in `.claude/settings.local.json` or `~/.claude/settings.json` (use `/update-config` or `/fewer-permission-prompts` to set these):

```json
{
  "permissions": {
    "allow": [
      "Bash(npm install:*)",
      "Bash(npm run build:*)",
      "Bash(npm run lint:*)",
      "Bash(npm test:*)",
      "Bash(git status:*)",
      "Bash(git diff:*)",
      "Bash(git add:*)",
      "Bash(git commit:*)",
      "Bash(git checkout:*)",
      "Bash(git branch:*)"
    ]
  }
}
```

### Permission inheritance

Teammates start with the **lead's permission mode**. If the lead runs with `--dangerously-skip-permissions`, all teammates do too. You can change individual teammate modes after spawning, but not at spawn time.

---

## File Ownership (critical — prevents code thrashing)

Assign each teammate a strict file scope. Teammates are **forbidden** from modifying files outside their assigned scope without explicit permission from the lead.

### Default ownership map (adapt to the repo's layout)

Map roles to the active project profile's `code_paths` — the columns below use an `apps/app` + `apps/www`
monorepo as a worked example (the example-monorepo profile). A single-package repo maps the same roles onto `app/**`,
`lib/**`, `components/**`, `supabase/migrations/**` (e.g. the example-saas profile). Ownership is about
**non-overlapping scopes**, not these exact paths.

| Role | Owns (example) | Must not touch |
|------|------|----------------|
| **Backend Dev** | `apps/app/app/api/` · `apps/app/lib/` (server-only) · `supabase/migrations/` | `apps/app/components/` · `apps/app/app/(app)/` pages |
| **Frontend Dev** | `apps/app/app/(app)/` pages · `apps/app/components/` | `apps/app/app/api/` · `apps/app/lib/` server modules |
| **DB / Migration** | `supabase/migrations/` · the profile's DB/tenant-map doc | All app code |
| **QA Agent** | Read-only across all files; writes only to `docs/` status files | Never writes to `src/` or `supabase/` |
| **SEO / Marketing** | the profile's `www_scope` · `docs/product/` | the profile's `ui_scope` app code |
| **Design Reviewer** | Read-only; writes annotations to `docs/` | Never touches code |
| **Docs Steward** | `docs/` · `CLAUDE.md` · `TODOS.md` | App code |

Include file ownership in every teammate's spawn prompt:

```text
Spawn backend-dev with the prompt:
"You own apps/app/app/api/ and apps/app/lib/ (server-only modules).
You MUST NOT modify apps/app/components/ or any page files.
If you need a type that lives in a shared file, notify frontend-dev directly."
```

---

## Standard Deliverables

Define output format in the spawn prompt so all teammates produce uniform artefacts.

### Review report (for QA, security, or design reviewers)

```markdown
## [Role] Review — [area]
**Status:** PASS | FAIL | NEEDS_ATTENTION
**Findings:**
| # | File | Line | Issue | Severity | Recommendation |
|---|------|------|-------|----------|----------------|
**Summary:** [1-2 sentences]
**Blocking merge?** YES / NO
```

### Implementation completion signal (for coding teammates)

```text
TASK COMPLETE
task: [task name]
branch: [branch]
files changed: [list]
build: PASS | FAIL (reason)
next-dep-unblocked: [task name] — notify [teammate name]
ready for QA: YES / NO
```

### Validation feedback (for compliance slices)

Follow the format in `docs/compliance/compliance-rules.md` — include API header state, submission lock status, and validation feedback response code.

---

## Clean Shutdown Protocol

Always shut down via the lead, not individual teammates.

### Step 1 — Signal readiness (each teammate)

Before the lead requests shutdown, each teammate should:

1. Save all pending changes to disk (`git add` + `git commit`, no push). Parallel lanes commit locally; the **lead** keeps changes local and, per **`~/skills/_shared/push-cadence.md`**, suggests the next step (push → open PR → review) rather than auto-pushing — it pushes only on an explicit ship trigger (`/push`).
2. Write a completion status to `docs/architecture/master-state.md` §3 or a dedicated status file in `docs/`.
3. Send to the lead: `"Ready for shutdown. Branch: [branch]. Uncommitted changes: none. Status: [done|blocked]."`.

### Step 2 — Lead cleanup

```text
Ask all teammates to shut down, then clean up the team.
```

The lead verifies no active teammates remain before running cleanup. Cleanup removes shared team resources at `~/.claude/teams/{team-name}/`.

### Step 3 — Post-team worktree cleanup

If each teammate was working in an isolated worktree, run per worktree after the team dissolves:

```bash
/worktree-cleanup <slug>
```

Or merge each PR first, then clean up. See `/worktree-cleanup`.

### Step 4 — Post-merge main sync

After all PRs merge:

```bash
git checkout main
git pull --ff-only origin main
```

---

## Skill Family Map

Every skill belongs to one family. The family determines default parallelism when a combo is requested.

| Family | Members | Parallelism rule | IO contract |
|--------|---------|------------------|-------------|
| **Plan** | `/plan`, `/bullet-proof`, `/design-shotgun`, `/study` | Sequential first, then parallel reviewers | Needs: feature request. Produces: approved checklist + PR strategy |
| **Plan Reviewers** | `/plan-ceo-review`, `/plan-eng-review`, `/plan-design-review`, `/autoplan` | All parallel with each other | Needs: approved `/plan` checklist. Produces: scored review report. Read-only. |
| **QA** | `/review`, `/code-review`, `adversarial-validator`, `post-validate-triage`, `/validate`, `/self-heal`, `/qa`, plain security audit | Sequential chain (validator → triage → self-heal); security audit+validate parallel. `/review` is the scope-driven dispatcher *over* the others — it classifies the diff and selects which lenses run | Needs: committed diff. Produces: red-team report + fix decisions. |
| **Browser / Perf** | `/browse`, `/mobile-audit`, `/benchmark`, `/agent-browser` | `/browse` then `/mobile-audit` when both run (Phase 4 tail); `/qa` + `/benchmark` after mobile-audit | Needs: running app. Produces: visual/mobile/perf findings. Read-only. |
| **Ship** | `/push`, `/merge` | Sequential (push → merge) | Needs: QA-passed committed code. Produces: pushed PR / merged branch. |
| **Post-ship** | `/update-state`, `/handoff`, `documentation-steward` | `/update-state` + `/handoff` parallel; `documentation-steward` after `/update-state` | Needs: shipped code + doc delta list. Produces: updated docs + session summary. |
| **Research** | `/sync`, `/study`, `/debug`, `/office-hours`, `/compliance-check` | All parallel when read-only | Needs: topic/question. Produces: analysis, findings, hypothesis. Read-only. |
| **SEO / Marketing** | `/seo-geo-consultant`, `/digital-marketer-growth`, `/office-hours` | All parallel | Needs: page or growth topic. Produces: SEO/CRO/GTM recommendations. Read-only. |
| **Compliance** *(placeholder skills: supply your own)* | `/compliance-check`, `/compliance-sandbox`, `/compliance-feedback` | Research parallel with /study; sandbox after impl | Needs: compliance context. Produces: compliance findings, sandbox results. |
| **Implement** | `/implement`, `/db` | Sequential per slice; slices parallel with worktrees | Needs: approved plan. Produces: committed code + migrations. Writes files. |

### Who can run in parallel (quick reference)

| Can run in parallel | Cannot (dependency) |
|--------------------|--------------------|
| `/plan-ceo-review` + `/plan-eng-review` + `/plan-design-review` | `/plan` must finish before any reviewer starts |
| `adversarial-validator` + plain security audit (different lenses) | `post-validate-triage` must wait for `adversarial-validator` |
| `/review /teams` lenses (code + security + browser + perf …) | `/review` R3 synthesis must wait for all selected lenses |
| `/browse` → `/mobile-audit` → `/qa` + `/benchmark` (Phase 4 tail on ui/www) | `/self-heal` must wait for `post-validate-triage` |
| `/update-state` + `/handoff` | `/push` must wait for QA chain |
| `/study` + `/compliance-check` | `/implement` must wait for approved `/plan` |
| `/digital-marketer-growth` + `/seo-geo-consultant` + `/office-hours` | `/merge` must wait for CI + `/push` |

---

## SKILL+SKILL Combo Dispatch

When the user invokes a skill combo, the lead proposes this team structure and waits for confirmation.

---

### `/plan /teams`

**What it does:** Runs Phases 0–2 of the `/plan` harness with parallel reviewers instead of sequential. The reviewer roster is **scope-driven** — determined by what the plan actually touches, not hardcoded to a fixed trio of lenses. Reviewers communicate via mailbox to challenge each other's findings.

**This parallel mode is the DEFAULT when `reviewers_needed` has 3 or more reviewers** (see `~/skills/plan/SKILL.md` Phase 2 + `~/skills/_shared/reviewer-roster.md` "Modes"); with fewer than 3, `/plan` defaults to sequential. Typing `/plan /teams` explicitly forces parallel regardless of count. **Tradeoff:** parallel reviewers do NOT see each other's plan-file edits — they exchange findings via mailbox, so sequential mode's "compliance/security constraints feed the architect via the updated plan file" ordering is relaxed (constraints travel as messages instead).

**Token cost:** Medium–high (one Claude instance per reviewer). Worth it for complex features — reviewers catch what solo passes miss and can run in half the time of sequential.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 0 — Classify | Sequential (lead) | Lead | Emit SCOPE_STATE; derive `reviewers_needed` | SCOPE_STATE written |
| 1 — Plan | Sequential (lead) | Lead → `plan-runner-agent` | Produce checklist + Doc delta + PR strategy | PLAN_READY |
| 2 — Review | **Parallel team** | One teammate per `reviewers_needed` entry | Each runs their review skill; reviewers message each other | All reports in lead mailbox |
| 3 — Synthesise | Sequential (lead) | Lead | Merge into REVIEW_COMPLETE; present for approval | User approves → `/implement` |

### Scope-driven reviewer roster (for /plan /teams)

The lead reads SCOPE_STATE and spawns **only the reviewers that apply** (one read-only teammate per reviewer in `reviewers_needed`).

Reviewer roster + trigger conditions + sequence: see `~/skills/_shared/reviewer-roster.md` (single source). `seo-reviewer` is gated — only spawn it when `/seo-geo-consultant` is installed (skip silently otherwise).

**Reviewer spawn prompt template:**
```text
You are [reviewer-name] on the plan-review team for [feature].
Run [skill] on the plan at .cursor/plans/<slug>.plan.md.
Scope context: [relevant SCOPE_STATE fields].
When done, message any other teammates directly if your findings overlap or contradict theirs.
Then report your final review to the lead.
You are read-only — do not modify files other than appending your review section to the plan file.
```

**Worktree needed:** NO (all read-only).

---

### `/implement /teams`

**Pre-condition:** an approved plan from `/plan` must exist. `/implement /teams` is Phase 3 only — it does not plan or review. If no approved plan, run `/plan` (or `/plan /teams`) first.

**What it does:** splits the approved plan's independent slices across coding role teammates, each in its own worktree and branch. All implement in parallel. After all signal `LOOP_COMPLETE`, a shared cross-slice QA pass runs, then Phase 4 tail fires once for the whole feature.

**What makes slices "independent":** no file overlap AND no slice needs another's compiled output to build. Migrations + API routes + UI components can run in parallel. Two slices both touching `lib/org.ts` cannot.

**Token cost:** High — one full Phase 3 harness per coding slice. Use when slices are genuinely independent and parallelism is worth the cost.

| Phase | Parallelism | Who | Does what | Signal |
|-------|------------|-----|-----------|--------|
| A — Map | Sequential (lead) | Lead | Read plan `### Step-by-step checklist`; identify independent slices; assign file ownership per role; propose stacked PR order | Slice map confirmed |
| B — Implement | **Parallel team** | `backend-dev` | Phase 3 on API slice — owns `apps/app/app/api/` + `lib/` (server only) | `LOOP_COMPLETE` to lead |
| | | `frontend-dev` | Phase 3 on UI slice — owns `apps/app/app/(app)/` + `components/` | `LOOP_COMPLETE` to lead |
| | *(optional)* | `db-agent` | Phase 3 on migration slice — owns `supabase/migrations/` only | `LOOP_COMPLETE` to lead |
| C — Cross-slice QA | Sequential (lead) | Lead + `adversarial-validator` | Red-team the combined diff across all slices; `post-validate-triage` → `self-heal` if needed | QA passes |
| D — Stacked PRs | Sequential (lead) | Lead | Open one PR per slice in dependency order; note merge sequence | PRs open |
| E — Phase 4 tail | Sequential (lead) | Lead | Full tail from `workflow-harness.md` Phase 4 (`/browse` → `/mobile-audit` → `/qa` + `/benchmark`, …) — runs once after all slices pass QA | `TAIL_COMPLETE` |

**Stacked PR strategy (mandatory):** the plan's `### PR strategy` must declare merge order before Phase B starts. If it doesn't, the lead proposes an order and waits for one approval before spawning. Example: `db-agent` PR merges first (migrations), then `backend-dev` PR (API depends on schema), then `frontend-dev` PR (UI depends on API contract).

**File ownership is mandatory.** Every coding teammate's spawn prompt must name their owned directories and state they are forbidden from touching files outside that scope without explicit lead permission.

**Worktree needed:** YES — one per coding teammate (separate branch per slice).

---

### `/merge /teams`

**What it does:** Before shipping, runs three parallel reviewers (security, perf, coverage). Lead synthesises findings, applies critical fixes, then ships.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 1 — Review | **Parallel team** | `security-reviewer` → plain security audit | Secrets, compliance, OWASP, LLM chain | All 3 reports in lead mailbox |
| | | `perf-reviewer` → `/benchmark` | Bundle size, Core Web Vitals | |
| | | `coverage-reviewer` → `adversarial-validator` | Blast radius, test gaps, regressions | |
| 2 — Triage | Sequential (lead) | Lead + `post-validate-triage` | Merge findings, severity-rank | |
| 3 — Fix | Sequential (lead) | Lead + `/self-heal` | Apply critical findings | Build passes |
| 4 — Ship | Sequential (lead) | Lead | `/push` → `/merge` | |

**Worktree needed:** NO (review phase is read-only; fixes run on lead's branch).

---

### `/qa /teams` → alias

**`/qa /teams` is folded into `/review /teams roster=fixed`.** It is no longer a separate combo: everything it did — the fixed code + security + browser triad, then triage + fix — is reachable via the `roster=fixed` flag on `/review /teams` (see below). Use `/review /teams` (default `roster=scoped`) for scope-driven lens selection; use `/review /teams roster=fixed` when you explicitly want the old fixed triad.

---

### `/review /teams`

**What it does:** Classifies a committed diff and spins one read-only teammate per review lens, in parallel, then triages + optionally self-heals. Two rosters via the `roster=` parameter:

- **`roster=scoped` (default)** — scope-driven: `/review` first classifies the diff (`SCOPE_STATE`) and selects **only the lenses the change warrants** (see `~/skills/review/SKILL.md` R1), then spins one teammate per selected lens.
- **`roster=fixed`** — the fixed triad (formerly `/qa /teams`): always the same three lenses regardless of scope. Use when you deliberately want code + security + browser coverage on every review.

Both rosters run the same R2→R4 team machinery (parallel review → synthesise → triage + optional heal); only lens selection differs.

**Pre-condition:** a committed diff / branch / PR to review. `/review` resolves the target (PR# → `gh pr diff`; branch → `git diff main...<branch>`; empty → current HEAD vs merge-base).

#### The fixed review triad (single definition — used by `roster=fixed` and the Use Cases)

| Lens teammate | Runs | Covers |
|---------------|------|--------|
| `code-reviewer` | `adversarial-validator` | Code red-team: blast radius, scope creep, regressions, compliance |
| `security-reviewer` | plain security audit | Supply chain, secrets, LLM chain, OWASP/STRIDE |
| `browser-reviewer` | `/browse` | Visual layout, scroll, token fidelity |

(The `roster=scoped` default draws its lenses — including these three plus `compliance`/`mobile`/`perf`/`seo`/`migration` by scope — from the `~/skills/review/SKILL.md` R1 table.)

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| R0 — Classify | Sequential (lead) | Lead | Resolve target; emit `SCOPE_STATE` | State written |
| R1 — Roster | Sequential (lead) | Lead | `roster=scoped`: select lenses (code-reviewer always; + security/compliance/browser/mobile/perf/seo/migration by scope). `roster=fixed`: the fixed triad above | Lens list confirmed |
| R2 — Review | **Parallel team** | One read-only teammate per selected lens | Each runs its lens skill; teammates message each other on overlapping findings | All reports in lead mailbox |
| R3 — Synthesise | Sequential (lead) | Lead | Merge + de-dupe findings into one severity-ranked table | Table built |
| R4 — Triage + heal | Sequential (lead) | Lead + `post-validate-triage` → `/self-heal` (if `RUN`) | Severity gate; apply fixes only if triage mandates | `REVIEW_REPORT` |

**Dispatch rule (`roster=scoped`):** `/review` spins a team only when **≥2 lenses** are selected; exactly 1 lens (always `code-reviewer`) runs **inline**. When both `browser-reviewer` and `mobile-reviewer` apply, run `/browse` before `/mobile-audit` (same order as Phase 4 tail). Confirm lens count + rough token cost before spawning; `seo-reviewer` is additionally gated. **`roster=fixed`** always spins the full three-lens triad (≥2 by definition).

**Worktree needed:** NO (all lenses read-only; only the optional R4 `/self-heal` writes, on the lead's branch).

---

### `/debug /teams`

**What it does:** Multiple investigators test competing hypotheses in parallel and actively challenge each other's theories via mailbox. The theory that survives is the root cause.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 1 — Investigate | **Parallel team** | `investigator-A` | `/debug` — hypothesis A (read-only) | Consensus or majority vote |
| | | `investigator-B` | `/debug` — hypothesis B; message A to challenge | |
| | | `investigator-C` | `/debug` — hypothesis C; message A+B to challenge | |
| 2 — Root cause | Sequential (lead) | Lead | Synthesise surviving theory | |
| 3 — Fix plan | Sequential (lead) | Lead | `/plan` fix → user approves → `/implement` | |

**Spawn prompt:** explicitly instruct each investigator to message the others with counter-evidence. The debate structure prevents anchoring on the first plausible theory.

**Worktree needed:** NO (all read-only).

---

### `/study /teams`

**What it does:** Multiple domain investigators read different areas simultaneously; lead synthesises into a unified study report ready for `/plan`.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 1 — Study | **Parallel team** | `domain-A` → `/study [area 1]` | Code discovery, deps, arch alignment | All done |
| | | `domain-B` → `/study [area 2]` | Separate area of the codebase | |
| | *(compliance work)* | `compliance` → `/compliance-check` | Compliance research | |
| 2 — Synthesise | Sequential (lead) | Lead | Merge findings → `/plan` | |

**Worktree needed:** NO.

---

### `/update-state /teams`

**What it does:** Runs the post-ship doc skills in pure parallel — no dependencies between them.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 1 — Docs | **Parallel** (subagents sufficient) | agent-A → `/update-state` | master-state + doc delta | All done |
| | | agent-B → `/handoff` | Session summary file | |
| 2 — Steward | Sequential (only if delta > 3 paths) | `documentation-steward` | Deep doc rewrite | After `/update-state` output |

**Note:** This combo rarely needs full agent teams — subagents are sufficient since the two skills have no cross-talk. Use agent teams only if you want reviewers to challenge each other's doc wording.

**Worktree needed:** NO.

---

### `/browse /teams`

**What it does:** Visual, functional, and performance QA run simultaneously on the live app.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 1 — QA | **Parallel team** | `browse-agent` → `/browse` | Layout, scroll, token fidelity, screenshots | All 3 done |
| | | `qa-agent` → `/qa` | Systematic bug hunt (Standard tier) | |
| | | `perf-agent` → `/benchmark` | Core Web Vitals, bundle size, LCP | |
| 2 — Synthesise | Sequential (lead) | Lead | Merge findings; fix or defer | |

**Worktree needed:** NO.

---

### `/implement /plan /teams` — Full PIV Loop with Teams

**What it does:** The entire plan → review → implement → QA pipeline orchestrated by a team. Use for large features where planning and implementation both benefit from parallel roles.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 1 — Plan | Sequential (lead) | Lead | `/sync` → `/plan` → checklist + PR strategy | Checklist written |
| 2 — Review | **Parallel team** | `ceo-reviewer` + `eng-reviewer` + `design-reviewer` | See `/plan /teams` above | All reviews in mailbox; user approves |
| 3 — Implement | **Parallel team + worktrees** | `backend-dev` + `frontend-dev` (± `db-agent`) | See `/implement /teams` above | All signal TASK COMPLETE |
| 4 — QA | Sequential (lead) | `qa-agent` | Full QA chain | QA passes |
| 5 — Ship | Sequential (lead) | Lead | `/push` → CI → `/merge` | CI passes |
| 6 — Docs | **Parallel** | `update-agent` + `handoff-agent` | See `/update-state /teams` | |

**Token cost:** Very high (5–8 Claude instances). Use for high-stakes features where thoroughness outweighs cost.

**Worktree needed:** YES (Phase 3 coding teammates).

---

### `/merge /update-state /teams`

**What it does:** Ship followed immediately by parallel post-ship doc updates.

| Phase | Parallelism | Who | Does what | Gate |
|-------|------------|-----|-----------|------|
| 1 — Ship | Sequential (lead) | Lead | `/push` → `/merge` → PR merged | Merged |
| 2 — Docs | **Parallel** | `/update-state` + `/handoff` | Post-ship docs | |

---

## Use Cases

The paths and domain roles below (`apps/app`, `apps/www`, compliance) are worked examples from the example-monorepo profile;
substitute the active project profile's `code_paths`, `www_scope`, and `domain_scopes`. Compliance-specific cases
(E) apply only when the profile defines a `compliance_scope`.

### Use Case A — New Feature (Full PIV Loop with Team)

Spin up a team for slices that can proceed in parallel once the plan is approved.

```
SEQUENTIAL (lead):
  /sync → /plan → [/plan-ceo-review + /plan-eng-review in parallel] → USER APPROVES

PARALLEL TEAM (after approval):
  Spawn teammates on isolated worktrees (one per slice):
    backend-dev   → worktree feat/X-api    → /implement API routes → QA chain
    frontend-dev  → worktree feat/X-ui     → /implement UI wiring  → QA chain

SEQUENTIAL (after both QA chains pass):
  qa-agent (in lead's worktree) → adversarial-validator → post-validate-triage → /self-heal → /update-state

SEQUENTIAL (lead):
  /push → CI → /merge → /update-state
```

**File ownership:** backend-dev owns `apps/app/app/api/`; frontend-dev owns `apps/app/app/(app)/` pages. Neither touches the other's files without messaging the lead.

**Dependency gate:** qa-agent must receive completion signals from both backend-dev and frontend-dev before starting.

---

### Use Case B — New UI Page or Landing Page

```
PARALLEL TEAM:
  design-reviewer  → audit token/layout law; score 0-10 per ui-ux-guidelines.md
  seo-reviewer     → /seo-geo-consultant pass; flag JSON-LD, meta, sitemaps
  frontend-dev     → implement page skeleton (owns apps/www/ or apps/app/(app)/)

SEQUENTIAL (after all three complete):
  lead → synthesise findings → /browse (visual QA) → /mobile-audit → /qa + /benchmark (parallel)
  /push → /merge → /update-state
```

**When to add SEO teammate:** any page in `apps/www/` or a new `app/` route with public-facing content.

---

### Use Case C — Bug Fix (Competing Hypotheses)

Best use of agent teams: multiple teammates test different root-cause theories in parallel.

```
PARALLEL TEAM (spawn 2–4 investigators):
  investigator-1 → hypothesis: [theory A] — read-only investigation
  investigator-2 → hypothesis: [theory B] — read-only investigation
  investigator-3 → hypothesis: [theory C] — read-only investigation

  Teammates MUST message each other to challenge each other's theories.
  Teammate that finds the real root cause notifies the lead.

SEQUENTIAL (lead, after consensus):
  /debug (if needed) → /plan (fix) → /implement → QA chain → /push
```

Spawn prompt example:

```text
Users report [bug]. Spawn 3 investigator teammates, each testing a different hypothesis.
Have them message each other directly to try to disprove each other's theories.
Once they reach consensus, report the root cause to me.
Investigators are read-only — they must not modify any files.
```

---

### Use Case D — Parallel Code Review (pre-merge enhancement)

Instead of a single reviewer, split review criteria across parallel teammates before shipping.

```
PARALLEL TEAM (launch at pre-merge review stage):
  security-reviewer  → OWASP, secrets, LLM chain, CSO lens
  perf-reviewer      → bundle size, Core Web Vitals, slow paths
  coverage-reviewer  → test coverage, edge cases, adversarial-validator pass

SEQUENTIAL (lead, after all reviewers complete):
  synthesise findings → apply critical fixes (/self-heal) → /push
```

Each reviewer produces a **Review Report** in standard deliverable format. The lead merges and decides what is blocking vs advisory.

---

### Use Case E — Regulated API Integration

```
PARALLEL TEAM (after /plan approval):
  compliance-reviewer  → /compliance-check; API-header audit; read-only
  backend-dev          → implement callRegulatorApi, submission-lock, API headers
                         owns apps/app/app/api/ + apps/app/lib/ server modules

SEQUENTIAL (after backend-dev signals done):
  qa-agent → adversarial-validator (compliance slice) → post-validate-triage → /self-heal

SEQUENTIAL (lead):
  /compliance-sandbox → /compliance-feedback → security audit → /push
```

**Critical:** compliance-reviewer must notify backend-dev of any API-header requirements **before** backend-dev implements. Backend-dev must not start the regulated routes until compliance-reviewer's initial report lands in the mailbox.

---

### Use Case F — Security Audit

```
PARALLEL TEAM (independent lenses — no file writes):
  security-agent      → plain security audit: secrets, supply chain, CI/CD, LLM chain, OWASP/STRIDE
  compliance-validator → /validate (API headers, submission lock)
  adversarial-agent   → adversarial-validator: blast radius, scope creep

SEQUENTIAL (lead, after all three):
  synthesise → /self-heal (critical fixes only) → security re-audit → /push
```

---

### Use Case G — Marketing Page / SEO / Growth

```
PARALLEL TEAM (strategy-layer reads — no code yet):
  growth-agent      → /digital-marketer-growth: CRO, SEO, PLG, lifecycle
  seo-agent         → /seo-geo-consultant: sitemaps, JSON-LD, meta, AI search
  office-hours-agent → /office-hours: YC-style wedge + GTM validation

SEQUENTIAL (lead, after all three):
  /design-shotgun → /plan → [/plan-ceo-review + /plan-design-review parallel]
  USER APPROVES
  frontend-dev (teammate) → /implement (owns apps/www/)
  → /browse → /mobile-audit → /qa + /benchmark (parallel)
  → /push → /merge → /update-state
```

---

### Use Case H — Parallel Implementation (Multiple Features Simultaneously)

When two independent features can be built concurrently without shared files.

```
PARENT LEAD:
  /sync → /plan Feature A (branch feat/A) → /plan Feature B (branch feat/B)
  Dirty tree pre-flight → CLEAN

PARALLEL TEAM:
  teammate-A → /worktree-new feat/A → /implement Feature A → QA chain → /push
  teammate-B → /worktree-new feat/B → /implement Feature B → QA chain → /push

SEQUENTIAL (lead, after both push):
  /worktree-cleanup feat/A
  /worktree-cleanup feat/B
  /merge (each PR separately, in dependency order)
  /update-state
```

**Rule:** if Feature B depends on Feature A's migrations, they MUST be sequential. State this in the plan's `### PR strategy`.

---

## Parallel vs Sequential Decision Guide

Ask these questions before deciding how to dispatch work:

| Question | Answer → Action |
|----------|-----------------|
| Do workers need to **message each other** during the task? | YES → Agent team with mailbox |
| Are tasks **fully independent** (no shared files, no ordering)? | YES → Parallel teammates |
| Does task B need task A's **output** to start? | YES → Sequential (dependency in task list) |
| Do workers write to **overlapping files**? | YES → Sequential, or assign exclusive file ownership |
| Is the work **read-only** (review, research)? | YES → Parallel, safe to run simultaneously |
| Are there **migration files** involved? | Coordinate via `next-migration-number.sh`; sequential if same number range |
| Is there a **compliance gate** (compliance, auth, tenant)? | Gate must be sequential; research before implementation |

**Default rule:** if in doubt, prefer sequential single-session work. Agent teams add coordination cost. Only reach for them when the parallelism benefit is clear.

---

## Worktree Integration (branch isolation per teammate)

Every coding teammate MUST work on an isolated branch. Never have two teammates writing to the same branch simultaneously.

### Setup pattern

```
1. Lead runs /worktree-new <slug-A> → gets WORKTREE_PATH_A, WORKTREE_BRANCH_A
2. Lead runs /worktree-new <slug-B> → gets WORKTREE_PATH_B, WORKTREE_BRANCH_B
3. Spawn teammate-A with working_directory = WORKTREE_PATH_A
4. Spawn teammate-B with working_directory = WORKTREE_PATH_B
```

### Spawn prompt template (coding teammate)

Include this in every coding teammate's spawn prompt:

```text
You are [role-name] on the [team-name] team.
Branch: [WORKTREE_BRANCH] — this is the ONLY branch you work on.
Working directory: [WORKTREE_PATH]
File ownership: you own [directories]. You MUST NOT modify files outside this scope.
Migration number: your next safe migration prefix is [NNN] (reserved; do not use a lower number).
When done: commit all changes, signal "TASK COMPLETE" to the lead with branch name and build status.
Do not push — the lead or /push skill handles that.
```

### Cross-contamination rules

- A teammate MUST NEVER run `git checkout` to a different branch inside its worktree.
- A teammate MUST NEVER write files outside its `working_directory`.
- Migration numbers are reserved per worktree by `worktree-new.sh`. Teammates must use the reserved number from `.worktree-handoff.md`.
- If a file conflict is detected (two teammates need to touch the same file), HALT — notify the lead to arbitrate ownership before continuing.

---

## Quality Gates with Hooks

Use hooks to enforce rules at key team events (set in `.claude/settings.json` or `~/.claude/settings.json`):

| Hook | Event | Use case |
|------|-------|---------|
| `TeammateIdle` | Teammate about to go idle | Exit code 2 → send feedback, keep teammate working (e.g. "build is not passing — fix before idling") |
| `TaskCompleted` | Task marked complete | Exit code 2 → prevent completion (e.g. "QA chain not yet run — cannot mark done") |
| `TaskCreated` | Task being created | Exit code 2 → prevent creation (e.g. "task scope exceeds file ownership boundary") |

Example hook to enforce build gate before task completion:

```json
{
  "hooks": {
    "TaskCompleted": [
      {
        "matcher": "",
        "hooks": [{
          "type": "command",
          "command": "bash .claude/hooks/require-build-pass.sh"
        }]
      }
    ]
  }
}
```

---

## Limitations & Known Issues

| Limitation | Workaround |
|------------|-----------|
| No session resumption with in-process teammates after `/resume` | Spawn new teammates with same roles; lead re-delegates open tasks |
| Task status can lag (teammate forgets to mark complete) | Lead nudges the teammate directly; or mark complete manually |
| Shutdown can be slow (teammate finishes current tool call first) | Budget 30–60 s for shutdown; do not interrupt mid-tool-call |
| One team at a time per lead session | Clean up current team before creating a new one |
| No nested teams (teammates cannot spawn sub-teams) | Use worktree subagents from the lead instead |
| Lead is fixed (cannot promote a teammate to lead) | Design the team with the right lead from the start |
| Split panes require tmux or iTerm2 (not VS Code integrated terminal) | Use `in-process` mode in VS Code |

---

## Related Skills & Docs

| Resource | Role |
|----------|------|
| `/worktree-new` | Isolate a teammate's checkout to a dedicated branch |
| `/worktree-cleanup` | Remove worktree after PR merges |
| `/implement` | Coding teammate's inner loop |
| `/push` + `/merge` | Lead's final shipping workflow |
| `/validate` + `adversarial-validator` | QA teammate's toolbox |
| `/seo-geo-consultant` | SEO teammate for frontend/marketing slices |
| plain security audit | Security reviewer teammate |
| `/compliance-sandbox` | compliance teammate |
| `~/skills/_shared/subagent-delegation.md` | Parallel vs linear rules; escalation contract |
| `~/skills/_shared/workflow-qa-chain.md` | Mandatory QA chain per slice |
| `~/skills/_shared/git-shipping-hygiene.md` | Dirty tree, post-merge, branch discipline |
