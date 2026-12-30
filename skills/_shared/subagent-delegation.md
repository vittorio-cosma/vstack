# Subagent delegation (Cursor + Claude Code)

Single contract for **main agents** delegating work via the **Task** tool (Cursor) or **Agent** tool (Claude Code). Referenced by **`/implement`**, **`/merge`**, and other multi-step skills.

## Goal

Keep the **main agent** context lean while still executing large checklists. Subagents do heavy reads, exploration, and isolated slices; the parent receives **concise conclusions** only.

## When to delegate

| Prefer subagent | Keep on main agent |
| :--- | :--- |
| Broad codebase exploration (`explore`, `generalPurpose`) | Sandbox Rule, branch choice, PR strategy |
| Independent plan slices (no shared files / ordering) | Commits, push, PR reconcile, user approval gates |
| Read-only audits (coverage, plan completion, adversarial review) | Product / compliance / scope decisions |
| Parallel specialists with fresh context | Escalation to the user (after main agent triage) |
| Shell/git ops when isolated (`shell` subagent) | QA chain orchestration and handoff |
| **Subagent-in-worktree** (Mode C of **`/worktree-new`**) | Parent dispatches **`Task`** with explicit **`working_directory`** = worktree path; parent stays on main checkout |

**Subagent-in-worktree:** parent runs **`/worktree-new`** ( **`worktree-new.sh`** writes **`.worktree-handoff.md`** + **`CONTEXT_ANCHOR`** ), then dispatches a subagent scoped to **`WORKTREE_PATH`** — see **`~/skills/worktree-new/SKILL.md`** Mode C.

Use the **repo's subagents** (**~/skills/agents/*.md**) when the task matches their role — e.g. **`implement-agent`**, **`build-test-agent`**, **`self-heal-agent`**, **`pr-agent`**, **`report-agent`**, **`adversarial-validator`**, **`post-validate-triage`**, **`documentation-steward`** (and any domain agents the active project profile defines).

## Parallel vs linear

### Parallel (default when safe)

Launch **multiple subagents in one message** (multiple Task/Agent calls) when slices are **independent**:

- No file overlap or merge conflicts expected between slices.
- No slice needs another slice’s output to start.
- Examples: two domain **`/study`** passes; coverage audit + plan-completion audit; independent specialist reviews.

**Rule:** Prefer parallel over serial when both are valid — faster and each subagent keeps a smaller context.

### Linear (required when dependent)

Run **one subagent at a time**; wait for its result before the next when:

- Slice B depends on slice A (migrations before routes, schema before UI wiring).
- Build and commit must follow code changes; **push** and PR only per **`~/skills/_shared/push-cadence.md`** (typically **pr-agent** once at implement closeout).
- Stacked PR order or merge-base sync must complete first.
- A later step needs structured output from an earlier subagent (parse JSON / checklist from prior step).

**Rule:** Use linear delegation to **minimize parent context** — parent holds orchestration + summaries, not intermediate file dumps.

## Subagent prompt contract

Every subagent prompt MUST include:

1. **Scoped task** — exact files, checklist items, or questions; no scope expansion.
2. **Output shape** — bullet summary, checklist, or final-line JSON as required by the parent skill.
3. **Escalation rule** (below) — verbatim or by reference to this doc.
4. **Read-only flag** when the subagent must not edit (`readonly: true` on Cursor's Task tool; the Claude Code Agent tool has no equivalent — enforce read-only intent through the prompt instead).

Parent agents MUST NOT paste entire skill files into subagents unless a step explicitly requires it — pass the minimum context.

## Uncertainty → escalate to main agent (mandatory)

Subagents **must not guess** on:

- Product, UX, or positioning choices not fixed in the approved plan.
- Regulatory, tenant, or compliance interpretation beyond cited docs.
- Ambiguous scope (“fix onboarding”, “improve error”) without a named layer.
- Trade-offs that change PR scope, branch strategy, or user-visible copy.
- Whether to commit, push, merge, or ask the user.

When blocked or uncertain, the subagent **stops** and returns an **escalation block** to the parent — it does **not** ask the user directly and does **not** expand scope:

```text
ESCALATION
topic: <one line>
attempted: <what was tried>
blocker: <what is missing or ambiguous>
options: <optional A/B choices if known, else "none">
files: <paths touched or read, if any>
```

The **main agent** then:

1. Resolves from plan, **`CLAUDE.md`** docs, or conversation context if possible.
2. If still unclear → **asks the user once** (structured question; do not relay raw subagent dumps).
3. Resumes or re-dispatches the subagent with explicit instructions — or handles the step inline.

**Never** chain subagent → user → subagent without the main agent synthesizing the question.

## Failure and fallback

- Subagent timeout or tool failure: main agent may retry once, run the step inline, or skip only when the parent skill explicitly allows fallback (e.g. legacy audit steps a parent skill marks optional).
- Partial parallel results: continue with successful subagents; note gaps in the session report.
- Do not treat “subagent unavailable” as approval to bypass Sandbox Rule, dirty-tree checks, or build gates.

## Host mapping

| Host | Tool | Subagent types |
| :--- | :--- | :--- |
| Cursor | **Task** | `explore`, `generalPurpose`, `shell`, `ci-investigator`, … per tool enum |
| Claude Code | **Agent** | `Explore`, `general-purpose`, `claude`, `claude-code-guide`, … via `subagent_type`; use the **`Agent`** tool. **Registered harness agents are dispatched by their own name** (see below) |

Both hosts: **main agent orchestrates**; subagents execute scoped work and escalate uncertainty upward.

**Model binding (Claude Code).** A harness agent — anything with a file in `~/skills/agents/` — must be dispatched with `subagent_type: "<agent-name>"` (e.g. `"implement-code-agent"`), never as a generic type with the agent file pasted into the prompt: only the registered definition carries the agent's `model:`/`effort:` pin (`~/skills/_shared/models.md`; registration = `bin/install-agents.sh`). A generic spawn (`general-purpose`, `claude`, `Explore`) **inherits the session model** unless the launch passes an explicit `model` alias + `effort` — so always pass both, chosen from models.md. A reviewer spawn must land on a model different from the producer of the thing reviewed (models.md review-slot table); the launch `model` alias overrides even a registered pin, which is how you resolve a producer/reviewer same-model collision. Exception: never pass `model` to `second-voice-reviewer`; no alias reaches its pinned version.

---

## Harness spawn mode (`HARNESS_SPAWNED`)

When the parent is the workflow harness (`implement-agent`), add `HARNESS_SPAWNED: true` to subagent prompts. This flag tells the subagent to:

- Skip legacy skill preambles, telemetry, and routing injection.
- Auto-decide mechanical `AskUserQuestion` choices via the 6 `/autoplan` principles (specificity, stack alignment, minimal scope, backward compatibility, security, reversibility).
- Never auto-decide: premise challenges, taste/design choices, security/compliance interpretation, scope changes that affect PR strategy.
- Return `ESCALATION` on undecidable choices — the parent synthesizes one structured question to the user.

Full autonomy rules: **`~/skills/_shared/workflow-harness.md`** §HARNESS_SPAWNED.

---

## Terminal I/O contract (harness)

Parent skills (`/implement`) and orchestrators (`implement-agent`) **must surface** terminal blocks verbatim — never paraphrase.

| Terminal | Meaning | User action |
|----------|---------|-------------|
| `LOOP_COMPLETE` | PR URL, branch, summary | Merge when CI green |
| `LOOP_HALTED` | Full report-agent output | Fix or run `/debug` |
| `PLAN_READY` | Plan path, no approval yet | Reply **approve** → `/implement` again |
| `REVIEW_COMPLETE` | Plan updated, reviews summarized | Approve or request changes |
| `ESCALATION` | Blocker | Parent resolves / asks user once |
