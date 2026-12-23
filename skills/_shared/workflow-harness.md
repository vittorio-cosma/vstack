# Workflow harness — normative state machine

**Referenced by:** `/plan`, `/implement`, `plan-agent`, `implement-agent`, `build-test-agent`, `subagent-delegation.md`.

This document is the authoritative contract for the full autonomous harness:
- **Phase 0 (`/plan`):** scope classification
- **Phase 0a (`/plan`):** pre-plan context — `/digital-marketer-growth` for www/strategy features
- **Phase 1 (`/plan`):** plan production (`plan-runner-agent`)
- **Phase 1.5 (`/plan`):** plan hardening — `/design-shotgun` (UI) + `/bullet-proof` (high-risk), parallel
- **Phase 2 (`/plan`):** scope-driven reviews → approval gate
- **Phase 3 (`/implement`):** code + build + QA chain + **local commit** (no auto-push / auto-PR; closes out with a suggested next step: push → open PR → review)
- **Phase 4 (`/implement` tail):** scope-driven post-ship steps, auto-run after `LOOP_COMPLETE`
- **Phase 5 (`/implement` tail):** post-CI merge — `/merge` → `/worktree-cleanup` → optional `/handoff`

---

## Architecture

```mermaid
flowchart TD
  user_plan["User: /plan [/teams]"] --> plan_skill["/plan skill\n(Phase 0: scope classify)"]
  plan_skill --> plan_state["SCOPE_STATE block\n(reviewers_needed)"]
  plan_state -->|www/strategy scope| pre["Phase 0a: /digital-marketer-growth\n(growth context)"]
  pre --> plan_runner
  plan_state -->|no pre-step| plan_runner["plan-runner-agent\n(Phase 1: checklist)"]
  plan_runner -->|ui/www scope| design["Phase 1.5a: /design-shotgun\n(UI variants)"]
  plan_runner -->|high-risk scope| bullet["Phase 1.5b: /bullet-proof\n(plan red-team)"]
  design --> reviews
  bullet --> reviews
  plan_runner -->|no 1.5 step| reviews["Phase 2: Reviews"]
  reviews -->|no /teams| plan_agent["plan-agent\n(sequential)"]
  reviews -->|/teams modifier| teams_skill["/teams skill\n(parallel)"]
  plan_agent --> approval["REVIEW_COMPLETE\n── HALT for approval ──"]
  teams_skill --> approval

  user_impl["User: /implement (after approve)"] --> impl_skill["/implement skill\n(precondition check)"]
  impl_skill --> impl_agent["implement-agent\n(Phase 3: execute)"]
  impl_agent --> worktree["/worktree-new Mode C"]
  worktree --> code_agent["implement-code-agent\ncode + one-shot build"]
  code_agent --> bta["build-test-agent\nQA chain + local commit"]
  bta --> loop_complete["LOOP_COMPLETE\n(local commit; suggest push+PR+review)"]
  loop_complete --> phase4["Phase 4: Pipeline Tail\n(orchestrator picks QA steps)"]
  phase4 --> tail_complete["TAIL_COMPLETE"]
  tail_complete -->|CI green| phase5["Phase 5: /merge → /worktree-cleanup\n→ optional /handoff"]
```

---

## SCOPE_STATE block

Emitted by `/plan` skill Phase 0 (and by `/review` R0 — same schema). Carried through all child agents. **Full canonical schema (every field, both plan-side and review-side): `~/skills/_shared/scope-state.md` (single source).** The plan-side fields are:

```text
SCOPE_STATE
plan_source: chat|plan_file|none
ui_scope: yes|no        — apps/app/app/(app)/ or apps/app/components/ changes
www_scope: yes|no       — apps/www/ changes
compliance_scope: yes|no      — regulated APIs or rules, as the project profile defines them
ai_scope: yes|no        — lib/ai-*.ts, LLM, prompt
auth_scope: yes|no      — Clerk, auth routes, JWT, session, middleware
dx_scope: yes|no        — ~/skills/, ~/skills/agents/, CLAUDE.md
migration_scope: yes|no — supabase/migrations/
email_scope: yes|no     — docs/email/, Resend, email templates
api_only: yes|no        — only apps/app/app/api/ + lib/ server (no UI, no www)
docs_only: yes|no       — only docs/, CLAUDE.md, .claude/
strategy_change: yes|no — new product feature category, ICP, positioning, GTM
reviewers_needed: <comma-sep list>
teams_mode: yes|no
```

(The review side adds `target`, `merge_base`, `files_changed`, `lenses_selected` — see the single-source schema.) Saved to the plan file header so Phase 3 and Phase 4 can read it without re-classifying.

---

## Phase 0 — Scope Classification (`/plan` skill)

Classify from task description, existing plan file, and `git status`. Derive `reviewers_needed` from the roster in `~/skills/plan/SKILL.md` Phase 0. Emit SCOPE_STATE.

---

## Phase 0a — Pre-plan Context (`/digital-marketer-growth`)

**Trigger:** `www_scope: yes` OR `strategy_change: yes`

Run **`/digital-marketer-growth`** before plan-runner-agent to capture the growth lens: CRO, SEO, PLG, lifecycle, funnel, and GTM context that should shape the plan's scope and priorities.

- **Autonomous** — no user prompt
- Output is a structured growth brief appended to the plan file as `## GROWTH CONTEXT` before plan-runner-agent drafts the checklist
- plan-runner-agent reads this section as part of its domain context
- Skip when neither `www_scope` nor `strategy_change` is set

---

## Phase 1 — Plan Production (`plan-runner-agent`)

- **Agent:** `~/skills/agents/plan-runner-agent.md`
- **Scope:** Read-only except plan file writes; no product code
- **Output:** `PLAN_READY` (path to `.cursor/plans/<slug>.plan.md`)

---

## Phase 1.5 — Plan Hardening (`/design-shotgun` + `/bullet-proof`)

Runs after `PLAN_READY` and before Phase 2 reviews. Both steps update the plan file so reviewers see the hardened version. When both are triggered, they run in **parallel**.

### `/design-shotgun` (UI variant generation)

**Trigger:** `ui_scope: yes` OR `www_scope: yes`

Generates 2–4 UI design variants for the planned feature and appends a `## DESIGN VARIANTS` section to the plan file. Phase 2 reviewers (especially `design-reviewer` and `ceo-reviewer`) critique real options rather than abstract descriptions.

- Autonomous — no user prompt
- plan-runner-agent's checklist already describes the UI goal; design-shotgun produces visual alternatives
- If no meaningful UI variants are possible (e.g. trivial single-component change), it appends a note and exits immediately

### `/bullet-proof` (plan red-team)

**Trigger:** `compliance_scope: yes` OR `ai_scope: yes` OR `auth_scope: yes` OR `migration_scope: yes`

Adversarially stress-tests the draft plan checklist before reviewers see it. Finds missing error handling, wrong ordering, security gaps, and compliance omissions in the plan itself. Appends a `## BULLET-PROOF REPORT` section and revises any checklist items it finds insufficient.

- Autonomous — no user prompt
- Output is a refined plan file; Phase 2 reviewers see the improved version
- Does not expand scope — only tightens what plan-runner-agent already proposed

---

## Phase 2 — Reviews (`plan-agent` sequential | `/teams` parallel)

**Sequential (`plan-agent`):**
- **Agent:** `~/skills/agents/plan-agent.md`
- **Reviewer roster + trigger conditions + sequence:** see `~/skills/_shared/reviewer-roster.md` (single source). Omit reviewers not in `reviewers_needed`; `seo-reviewer` is skipped when `/seo-geo-consultant` is not installed.
- Each review updates the plan file; the next reads it
- **Mobile readiness (design-reviewer):** when the plan has `ui_scope` / `www_scope`, the
  design-reviewer must include a **Mobile readiness** bullet in its plan critique (touch targets,
  split-pane collapse, mobile nav, single-column layout below 768px). This plan-time critique is *verified against
  rendered UI* later by `/mobile-audit` in Phase 4 — the "after a design review" pairing.
- **Output:** `REVIEW_COMPLETE`

**Parallel (`/teams` modifier):**
- **Skill:** `~/skills/teams/SKILL.md` — `/plan /teams` combo
- One teammate per reviewer in `reviewers_needed`, all spawned simultaneously
- Reviewers message each other via mailbox; lead synthesises
- **Output:** `REVIEW_COMPLETE`

**After `REVIEW_COMPLETE`:** `/plan` skill halts for user approval. No code runs until "approve".

---

## Phase 3 — Execute (`implement-agent`)

**Entrypoint:** `/implement` skill (requires approved plan + explicit approval).

### Step 3a — Dirty-tree preflight

Per `~/skills/_shared/git-shipping-hygiene.md` §10:

```bash
git status && git diff && git diff --cached
```

Mixed features → **HALT** (stash or split into separate branches).

### Step 3b — Worktree setup

```bash
bash scripts/cursor-skills/worktree-new.sh <slug> --branch <branch-name> \
  --plan-path <absolute path to .cursor/plans/<slug>.plan.md> \
  --link-modules
```

Use `--install` only when the plan explicitly adds/removes npm packages.

Parse `WORKTREE_PATH`, `HANDOFF_PATH`, `ANCHOR_VERIFIED`, `NODE_MODULES_LINK`, `NPM_INSTALL`. **`worktree-new.sh` writes `.worktree-handoff.md`** (including `CONTEXT_ANCHOR`). Halt if `ANCHOR_VERIFIED` is not `ok`.

### Step 3c — `implement-code-agent`

Spawned with `working_directory = WORKTREE_PATH`. Code + one-shot `npm run build`. On pass → `build-test-agent`. On fail → `report-agent`.

### Step 3d — `build-test-agent` (QA loop)

```
npm run build + npm test (up to 4 runs, max 3 self-heal cycles on build_test / triage_run only):
  self-heal-agent (failure_mode: build_test | triage_run)
  adversarial-validator (red-team)
  post-validate-triage (severity + auto self-heal mandate)
  [when triage ends Auto self-heal: SKIP — closeout path only:]
  documentation-steward (doc delta closeout)
  npm run e2e (Playwright Step 6b — local; max 2 runs per SKIP traversal)
  self-heal-agent (failure_mode: e2e_run — at most one heal; not counted against build+test retry_attempt)
  pr-agent (commit only — no push / no gh pr create by default)  ← suggests push → open PR → review at loop end; no push on any self-heal re-entry
  → LOOP_COMPLETE (local commit + suggested next step) or LOOP_HALTED (report-agent; failure_phase: build_test | triage_run | e2e_run)
```

On triage **`Auto self-heal: SKIP`**, the closeout path is **documentation-steward → `npm run e2e` → pr-agent** (not steward → pr-agent directly). **E2E pass:** **pr-agent** proceeds as before. **E2E fail:** one **`e2e_run`** self-heal, one verification **`npm run e2e`**, then **`report-agent`** halt if still failing — **no push, no PR**. **`e2e_run`** does not increment the build+test **`retry_attempt`** counter (3-cycle budget unchanged).

Normative Step 6b detail: **`~/skills/agents/build-test-agent.md`**.

**Push cadence:** **`~/skills/_shared/push-cadence.md`**. **build-test-agent** and **self-heal-agent** never push. **pr-agent commits locally and does NOT push or open a PR on the default closeout** — it suggests the next step (push → open PR → review); it pushes only on an explicit trigger (user `/push`, `merge_readiness`, `migrations`, `pr_refresh`). **`npm run e2e`** still runs locally on the SKIP path so a red Playwright smoke is caught before any later push.

---

## Phase 4 — Pipeline Tail (post-LOOP_COMPLETE)

Triggered by `/implement` after `LOOP_COMPLETE`. The agent reads SCOPE_STATE and queues the applicable steps below.

**QA tail firing — the orchestrator decides (Vstack law, 2026-12-21; supersedes the old operator gate):** The QA tail is model-invokable and **orchestrator-fired** — the agent running the pipeline decides which steps fire, scaled to the change's **merge tier** (T0 docs → skip the tail; T1 UI → browse/mobile/qa lenses; T2 money/migrations → the full applicable set) and the **current usage budget** (pace to the subscription's rolling windows — queue, don't drop, when a window tightens). Do NOT ask the operator first, and do NOT fire the full tail on trivial diffs. State which steps fired and which were skipped (with the tier/budget reason) in the tail summary:

```
PHASE 4 QA TAIL
tier: <T0|T1|T2>  ·  steps_fired: [...]  ·  steps_skipped: [... — reason]
```

**Agent behaviour when a step can't run:** attempt it, capture the failure reason, include it in the tail summary, and continue. For Step 8 (update-state), proceed autonomously without prompting.

### Tail step matrix (all steps are autonomous — agent decides based on scope)

| Scope trigger | Steps the agent runs | Agent behaviour if unavailable |
|--------------|---------------------|-------------------------------|
| **All non-docs** | **plain security audit** of the diff (parallel with Step 1) — directly hunt injection, authz/tenancy bypass, secret leakage in the changed files (the `/cso` skill is retired: a plain audit request beat it on its own upstream eval, 13:7 on 52 real advisories) | Reports findings; does not block |
| `compliance_scope / ai_scope / auth_scope` | plain security audit, **deep mode** — extend to the callers/consumers of the changed code (blast radius), OWASP + tenancy + prompt-injection lenses | Same |
| `ui_scope` OR `www_scope` | `/browse` → `/agent-browser` fallback | `/browse` (headless) runs first. If it can't test a flow (auth-gated, file uploads, complex interactions), agent automatically falls back to `/agent-browser` (CDP/Chrome) for those specific flows. Reports which tool covered which flows. |
| `ui_scope` | `/qa` Quick tier | After Step 3 (`/mobile-audit`) when ui/www applies; same server as browse; Quick = critical/high only |
| `www_scope` | `/qa` Standard tier + `/benchmark` | After Step 3 when ui/www applies; Standard = + medium severity; benchmark = Core Web Vitals + bundle size |
| `ui_scope` AND `www_scope` | `/qa` Standard + `/benchmark` | After Step 3; `/qa` and `/benchmark` run in parallel with each other |
| `ui_scope` OR `www_scope` | `/mobile-audit` | Runs sequentially right after `/browse` (reuses the running server + viewport switching). Browse is the live visual pass / "design review of rendered UI"; the mobile lens chains directly after it. If no server, degrades to static-only and reports per route. See `~/skills/mobile-audit/SKILL.md`. |
| `ui_scope` OR `www_scope` | `/seo-geo-consultant` | **Intentional scope:** product app (`ui_scope`) gets GEO / metadata / structured-data checks with public-crawl self-skip on auth-gated routes; `www` runs in full. Reports skips and continues. |
| `compliance_scope` | `/compliance-sandbox` *(placeholder: supply your own)* | Runs; if sandbox env vars (`REGULATOR_SANDBOX_*`) not set, reports "sandbox pipeline skipped — env not configured" and continues |
| `compliance_scope` (after pipeline) | `/compliance-feedback` *(placeholder: supply your own)* | Reads cached feedback; reports if none available |
| `email_scope` | *(no tail skill yet)* | Adds "email QA pending — no automated skill" to tail summary |
| `docs_only` | Skip all tail except `/update-state` | — |
| **All non-docs** | `/update-state` (always last) | — |

### Security-audit depth selection

- `compliance_scope` OR `ai_scope` OR `auth_scope` → **deep** (changed files + their callers/consumers; OWASP + STRIDE + tenancy + prompt-injection lenses)
- All other non-docs features → **diff-only** (changed files; high-confidence findings only, zero-noise)
- `docs_only` → skip the security audit

### `/qa` tier selection

- `ui_scope` only → **Quick** (critical/high severity, ~3 min)
- `www_scope` → **Standard** (critical/high/medium, ~6 min)
- Exhaustive tier reserved for explicit user request (`/qa exhaustive`) outside the harness

### Tail execution order

```
Step 1 (parallel, always-first): plain security audit [diff-only|deep]
Step 2 (sequential if server needed): /browse  [ui/www scope]
Step 3 (sequential after browse):  /mobile-audit  [ui/www scope]
Step 4 (after Step 3):  /qa [Quick|Standard] + /benchmark  [ui/www scope; parallel with each other]
Step 5 (sequential):  /seo-geo-consultant  [ui/www scope]
Step 6 (sequential):  /compliance-sandbox  [compliance scope]
Step 7 (sequential):  /compliance-feedback  [compliance, after pipeline]
Step 8 (always-last):  /update-state
```

### Tail summary (returned to user)

After all steps complete or are skipped, the agent emits:

```
TAIL_COMPLETE
steps_run: <comma-sep>
steps_skipped: <comma-sep + reason>
findings: <one bullet per step with key result>
next: "Phase 5 available — reply 'merge' when CI is green"
```

---

## Phase 5 — Landing (`/merge` tier gate → `/worktree-cleanup` → `/handoff`)

Triggered after `TAIL_COMPLETE`. **Vstack law: the agent merges — no operator sign-off, no GitHub CI.** The gate is local: the `/merge` tier gate (tier classify → cross-model review rounds → `npm run gate` / lints + `next build` + `vitest run` on the final head SHA → gate-record PR comment). Runs sequentially.

### Step 5a — `/merge`

Lands the feature PR through the **Vstack tier gate** in `~/skills/merge/SKILL.md` — the ONLY path to `gh pr merge`. Handles tier classification, review-round verification, the local gate, the gate-record comment, the squash merge, and post-merge `main` sync (+ `dev` back-merge where a profile defines one).

- Autonomous once the tier gate is green — the agent does not wait for the operator
- If any gate precondition fails (red gate, unmet rounds, stale SHA, conflicts) → reports which one and halts; does not force

### Step 5b — branch cleanup (worktree or plain)

After successful merge, clean up the feature branch immediately. Two paths:

**Worktree run (Phase 3 used `/worktree-new`):** Run `/worktree-cleanup` per `~/skills/worktree-cleanup/SKILL.md`. This removes the isolated worktree and deletes the merged feature branch.

**Single-checkout run (no worktree):** Run the post-merge habit from `git-shipping-hygiene.md` §8 in full:
1. §8a — check for uncommitted changes on the feature branch **before** switching away
2. §8b — `git fetch origin --prune && git checkout main && git pull --ff-only origin main`
3. §8c — `git branch -D <merged-branch>` (squash-merge requires `-D`)

Then run **§9c branch audit** (`git fetch origin --prune && git branch -v`) and delete any `[gone]` local branches.

- Both paths are autonomous — run immediately after `/merge` completes
- Neither path is skipped; single-checkout runs use the §8 sequence instead of `/worktree-cleanup`

### Step 5c — `/handoff` (autonomous, agent-decided)

After cleanup, the agent decides whether a handoff document is warranted based on session length and complexity:
- **Run if:** session spans multiple tool calls across both `/plan` and `/implement`, or if there are deferred items the next session should know about
- **Skip if:** the change was trivial and everything is captured in the PR description and `/update-state`

When run, produces a `handoff-<repo>-<datetime>.md` in `$TMPDIR` summarising branch, PR URL, what shipped, open items, and suggested next skills.

---

## On-demand review (`/review`) — not part of the autonomous tail

`/review` is the **scope-driven, user-invoked** code-review counterpart to **Phase 2** (which reviews the *plan*). Phase 2 classifies a plan and calls in only the reviewers it warrants; `/review` classifies a **committed diff/branch/PR** (emitting the same `SCOPE_STATE` schema `/plan` uses) and dispatches only the lenses the change warrants — via `/teams` when ≥2 lenses apply, inline when 1 — then `post-validate-triage` → `/self-heal` (if `RUN`).

- **It is explicit and on-demand.** It is **not** the Phase 4 tail: Phase 4 runs a *fixed* scope-driven set automatically after `LOOP_COMPLETE`; `/review` is run deliberately by the user any time before merge and can spin a read-only review team.
- **Relationship to `/qa /teams`:** `/qa /teams` is folded into `/review /teams roster=fixed` — the fixed code+security+browser triad is now reachable via that flag; `/review /teams` (default `roster=scoped`) is the scope-driven form.
- **Skill:** `~/skills/review/SKILL.md` · combo dispatch: `~/skills/teams/SKILL.md` `### /review /teams`.

---

## CONTEXT_ANCHOR — branch and PR tracking

**Problem:** child agents in a long chain re-derive their branch context independently. If any agent is in the wrong working directory, or a stray `git checkout` happened, subsequent agents operate silently on the wrong branch.

**Solution:** `worktree-new.sh` writes `CONTEXT_ANCHOR` into `.worktree-handoff.md` at worktree creation (`ANCHOR_VERIFIED=ok`). Every child receives it verbatim and **must verify** actual git state matches it before doing any work. Mismatch → `ESCALATION` immediately, never continue silently.

### CONTEXT_ANCHOR block (written by `worktree-new.sh` into `.worktree-handoff.md`)

```
CONTEXT_ANCHOR
branch: <exact branch from plan ### PR strategy>
worktree_path: <absolute WORKTREE_PATH from worktree-new.sh stdout>
plan_path: <absolute path to .cursor/plans/<slug>.plan.md>
pr_url: pending   (updated to real URL by pr-agent after push)
migration_prefix: <NNN from NEXT_MIGRATION_NUMBER, or: none>
```

Written by **`worktree-new.sh`** into `.worktree-handoff.md` inside the worktree. **`implement-agent`** reads it verbatim and passes it in every child delegation prompt. **`pr-agent`** updates `pr_url` only.

### Mandatory verification (every child agent — run before any other action)

```bash
ACTUAL_BRANCH=$(git branch --show-current 2>/dev/null)
ACTUAL_ROOT=$(git rev-parse --show-toplevel 2>/dev/null)
EXPECTED_BRANCH="<from CONTEXT_ANCHOR>"
EXPECTED_ROOT="<from CONTEXT_ANCHOR worktree_path>"

if [ "$ACTUAL_BRANCH" != "$EXPECTED_BRANCH" ] || [ "$ACTUAL_ROOT" != "$EXPECTED_ROOT" ]; then
  echo "CONTEXT_MISMATCH: expected branch=$EXPECTED_BRANCH root=$EXPECTED_ROOT, got branch=$ACTUAL_BRANCH root=$ACTUAL_ROOT"
  # Return ESCALATION immediately — do not proceed
fi
```

**If mismatch:** return `ESCALATION` with `topic: context mismatch`, `attempted: anchor verification`, `blocker: actual branch/root does not match CONTEXT_ANCHOR`. The parent (`implement-agent`) re-establishes context and re-dispatches.

### PR URL propagation

- **Default closeout (`push: skipped`):** `pr-agent` commits locally, does **not** push or open a PR, and leaves `CONTEXT_ANCHOR.pr_url` as `pending`. It reports "commits local — next: push, open PR, and review it (run `/push`, or `git push` + `gh pr create` + `/review`)".
- **Explicit trigger only:** when a real `push_trigger` fired (`user_push` via `/push`, `merge_readiness`, `migrations`, `pr_refresh`), `pr-agent` pushes, runs `gh pr create` if no PR exists, and updates `CONTEXT_ANCHOR.pr_url` in `.worktree-handoff.md` with the real URL immediately.
- Phase 5 (`/merge`) reads the PR URL from `.worktree-handoff.md` — never from memory or context alone. A `pending` value means the loop completed without pushing; push + open the PR (`/push`) first.

### Anti-patterns (never do)

- `git checkout <any-branch>` inside a worktree — worktrees are locked to one branch
- Re-deriving branch from `git branch --show-current` without comparing to `CONTEXT_ANCHOR`
- Proceeding after a context mismatch without escalating
- Passing `branch_name` as a bare string between agents — always pass the full `CONTEXT_ANCHOR` block

---

## HARNESS_SPAWNED autonomy rules

When a subagent prompt includes `HARNESS_SPAWNED: true`:

### Auto-decide (no user prompt)
- Technology/library choices fixed by `CLAUDE.md` stack
- Doc routing (follow plan `### Doc delta` + domain router)
- Checklist ordering (dependencies first)
- TypeScript/lint fixes the agent itself introduced
- Formatting, naming (follow existing file conventions)
- Mechanical `AskUserQuestion` prompts inherited from legacy skill preambles

### Never auto-decide (return ESCALATION)
- Whether the problem is correctly framed
- Security or compliance interpretation not fixed in cited docs
- Scope changes adding files or features not in the approved plan
- Design comparison-board choices requiring user taste
- Final approval before Phase 3 code execution
- Any choice that changes PR scope, branch strategy, or user-visible copy

---

## Terminal I/O contract

| Terminal | Meaning | User action |
|----------|---------|-------------|
| `LOOP_COMPLETE` | branch, local commit, summary + suggested next step (push → open PR → review) | Phase 4 tail auto-runs immediately; push/open PR yourself (or `/push`) when ready |
| `TAIL_COMPLETE` | All tail steps done; findings per step | None — Phase 5 fires autonomously via the `/merge` tier gate (agents merge under Vstack) |
| `LOOP_HALTED` | Full report-agent output (`failure_phase` may be `build_test`, `triage_run`, or `e2e_run`) | Fix issue or run `/debug`; E2E halt means no push occurred |
| `REVIEW_COMPLETE` | Plan updated, reviews summarised | Reply **approve** → run `/implement` |
| `PLAN_READY_FOR_APPROVAL` | Plan + reviews done; approval gate | Reply **approve** → run `/implement` |
| `ESCALATION` | Blocker (missing inputs, ambiguity) | Parent resolves / asks user once |

---

## Single-worktree constraint (v1)

Phase 3 spawns **one worktree** per execution. Parallel worktrees for independent plan slices are supported via `/teams` + `/implement /teams` combo. See `~/skills/teams/SKILL.md`.

---

## Backward compatibility

- Bare **`/implement`** after an approved plan → Phase 3 directly. Behaviour unchanged.
- `implement-code-agent` preserves the former code procedure verbatim.
- `build-test-agent` adds **Step 6b** Playwright E2E on triage **SKIP** before **pr-agent** (agent contract is normative).
- Old `implement-agent` Phases 0–2 logic now lives in `plan-agent` + `/plan` skill.
