---
name: study
description: "Senior-architect codebase deep-dive on a specific feature or bug before /plan: maps the files, dependencies, data flow, and architecture fit. Use when the user — or a planning step — needs to understand how something works before changing it. Read-only; feeds its findings into /plan. Dispatches Explore / general-purpose."
---

# Study (current state analysis)

## Goal

Before planning implementation, deeply understand how the relevant part of the codebase works today.

## Instructions

When the user asks for `/study`, they must also provide a **specific task/feature/bug**. Then:

0. **Project state** — scoped read **`master-state.md` §3–§4** (repo root; legacy fallback `docs/architecture/master-state.md`) per **`~/skills/_shared/project-state.md`**; scan **`TODOS.md`** only when the topic is a deferred backlog item.
0b. **Doc router (when domain is unclear)** — skim **`~/skills/_shared/plan-grounding.md`** for which `docs/` files to read (and **Do not read** exclusions) before deep code discovery (do not duplicate that router in output).

1. **Code discovery**
   - Locate and read the key related code: pages, client page content components, shared components, server routes, `lib/` modules, and any relevant migrations.
2. **Dependency tracing**
   - Identify what the discovered code touches:
     - Where it is imported/used.
     - What API routes and `lib/` modules it depends on.
     - How data flows from server → client → UI state.
   - If changing a layout/component, enumerate all pages/routes that use it.
3. **Architecture alignment**
   - Cross-check findings against the **active project profile's `doc_paths` + `domain_scopes`** (discovered via **`~/skills/_shared/plan-grounding.md`** — `<repo>/.claude/project-profile.md`, else the default profile). Typical docs to cross-check, when the profile lists them:
     - The **architecture doc**, including its identity and tenancy vocabulary. Use the project's own nouns.
     - The **DB / tenant map** when the topic involves schema, migrations, RLS or retention: cite the correct key types and table roles.
     - **Page or feature specs** when the topic is a specific page.
     - **UI guidelines** and design tokens. Scoped route: `~/skills/reference-tokens-layouts-and-ux-ui-best-practices/SKILL.md` (follow its reading order instead of loading every guideline).
     - **Product segment and roadmap** docs when the topic is who the product is for.
     - **Compliance and connector** docs when a `domain_scope` fires or an external API is involved.
   - Call out which existing primitives/patterns should be reused (e.g. shared layout components, tokenised colours).
4. **Discovery report**
   - Output a concise report:
     - Exactly which files are involved.
     - How the logic currently works (high level, factual).
     - Immediate blockers / missing props / tech debt noticed.
     - Clarifying questions only if they are genuinely needed before `/plan`.
5. **Clarifying-question quality bar (when questions are needed)**
   - If there are no important clarifications, skip the questions section entirely.
   - Write each question in plain, non-technical language (follow the `/explain` style).
   - For each question, provide:
     - clear alternatives,
     - a brief explanation of the practical difference,
     - a recommended choice based on relevant project guidelines/docs.
   - Keep it brief, clear, and decision-oriented.

## Output template

### Current State Analysis

- **Scope (what you asked)**: <1 line>
- **Files involved**:
  - <path> — <why it matters>
  - <path> — <why it matters>
- **How it works today**:
  - <bullet>
  - <bullet>
- **Dependencies & data flow**:
  - <bullet>
- **Architecture/UI alignment notes**:
  - <bullet>
- **Blockers / risks / tech debt**:
  - <bullet>

### Recommended reads for `/plan` (max 5)
- `<path>` — <why>
- (from **plan-grounding.md** domain router only; do not list files you did not justify)

### Clarifying questions (before /plan) [only if needed]
1. <plain-language question>
   - Options: <A> | <B> [| <C>]
   - Difference: <brief practical difference in plain language>
   - Recommended: <best option> — <why, based on relevant guideline(s)>

