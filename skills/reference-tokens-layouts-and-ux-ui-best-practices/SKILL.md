---
name: reference-tokens-layouts-and-ux-ui-best-practices
description: "Routes to the project's UI/UX, colour, token, theme, and layout rules (product app vs www). Use when the user — or a UI workflow — asks about the design system, design tokens, layout law, theming, or UI guidelines: a reference lookup before building or reviewing a surface. Read-only pointer."
---

# Reference — tokens, layouts, and UI/UX best practices

## Goal

Load the **minimum** set of internal sources so styling, layout, and copy-level UI work matches the **active project's design law** — without rereading the entire design doc on every unrelated task.

> **Repo-agnostic note:** the specific docs, paths, and token modules named below are the **example-monorepo profile's** design system (a `apps/app` + `apps/www` monorepo). Substitute the **active project profile's** design `doc_paths` — e.g. example-saas routes to **`docs/design/`** (`design-principles.md` → `design-tokens.md` → `screen-templates.md`), tokens via its `--color-*` CSS vars, and enforces them with `npm run lint:design`. Keep the *reading discipline* (skim global law → scoped section reads → token source), swap the *sources*.

## When to apply

- User invokes **`/reference-tokens-layouts-and-UX-UI-best-practices`** (slash name is convention; matching natural language is enough).
- Task touches **product UI** (`apps/app`), **marketing** (`apps/www`), **tokens**, **Tailwind class choices**, **cascade / WizardLayout / dashboards**, or **user-visible patterns** (chips, callouts, tables).

## Instructions

1. **Always skim global law first** (short): `.cursorrules` **§1** bullets for *Styling, Layouts & Components* and *UI/UX Best Practices*, plus **§2** (*Styling:* Tailwind only; colours via `lib/ui-tokens.ts`; no `<form>`).
2. **Normative product UI (apps/app)** — read the sections that match the task; do not read the whole file unless the task is broad:
   - **`docs/product/ui-ux-guidelines.md`** — **§1** (*Product voice (tone of voice)*, plain English, setup copy) for **user-visible strings**; **§2–§6** are implementation law (tokens, layout, components, chips, motifs). **§7** is a **review lens only**; it must not override §2–§6.
   - For **domain-specific** pane layout, scroll ownership, or hub list behaviour, use the **§3** / cascade subsections this doc points to.
3. **Broader UX patterns + www** — read as needed:
   - **`docs/product/website_UI_best_practices.md`** for general UI/UX best practices and **marketing / `apps/www`** guardrails (keep product dashboard rules separate unless the task is explicitly www).
4. **Tokens and themes (code)**:
   - **Canonical token definitions:** `packages/ui-tokens/ui-tokens.ts` (and `packages/ui-tokens/index.ts` if re-exporting).
   - **App import path:** `apps/app/lib/ui-tokens.ts` re-exports the `ui-tokens` package — prefer imports consistent with surrounding files.
   - **Do not** hardcode palette hex/rgb or raw `bg-zinc-*` / `text-slate-*` for product chrome where a token exists; **validate** and **implement** skills already flag this.
5. **If the change is marketing-only (`apps/www`)** — read **`apps/www/DESIGN.md`** when layout/hero/chat is in scope, then `website_UI_best_practices.md`; for **who the product is for** and **MVP ICP** alignment, skim **`docs/product/minimum-viable-segment.md`** so messaging matches the canonical segment. Avoid applying **product-only** cascade/single-bubble rules to www unless a task explicitly bridges both (see `.cursorrules` and `master-state` www-only notes).
6. **Recent product decisions** — when behaviour seems undocumented in the guidelines, check **`docs/architecture/master-state.md`** `## 4. Decisions & Preferences` for dated UI/token bullets.
7. **Optional tooling** — when adding new token keys or exceptions, check **`apps/app/scripts/check-token-usage.mjs`** (and related scripts) so CI allowlists stay accurate.

## Quick map (what to open)

| Need | Primary read |
|------|----------------|
| Voice, in-app copy, tone (non-technical default) | `docs/product/ui-ux-guidelines.md` §1 (incl. §1.1 Product voice) |
| Colours, semantic tokens, buttons, badges, sidebar | `packages/ui-tokens/ui-tokens.ts` + `docs/product/ui-ux-guidelines.md` §2 |
| Inverse LeftPanel info callouts (not main canvas) | `motif.callout.infoOnInverseSidebar` + `motif.body.onCallout` (see `ui-ux-guidelines.md` §2) |
| Layout law (fixed canvas, cascade, `min-h-0`, gutters) | `docs/product/ui-ux-guidelines.md` §3 |
| Components, tables, density | `docs/product/ui-ux-guidelines.md` §4–§6 |
| PR / design review checklist | `docs/product/ui-ux-guidelines.md` §7.13 (non-overriding) |
| General UX / www | `docs/product/website_UI_best_practices.md` |
| www layout, hero, tokens | `apps/www/DESIGN.md` |
| Global stack constraints | `.cursorrules` §2 |

## After reading

Proceed with the user’s task using tokens and patterns from these sources. For risky UI, follow **`/validate`** (or browser verification per `~/skills/validate/SKILL.md`) when static review is insufficient.
