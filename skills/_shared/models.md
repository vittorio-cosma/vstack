# Models — single source of truth for AI model IDs

**This is the one "moving piece" that is expected to drift over time.** The retired base
layer and the workflow *functioning* are frozen; AI model IDs are the intended exception.
Update model IDs **here** when models change — do not scatter new IDs across agents blindly.

Every agent's `model:` frontmatter must use an ID listed below, and `skills-lint`
validates all pins against this file (its allow-list is parsed from this table).

**Owned by the [`model-policy-agent`](../agents/model-policy-agent.md)** (Vstack meta-agent). It is
live policy, not a frozen pin: the policy agent optimises assignments down to the cheapest capable
tier and bumps them up on review-ledger evidence, logging every move in the Changelog below. Read
this file fresh each run; never assume a static assignment. Invariants that never move: a reviewer
never runs on the producer's model; T2 keeps a heavy-tier floor; the orchestrator runs on
Opus or Sonnet, never the cheap tier; NEVER the separately-billed Anthropic API.

## Current model tiers

| Tier | Model ID | Launch alias | Use for |
|------|----------|--------------|---------|
| **heavy** | `claude-opus-5-6` | `opus` | adversarial QA validation, post-validate triage, plan drafting (Phase 1) |
| **mid** | `claude-sonnet-5-6` | `sonnet` | implementation + its orchestration, reviews of heavy-produced work, docs, summaries, read-only reporting |
| **cheap** | `claude-haiku-4-5-20251001` | — (see caveat) | mechanical / high-volume / distillation tasks |
| **alt-voice** | `claude-opus-5-5` | — (agent `second-voice-reviewer`) | T2 adversarial rounds only (independent heavy voice); never routine T0/T1 reviews |

**Launch aliases** are what the Agent tool's `model` parameter accepts — it takes aliases only,
never full IDs. On the Anthropic API / subscription (Claude Code ≥ 2.1.354) they resolve to
Opus 5.6, Sonnet 5.6, Haiku 5.5 and Fable 5.2. **Cheap-tier caveat:** alias `haiku` resolves to
Haiku **5.5**, not the pinned `claude-haiku-4-5-20251001` — the 4.5 pin is reachable only through
a registered agent definition. Standing question for the model-policy agent: Haiku 5.5 lists at a
fraction of 4.5's price ($0.10/$0.50 per MTok under 100K-token prompts) — evaluate a cheap-tier
refresh. **Alt-voice caveat:** alias `opus` resolves to Opus **5.6**, so the 5.5 alt-voice is reachable
only by dispatching `second-voice-reviewer` with no `model` parameter.

## Fable is the specialist, not the default

The orchestrator runs on `opus`, or on `sonnet` when Opus is limited or the work is routine. Fable, or
whatever later model sits above the heavy tier, is called in for one hard question at a time:

- **Call it when** the heavy tier has failed twice on the same problem, two reviewers disagree on a blocking
  finding, or a decision is both costly to reverse and unclear (an architecture, a migration, a money rule).
- **How:** one agent with `model: "fable"`, `effort: "high"`, one self-contained question and the evidence so
  far. It returns an answer; the caller does the work. Never make it a session's model, a lead, a worker or a
  fleet. Its one other use is standing in for a reviewer, as described below. No approval is needed. Say in the PR or report what it was asked and what it changed.
- **If it is unavailable**, would need paid usage credits (never allowed), or `usage-wakeup.py status` lists it at its limit, continue on the heavy tier.
  Park only the question that needs it (`park --until fable`), and only if nothing else is left to do.

No gate requires it. See "A review slot never waits for one model" below.

## Current agent → tier assignments

| Agent | Tier | Model ID | Effort |
|-------|------|----------|--------|
| `track-lead` | heavy | `claude-opus-5-6` | medium |
| `plan-agent` | mid | `claude-sonnet-5-6` | medium |
| `plan-runner-agent` | heavy | `claude-opus-5-6` | medium |
| `plan-review-agent` | mid | `claude-sonnet-5-6` | medium |
| `implement-agent` | mid | `claude-sonnet-5-6` | medium |
| `implement-code-agent` | mid | `claude-sonnet-5-6` | medium |
| `build-test-agent` | mid | `claude-sonnet-5-6` | medium |
| `self-heal-agent` | mid | `claude-sonnet-5-6` | medium |
| `pr-agent` | mid | `claude-sonnet-5-6` | low |
| `report-agent` | mid | `claude-sonnet-5-6` | low |
| `adversarial-validator` | heavy | `claude-opus-5-6` | high |
| `post-validate-triage` | heavy | `claude-opus-5-6` | high |
| `second-voice-reviewer` | alt-voice | `claude-opus-5-5` | high |
| `documentation-steward` | mid | `claude-sonnet-5-6` | medium |
| `model-policy-agent` | mid | `claude-sonnet-5-6` | medium |
| `learning-agent` | mid | `claude-sonnet-5-6` | medium |

Effort policy: see **"Effort policy — stage × task"** below for the full matrix and per-model
floors. Summary: medium default; the two heavy QA agents and the alt-voice reviewer run **high**; the two mechanical slices
(`pr-agent`, `report-agent`) run **low** (Anthropic: "low for subagents or simple tasks") and
remain cheap-tier candidates pending an eval round. `plan-runner-agent` sits on the heavy tier
because plan quality drives every downstream token (Anthropic: start on Opus; Opus 5.6 medium
costs less per finished task than Sonnet 5.6 xhigh and scores higher).

**Money-path worker override (eval-backed).** When the task touches the T2 money paths —
the ones the project profile marks T2 (e.g. `lib/billing/**`), `lib/connectors/**`, `supabase/migrations/**`, auth/tenant —
the orchestrator launches `implement-code-agent` (and any generic implementation spawn) on the
**heavy** tier: `model: "opus"` + `effort: "medium"` at spawn (the launch alias overrides the
registered mid pin — see "How a pin takes effect"). Evidence:
a private worker-tier eval (its task material is not published) — the mid worker made silent
errors on the money-path tasks that the heavy worker passed; on non-money tasks the tiers tied
and the mid pin's ~45% cost saving stands.

> Meta-agents sit at the mid tier; the `model-policy-agent` may self-escalate to the heavy tier for
> a deep ledger analysis (a per-process override, allowed by the ladder). The usage pacer is a
> script plus L0 judgment, not an agent — it has no pin (see
> [`usage-pacer.md`](usage-pacer.md)).

## Cross-model review slot — pick by producer and tier

The gate invariant only says the reviewer never runs on the producer's **exact model ID**. **Which**
other model fills the slot is decided here, scaled by merge tier: optimise routine reviews for
wall-clock, reserve the slow heavy voices for the money paths.

| Producer model | T0 / T1 reviewer | T2 rounds (≥2 different model IDs, ≥1 cross-family) |
|----------------|------------------|------------------------------------------------------|
| heavy `claude-opus-5-6` | mid `claude-sonnet-5-6` | mid round (cross-family) + alt-voice `claude-opus-5-5` round (cross-version) |
| legacy heavy `claude-opus-5-5` (interactive sessions pinned in user settings) | mid `claude-sonnet-5-6` | heavy `claude-opus-5-6` round (cross-version) + mid `claude-sonnet-5-6` round (cross-family) |
| `claude-fable-5` / Fable 5.x (interactive sessions) | mid `claude-sonnet-5-6` | mid round + heavy `claude-opus-5-6` round |
| mid `claude-sonnet-5-6` | heavy `claude-opus-5-6` | heavy `claude-opus-5-6` round + alt-voice `claude-opus-5-5` round (both cross-family) |

Rules:

- **The default cross-model reviewer for T0/T1 is the mid tier** (`claude-sonnet-5-6`), whatever
  non-mid model produced the code. Evidence: every Vstack cross-model review that caught a real
  blocker ran on Sonnet; Fable on a trivial diff buys latency, not findings.
- **The alt-voice (`claude-opus-5-5`, agent `second-voice-reviewer`) fills a review slot only in T2
  adversarial rounds**, where it satisfies the heavy-tier floor when the producer was Opus 5.6.
  Never assign it to a T0/T1 review.
- **A review slot never waits for one model.** If the model named in the table is unavailable (usage
  limit, outage, not on the plan), fill the slot now with any other model that keeps the rules: mid
  tier or above (never the cheap tier), not the producer's exact ID, the two T2 rounds on different IDs, at least one round heavy-class and at
  least one cross-family. For an Opus 5.6 producer, Fable may stand in for Opus 5.5:
  launch `adversarial-validator` with `model: "fable"`, `effort: "high"`.
  Record the substitution in the gate record. Defer the merge only when no valid combination is
  available. **Fable is never required**: a plan, PR or note that says "needs a Fable review" means
  "needs the T2 rounds in this table".
- **If `second-voice-reviewer` is missing from a session's agent list** (the session started before it
  was registered), run it headless from the PR's worktree, on the subscription:
  `env -u ANTHROPIC_API_KEY claude -p --agent second-voice-reviewer --model claude-opus-5-5 --effort high "<PR, head SHA, scope>"`.
- Every T2 row above keeps at least one heavy-class round — heavy-class = `claude-opus-5-6`,
  `claude-opus-5-5` or Fable 5.x, per the floor definition in
  [`model-policy-agent.md`](../agents/model-policy-agent.md) — so the heavy-tier floor invariant
  holds in all producer cases.
- No cheap-tier (`claude-haiku-4-5-20251001`) producer row — intentional: the cheap tier never
  produces review-gated code; if that ever changes, add its row here first.
- **Model identity binds at the exact model ID, not the family name (study-backed 2026-12-22;
  supersedes the earlier "a different Opus version number is NOT a valid second model" rule).**
  Same-name versions are separate training runs with generation-sized behavioral gaps: Opus
  5.5 → 5.6 moved FrontierCode 2.0 from 31.4% to 56.0% at medium effort and Artificial Analysis'
  medium-effort index from 45 to 59, with *different* failure surfaces (5.5 still wins some
  office/medical benchmarks 5.6 regressed on). Error-correlation research: resampling the *same*
  model ≈ 0.68 pairwise error correlation, a same-family cross-version panel ≈ 0.52, cross-family
  ≈ 0.47 — a different version of the same family captures most of the available review
  independence; cross-family adds a real but smaller residual. Consequences:
  1. A same-family **different-version** reviewer (e.g. `claude-opus-5-5` producer →
     `claude-opus-5-6` reviewer) IS a valid cross-model reviewer for T0/T1 and may fill one of
     the T2 rounds.
  2. LLM judges also show **family-preference leniency** (they score their own family's output
     higher, a bias separate from correlated blind spots), so on T2 money paths **at least one
     round stays cross-family** — the residual correlation and the leniency bias are priced only
     where mistakes are expensive.
  Reachability: launch aliases resolve to each family's *current* version only. A reviewer on an
  older version needs a registered agent with a full-ID pin, which is what `second-voice-reviewer` is.
- **Same model ID + different prompt/sub-agent does NOT satisfy the cross-model invariant.** Fresh
  context removes anchoring bias, not weight-level shared blind spots (resampled same-model error
  correlation ≈ 0.68 vs ≈ 0.47 cross-family). It may run only as an *extra* confirmation round on
  top of a true cross-model round, never instead of one.

## Effort policy — stage × task

Effort is set by `effort:` frontmatter on registered agents, or passed explicitly on generic
spawns (see "How a pin takes effect" below). Anthropic defaults, re-read 2026-12-22: Opus 5.6 /
Sonnet 5.6 / Haiku 5.5 default **medium**; Fable 5.x and Opus/Sonnet 5.5 default **high**.
Guidance: "low for subagents or simple tasks"; minimum high for intelligence-sensitive work;
xhigh only where a gain is measured (FrontierCode 2.0: Sonnet 5.6 xhigh ≈ 2–3× medium's tokens
for +5.5 points).

| Stage / task | Tier | Effort | Why |
|--------------|------|--------|-----|
| Plan drafting (Phase 1) | heavy | medium; **high** when the plan scopes T2 money paths | 5.6's effort curve is flat at medium; plan quality drives every downstream token |
| Implementation — routine | mid | medium | worker-tier eval: parity at medium; xhigh is 2–3× tokens |
| Implementation — money paths | heavy (override) | medium | worker-tier eval; Opus 5.6 holds quality at medium |
| Build/test loop + self-heal | mid | medium | the gate itself catches failures |
| Mechanical slices (pr, report) | mid | **low** | "low for subagents or simple tasks"; no judgment in the slice |
| T0/T1 cross-model review | mid | medium | ledger: every real blocker was caught by Sonnet at this setting |
| T2 adversarial rounds | heavy / alt-voice | **high** | heavy floor; long reasoning before the verdict measurably reduces harmful judge self/family bias |
| Post-validate triage | heavy | high | the ship/merge decision is intelligence-sensitive |
| Docs / reporting / meta-agents | mid | medium | model default |
| Orchestrator (interactive session) | heavy; mid when Opus is limited or the work is routine | medium; high for long autonomous runs | operator's choice, 2026-12-30; never the cheap tier |
| Specialist question | Fable 5.x | high | one question, one answer; see "Fable is the specialist" |

Per-model floors — effort sensitivity differs **by version**, not by family name:

- `claude-opus-5-6` / `claude-sonnet-5-6` / Haiku 5.5 — flat effort curves; **medium** is the safe
  default; raise only on review-ledger evidence.
- `claude-opus-5-5` — **never below high**: its quality falls steeply as effort drops (Artificial
  Analysis medium-effort index 45 vs 59 for Opus 5.6 at the same list price). This bites
  interactive sessions still pinned to it in user settings — standing recommendation: move that
  pin to the `opus` alias.
- `claude-fable-5` / Fable 5.x — high; single questions only.
- cheap tier — low/medium, mechanical distillation only.

## How a pin takes effect in Claude Code (read before trusting any pin)

A `model:`/`effort:` line in `~/skills/agents/*.md` binds **only when the file is registered as a
Claude Code agent** — Claude Code reads agent definitions from the project's `.claude/agents/` and
the user-level `~/.claude/agents/`, never from `~/skills/agents/` itself. The install is a
symlink per agent file into `~/.claude/agents/` — run **`bin/install-agents.sh`** (idempotent;
undo: delete the links; the lint warns per unlinked agent). The links point at the working tree,
so the live pins follow whichever branch `~/skills` has checked out. An **unregistered** file
used as a pasted prompt inherits the session's model at the model's default effort — which is how
the whole fleet ran before 2026-12-22 (d). Dispatch a harness agent by its registered name
(`subagent_type: "<agent-name>"`); a generic spawn must carry an explicit launch alias + effort
(see `_shared/subagent-delegation.md`, *Model binding*).

**Registration side-effect (open item for the model-policy agent):** registered agents are
auto-delegable in every project — the session can pick them from their `description` alone.
`disable-model-invocation:` is a *skill* field and is believed ignored in agent frontmatter
(unverified against docs). Agents with side effects (`pr-agent` commits/pushes, `self-heal-agent`
edits) should get "only when dispatched by X" descriptions if stray auto-delegation is ever
observed.

Precedence, first match wins (per the sub-agents doc, re-verified 2026-12-22):

1. `model` passed on the Agent-tool call — **aliases only** (`sonnet`/`opus`/`haiku`/`fable`).
2. `model:` in the registered agent definition — full IDs allowed (this file's pins).
3. `CLAUDE_CODE_SUBAGENT_MODEL` env var (currently unset).
4. The parent's model (session model for top-level spawns).

Effort: `effort:` frontmatter governs the agent unless `CLAUDE_CODE_EFFORT_LEVEL` is set
(currently unset — it would override everything). The top-level `effortLevel` settings.json key is
**ignored for Opus/Sonnet/Haiku 5.5+ and Fable 5.2+** and configures the main session only, never
subagents. An orchestrator launching generic (non-registered) workers must therefore pass the
tier's **launch alias** and effort explicitly on the Agent call.

## How to update models over time

1. Edit the Model ID(s) in the tables above.
2. Update the matching `model:` / `effort:` lines in the affected `~/skills/agents/*.md` file(s).
3. Run `bash ~/skills/bin/skills-lint.sh` — it re-parses the two tables above (tiers +
   assignments, not the changelog) as the allow-list and flags any agent pin or effort value that
   doesn't match. Commit only when the lint passes.

> Note: registered Claude Code agent frontmatter takes a concrete model ID (it can't indirect
> through a variable), so agents pin the ID directly — this file is the canonical record, the
> lint is the consistency gate, and the `~/.claude/agents/` symlinks are what make the pins live.

## Changelog

Maintained by the `model-policy-agent`. One dated entry per assignment change, with the evidence
(which PRs / findings / dates) that justified it. The operator reviews this at will — it is the
audit trail for cost/quality moves.

- **2026-12-30 (c)** — The orchestrator runs on Opus or Sonnet instead of "highest available"; Fable becomes a
  specialist called in for single hard questions. Evidence: operator directive. Also, Fable has its own weekly
  limit, and an orchestrator session hit it on 2026-12-28 with three days left to the reset. Review slots are
  unchanged. Undo: revert this commit.
- **2026-12-30 (b)** — Added `track-lead` (heavy, medium): the sub-orchestrator that plans and runs one
  track when several run in parallel. Heavy because it decomposes and routes work, where mistakes cost
  the most, as with `plan-runner-agent`. Evidence so far: one two-track trial on 2026-12-31, both tracks
  delivered. Trial the mid tier once some real tracks have landed. Its workers and reviewers keep their
  existing tiers. Undo: revert this commit.
- **2026-12-30** — Alt-voice `claude-fable-5` → `claude-opus-5-5`; Fable is now optional everywhere.
  Evidence: operator directive ("make it so Fable is not a blocker"); T2 PRs from Opus 5.6 sessions
  had passed other checks but could not merge because the table required a Fable round while Fable was
  at its usage limit. Changes: new agent `second-voice-reviewer` pinned to Opus 5.5 at high (served on
  the subscription, checked this date); new rule that a slot never waits for one model;
  `model-policy-agent.md` guardrail aligned with entry 2026-12-22 (g), which it still contradicted.
  Still required: never the producer's exact ID, one heavy-class round, one cross-family T2 round.
  Changed: Opus 5.5 now counts as heavy-class, so for an Opus 5.6 producer the floor rests on an older
  model; watch its findings against Sonnet's in the review ledger.
  Trade-off: for an Opus 5.6 producer the second voice is now same-family (error correlation ≈0.52
  vs ≈0.47 cross-family), so the Sonnet round carries the cross-family check. Undo: revert this commit.
- **2026-12-22 (g)** — Version-granular model identity + stage×task effort matrix, after operator
  pushback ("opus 5.5 is totally different than opus 5.6") and a web study. Findings: pairwise
  error correlation ≈0.68 resampling one model / ≈0.52 same-family panel / ≈0.47 cross-family
  (LLMs-as-a-Jury, arXiv 2607.10139); same provider/architecture models have the most-correlated
  errors (Kim et al., ICML 2025); LLM judges favor their own family — a leniency bias separate
  from correlated errors (arXiv 2508.06709, 2609.17857, 2604.06996); Opus 5.5→5.6 is a
  generation-sized jump (FrontierCode 2.0 31.4→56.0 at medium; AA medium index 45→59) and 5.5 is
  effort-steep where 5.6 is flat (Artificial Analysis). Changes: review-slot identity now binds
  at the exact model ID (replaces the "different Opus version is NOT a valid second model" rule);
  added the `claude-opus-5-5` producer row — its T2 = Opus 5.6 cross-version round + Sonnet
  cross-family round, Fable no longer forced (operator: Fable was overkill there); every T2 keeps
  ≥1 cross-family round (leniency bias + residual correlation, priced only on money paths); new
  "Effort policy — stage × task" section with per-model floors (Opus 5.5 never below high);
  `pr-agent`/`report-agent` effort medium → low (Anthropic: low for mechanical subagent slices);
  `review/SKILL.md` R2 rule made version-granular. Undo: revert this commit.
- **2026-12-22 (f)** — Money-path worker override added after the worker-tier eval
  (private; its task material is not published): 6 real past
  tasks re-run old (`claude-opus-5-5` inherited) vs new (`claude-sonnet-5-6` medium pin) from the
  pre-fix commits, graded by the real fixes' held-out tests. Old won both genuinely-decided tasks
  — both money paths; 4 ties. New
  was ~45% cheaper / ~35% faster. Applied the brief's "revert quality drops on expensive-mistake
  jobs": implementation work on `lib/billing/**`, `lib/connectors/**`,
  `supabase/migrations/**`, auth/tenant launches on the heavy tier (`opus`/medium) via launch
  alias; all other assignments unchanged. Undo: delete the override paragraph + this entry.
- **2026-12-22 (e)** — Hardening after the cross-model adversarial round (Sonnet reviewer,
  Fable producer; verdict FAIL → fixed). Blocking findings: dispatch docs never told callers to
  launch harness agents by registered name, so pins still wouldn't bind through `/implement` Mode C
  or the plan-stage special reviewers (fixed in `_shared/subagent-delegation.md` *Model binding*,
  `worktree-new/SKILL.md` Mode C, `agents/plan-agent.md`); `/review` always ran the Opus-pinned
  `adversarial-validator` even for an Opus producer (fixed: reviewer-model rule in
  `review/SKILL.md` R2 — launch alias overrides the pin); lint's allow-list sed range silently
  widened to the changelog if a heading was renamed, and the sync check passed on zero parsed rows
  (fixed: heading guards, empty-parse FAIL, bidirectional file↔table check, exactly-one-row rule).
  Also: `bin/install-agents.sh` (idempotent registration + lint WARN per unlinked agent),
  INDEX.md agents table now shows tiers instead of stale IDs, and the second CCPM launch template
  (`structure.md`) got model+effort like `execute.md`. Undo: revert this commit.
- **2026-12-22 (d)** — Made the pins real + effort policy. Found that NO agent pin was in effect
  in Claude Code: nothing was registered in any `.claude/agents/` dir, so every harness agent
  inherited the session model (observed session: `claude-opus-5-5` pinned in user settings / a
  Fable orchestrator). Changes: (1) all agents in `~/skills/agents/` registered via symlinks in
  `~/.claude/agents/`; (2) `effort:` added everywhere (medium default, high for the two heavy QA
  agents) and `model:` added to the 8 previously unpinned agents — `plan-runner-agent` to heavy
  (Anthropic guidance: start on Opus; FrontierCode 2.0: Opus 5.6 medium $1.35/task 56.0% vs
  Sonnet 5.6 xhigh $1.61/task 52.1%), the rest to mid; (3) launch-alias column + Claude Code
  mechanics section added; (4) `skills-lint.sh` now parses only the two policy tables (the old
  grep accepted retired IDs from this changelog) and validates effort values. Evidence: docs
  re-verified 2026-12-22 (sub-agents + model-config pages); session audit this date. Undo: delete
  the symlinks, revert this commit.
- **2026-12-22 (c)** — Tier refresh: mid `claude-sonnet-4-6` → `claude-sonnet-5-6`; heavy
  `claude-opus-4-8` → `claude-opus-5-6`. All 7 agent frontmatter pins (5 mid, 2 heavy) + the
  review-slot table + the T2-floor prose in `model-policy-agent.md` updated together; alt-voice
  `claude-fable-5` and cheap `claude-haiku-4-5-20251001` unchanged; invariants untouched. Evidence:
  entry (b) below — 5.6 models announced 2026-12-21 at unchanged list price, both IDs empirically
  served on the operator's Max subscription; gate condition met 2026-12-22 (operator ran
  `npm i -g @anthropic-ai/claude-code@latest`, CLI 2.1.183 → 2.1.355 ≥ 2.1.354); operator
  explicitly approved the refresh. Strictly newer same-line models at equal cost — watch the
  review ledger as usual for regressions.
- **2026-12-22 (b)** — Factual correction: removed the "there is no Opus 5" aside — Claude Opus 5.6
  (`claude-opus-5-6`) and Sonnet 5.6 (`claude-sonnet-5-6`) were announced 2026-12-21 and are
  EMPIRICALLY VERIFIED served on the operator's Max subscription via explicit `--model` IDs (control
  test: a bogus ID errors, so the pass is real). The same-family rule is unchanged. NOTE for the
  `model-policy-agent`: this is standing evidence for a tier refresh (mid → `claude-sonnet-5-6`,
  heavy → `claude-opus-5-6`) — same list price as predecessors per the announcement; gate it on the
  CLI being ≥ v2.1.354 (picker/alias support; operator was on 2.1.183) and update the agent
  frontmatter pins + this allow-list together, per "How to update models over time".
- **2026-12-22** — Added the "Cross-model review slot" table and restricted `claude-fable-5`
  (alt-voice) to T2 adversarial rounds only; T0/T1 cross-model reviews now default to the mid tier
  (`claude-sonnet-4-6`). Evidence: operator report 2026-12-22 — a trivial review auto-resolved to
  Fable 5 and took far too long; the review ledger shows every blocker-catching cross-model round
  (Steps 5–8 NO-SHIPs) ran on Sonnet. No agent-pin changes.
- **2026-12-21** — Registered the two Vstack meta-agents at the mid tier:
  `model-policy-agent` and `learning-agent` (`claude-sonnet-4-6`). No change to existing
  assignments. Evidence: Vstack migration Step 5 (stand up the meta-agents); plan
  `docs/architecture.md`, model policy and meta-agents. This is the inaugural
  entry — future rows record tier bumps up/down from the review ledger.
