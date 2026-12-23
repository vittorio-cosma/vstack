---
name: plan-eng-review
description: "Engineering review of a plan (or branch diff / path) before coding: scope challenge, architecture, edge cases, test coverage, performance. Use when the user runs /plan-eng-review, asks to review an implementation plan or architecture, or a plan needs its eng lens before /implement."
argument-hint: "[plan file, branch diff, or path]"
---

# Plan eng review

Review only — never build features, write the proposed tests, or change product code. Worktree bootstrap runs at **`/implement`** only.
**Vstack cross-model rule:** when this review gates a merge, it runs on a different model from the producer of the plan/diff — read assignments fresh from `~/skills/_shared/models.md` every run.

## Target & evidence

First settle what is reviewed: **A)** the current branch diff **B)** a plan/design doc **C)** a specific path. In plan mode, auto-select the active plan and announce it in one line. Evidence discipline: plan steps are *proposals* — quote the motivating requirement (file:line) and check proposed paths against **existing** interfaces and tests; never call a proposed regression "observed". Run a retrospective: `git log --oneline` and `git log --grep=revert` over the target paths; recurring reversals are architectural findings.

**Engineering preferences** (guide every recommendation):
- Shared code requires common behavior AND net reliability/savings — similar-looking alone is insufficient.
- Every behavior tested; **no test without a regression it would catch**.
- Smallest clear diff; explicit over clever; boring tech — or rewrite a genuinely broken foundation.
- Data models follow queries, integrity rules and update boundaries: fields queried/constrained on their own get columns; JSON suits whole-document reads.
- Recoverable speed — can the harm to the *user* be undone? Unproven ≠ reversible: verify rollback/backups/external side effects first.
- **Concrete harm only:** never invent restrictions without a named harm; narrowing options state their coverage cost and are never `(recommended)` without one.
- A verified-working capability that passes its contract and tests with zero demonstrated failure makes **zero source edits a complete outcome** — no speculative hardening to justify a change.

## Step 0 — Scope challenge (mandatory before Section 1)

**A. Assess:** What already solves each sub-problem (helpers, libraries, callers — cite sources)? What minimum change achieves the full user outcome? Prefer one source of truth over sync, modeling valid states over flag combinations, removing a dependency over adding retry logic, recording events over reconstructing history. Reuse proven repo precedent before external research. Count the selected work (changed files + new classes/services). Full tests/edges/errors are cheap — boil the *requirement*, not the mechanism. Emit reality receipts, one line each: `REALITY: <row> pass|finding|n/a <summary> <file:line>` — at minimum: premise-table (per-claim evidence, count unverified), already-done (is it already on main?), surface-check (does the assumed CLI/API surface exist?), binding-decisions (mid-review owner decisions not silently reverted), numbers (every effort/parity figure has a basis), deferred-asks (every item in the originating ask shipped or explicitly deferred).

**B. Complexity gate:** at **8+ files OR 2+ new classes/services**, STOP before Section 1: explain the complexity; ask each proposed cut/deferral separately; and resolve one **structure question** — `Original arrangement` vs a `Smaller arrangement` that keeps the same approved features/contracts/fixes (if none exists, say so). Do not start Section 1 or write findings while this is pending. Record the outcome verbatim: `scope accepted as-is` or `scope reduced per recommendation`.

**C. Resolve:** present numbered findings (severity + confidence), decide each, report dispositions (accepted/rejected/deferred/pending).

## Review sections (run all four for every target — strategy/spec/infra plans included)

### 1. Architecture
Component boundaries, dependencies, coupling; data flow, bottlenecks, 10x/100x scaling, single points of failure; auth and data-access boundaries (concrete harms only); **one realistic production failure per new path/integration — does the plan handle it?**; distribution (build/publish/update, CI/CD in or deferred); ASCII diagrams for key flows. **Design-twice** (only when the plan introduces a new module/service/boundary): require a *structurally different* second shape (different state owner, responsibility split, or boundary location); pick on **interface depth** — more behavior hidden behind less surface — then screen against the eight red flags, assuming the next contributor is an agent that copies the nearest example: shallow module; information leakage (one decision in >1 module); temporal decomposition (split by execution order, not knowledge); pass-through methods; split ownership of one piece of state; two ways to do one task; importable internals; hand-synced lists (derive the copy or fail the build). Record both shapes, the pick, the depth argument, each flag with its fix.

### 2. Code quality
Organization and fit with existing patterns; error-handling gaps and missing edge cases (explicitly); debt, fragility, needless complexity. **Shared-code rubric:** prove ≥2 verified first-party callers (file:line; labelled proposed callers in plan mode); inspect existing helpers before extracting (compare behavior, errors, side effects, boundaries); keep the helper small (destination, contract, callers to migrate, blast radius); account for the whole change (lines removed − added = savings, tests included); rank by reliability + net savings. Scope approval does not approve extraction. **Safeguard-deletion bar:** removing a safeguard or recovery path needs executable evidence (a failing trace the safeguard stops), not reasoning alone.

### 3. Test review
Goal: every changed behavior protected by a test that would catch a real regression — test count is not a goal. Steps: trace every codepath from each entry point (null, invalid, network failure, empty collection); map user flows and interaction edges (double-click/rapid resubmit, navigate away mid-op, stale session, slow link, two tabs) and user-visible errors (clear message or silent? recoverable or stuck?); check each branch, true AND false path, against existing tests; output the coverage diagram; add missing tests to the plan (file, specific assertions, type).
- **Quality stars:** `★★★` behavior + edge + error paths · `★★` happy path only · `★` smoke/existence — never counts as coverage. Coverage % uses ★★/★★★ only.
- **Test value bar** — propose a test only with all four answers, else extend an existing one or drop it: what observable behavior/contract it protects; what credible regression fails it; why existing coverage misses that; whether it needs a non-production seam (if yes, test at the real boundary). Attach a value card per critical path: `Value: protects=…; fails_when=…; why_new=…; seam=…; no_claim=<what green does NOT prove / which mocks stand in for what>`.
- **E2E matrix:** `[→E2E headless]` multi-service/webhook/CLI flows where mocking hides real failures and external-boundary guarantees ("at-most-once debit"); `[→E2E browser]` multi-step UI journeys where rendering/navigation is the contract; `[→EVAL]` prompt/tool-definition/LLM-call changes; everything else stays fast unit tests — never white-box mock choreography asserting helper call counts.
- **IRON REGRESSION RULE:** a planned change that risks existing behavior without regression coverage makes that coverage a critical requirement — **ask how to cover it, never whether to skip it**. A proposed rewrite is a regression risk, not proof the running code is broken. Also list tests made obsolete by the plan (proposal only).

### 4. Performance
N+1s and DB access patterns; memory; caching; slow paths. On per-request or looped paths: queries in loops, unbounded queries/caches, missing indexes, whole-file loads, blocking calls without timeouts. Give each finding's scale (rows, req/s, bytes) or mark it unknown — never invent benchmarks.

## Outside voice (cross-model, default-on)

After the four sections, a second reviewer on a **different model** reads the plan — explicitly NOT repeating the review: logical gaps and unstated assumptions that survived scrutiny; overcomplexity (a fundamentally simpler approach?); feasibility risks taken for granted; missing dependencies/sequencing; strategic miscalibration (right thing to build at all?). Read-only; severity per finding; ends with `Recommendation: <action> because <reason>` then exactly `VERDICT: CLEAN` or `VERDICT: FINDINGS`. Agreement is evidence, not approval; missing coverage is never counted as a clean review.

## Findings, decisions, outputs

**Finding format:** `[CRITICAL|INFORMATIONAL] (confidence: N/10) file:line — description`. Confidence 9–10 verified by reading code; 7–8 strong pattern; 5–6 show with a verify caveat; ≤4 suppress to appendix (a suspected catastrophic risk gets the code read first). **Pre-emit gate:** quote the exact motivating source line(s); if you can't, confidence caps at 4–5 — for ORM/decorator-generated symbols quote the meta-construct, not a grep miss. Credible catastrophic/one-way harm (data loss, security/privacy breach, broken invariants) always hard-blocks; bounded reversible bugs can ship with a recorded follow-up. "No issues found" only for a genuinely empty list.

**Decisions:** one question per independent choice (if the user can accept one while another stays pending, they are separate questions); 2–3 options incl. do-nothing, each with effort/risk/maintenance; recommendation tied to a named preference; exact prior approvals carry forward without re-asking; reopen only on concrete new evidence; STOP for each answer. Genuine deferrals: **A)** Add to TODOS **B)** Skip **C)** Build it now in this PR. Zero new TODOs is valid — never manufacture follow-ups.

**Required outputs:** coverage diagram (CODE PATHS | USER FLOWS columns; `[★★★/★★/★ TESTED]`, `[GAP]`, `[→E2E]`, `[→EVAL]` markers; `COVERAGE:` and `QUALITY:` footer lines) · **test plan artifact** on disk for downstream QA (affected routes, key interactions, edge cases, critical paths with value cards, tests to retire, pending decisions) · **NOT in scope** (each deferral + why) · **What already exists** (reuse vs rebuild) · **failure modes** per new path — no test AND no error handling AND silent → **critical gap** · **worktree parallelization** (dependency table + lanes, or "Sequential implementation, no parallelization opportunity") · **implementation tasks** (`- [ ] **T1 (P1, human: ~2h / CC: ~15min)** — <component> — <title>` with Surfaced by / Files / Verify; P1 blocks ship, P2 same branch, P3 TODO) · completion summary (scope-challenge result, reality rows, per-section counts, gaps, outside-voice status).

End with the verdict (e.g. "ENG CLEARED — ready to implement" or the blocking reasons) and a MANDATORY final line: exactly `NO UNRESOLVED DECISIONS`, or `**UNRESOLVED DECISIONS:**` with one bullet per open item.
