---
name: debug
description: "Read-only diagnostic pass: pins the root cause and returns an implementable fix list — makes NO code changes. Use when the user reports a bug, error, failing test, broken UI, or asks 'why is X not working'. Hand the fix list to /plan or /implement to actually apply it. Dispatches Explore for the investigation."
---

# Debug (diagnostics-only)

## Goal

Find the most likely root cause using evidence, then output a concrete fix plan that the user can apply later with `/implement`.

## Hard guardrails (must follow)

- Do **not** modify any code or files (no patches, no edits, no formatting-only changes).
- Do **not** stage/commit/push (if the user later applies fixes via **`/implement`**, push only per **push-cadence.md**).
- Do **not** run destructive commands or anything that writes to prod data.
- Do **not** leak secrets. If checking env vars, report **presence/missing only** — never print values.

## Docs router (read before suggesting fixes)

Before working, read the docs-router in `~/skills/_shared/plan-grounding.md` (§docs alignment) to load the relevant architecture/product docs. If the suspected fix touches a domain there, read the mapped docs *before* writing recommendations.

## Workflow

### 1) Capture evidence (minimum required)

Collect (from user message, logs, code reading, or local reproduction):

- **Repro steps**: URL/route, user/org context, role, feature area.
- **Expected vs actual**.
- **Failure evidence**:
  - Stack trace / error text
  - Browser console errors (if UI)
  - Network request + response (status + payload)
  - Server log snippet / route handler error (if API)
- **When it started**: “last known good” commit/PR/change if available.

If critical evidence is missing, ask only for the smallest missing piece needed to proceed.

### 2) Classify the failure (choose the narrowest diagnostic loop)

- **Build/TypeScript/Lint**: run `npm run build`. Stop and report the first actionable error chain.
- **Server/API 4xx/5xx**: identify the route handler and the failing callsite; inspect auth/org resolution and error handling.
- **Client/UI**: verify server/client boundary, routing, and layout rules; reproduce in a browser if static review is insufficient.
- **Data/DB**: verify the project's DB client choice (public vs privileged/service role), tenant/org scoping, row-level-security assumptions, and query shape — per the active project profile's `doc_paths` (DB/tenant map) and `migration_paths` stack.
- **Integration**: verify env var presence (names only), request headers/body shape, response payload, and compare with docs.

### 3) Diagnose with hypotheses (prove/disprove)

- Form **1–3** hypotheses.
- Gather confirming/refuting evidence quickly (read the smallest relevant code paths).
- Prefer pinpointing **one root cause** over listing many possible causes.

### 4) Optional browser reproduction (only when needed)

If the issue is UI/routing/auth-gated behaviour that static code review cannot prove:

- Follow **`/browse`** (`~/skills/browse/SKILL.md`) for headless browser reproduction; use **`/agent-browser`** when you specifically need the agent-browser CLI.
- Do not guess credentials or bypass auth.
- Record the exact URL(s) tested and observed behaviour.

### 5) Produce an implementable fix list (for `/implement`)

Output a numbered list. Each item must include:

- **File(s)**: exact paths
- **Change**: what to change (specific function/component/branch/condition)
- **Why**: link to evidence (stack frame, response field, failing invariant)
- **Verify**: how to confirm after implementation (commands + manual checks)
- **Rule risk** (when relevant): note if it may touch generic guardrails — fixed-canvas, colour tokens (see **`~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md`**), migrations — or any domain-specific invariant defined in the active project profile's `doc_paths` / `compliance_checks` (e.g. secret handling, tenant/mapping guardrails).

If confidence is not high, list the *next diagnostic step* (still read-only) that would increase certainty.

### 6) Add a plan-style actionable checklist

After the fix list, provide a checkbox checklist (same spirit as `/plan`) that can be executed directly in `/implement`.

- Use `- [ ]` items only.
- Keep it ordered by dependency (safest/foundational changes first).
- Make each item specific (file path + concrete action).
- Include at least one verification checkbox (`npm run build` and one manual repro check).

## Output template (use exactly)

### Repro + evidence
- **Status**: REPRODUCED / NOT REPRODUCED
- **Context**: <route/URL, user/org/role, env>
- **Expected**: <one line>
- **Actual**: <one line>
- **Evidence**:
  - <stack trace snippet / log line / network response summary>

### Root cause (most likely)
<1–3 sentences with direct evidence reference>

### Fix list (for /implement)
1. **<title>**
   - **Files**: `path/to/file.ts`, `path/to/other.tsx`
   - **Change**: <specific change>
   - **Why**: <evidence>
   - **Verify**: <e.g. npm run build; click X; expect Y>
2. **<title>**
   - **Files**: ...

### Actionable checklist (for /implement)
- [ ] <step 1: exact file + exact change>
- [ ] <step 2: exact file + exact change>
- [ ] Run `npm run build` and confirm no TypeScript/lint/build errors.
- [ ] Re-run the failing user flow and confirm expected behaviour.

### Confidence
- **Level**: HIGH / MEDIUM / LOW
- **Notes**: <what would raise confidence if not HIGH>
