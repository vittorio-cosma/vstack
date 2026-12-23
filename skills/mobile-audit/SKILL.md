---
name: mobile-audit
description: "Mobile-experience audit of the front-end: static anti-pattern scan + live mobile-viewport browser pass + mobile perf + a11y, fanned out one agent per route. Use when the user runs /mobile-audit, after a design review (plan-design-review / live /browse pass), or as the Phase 4 tail mobile lens on ui_scope/www_scope."
argument-hint: "[route path, or 'all' — default 'all']"
---

# Mobile audit (front-end mobile-experience lens)

## Goal

Prove the front-end works on a real phone — not just a narrowed desktop window. Catch mobile
regressions (overflow, broken tab bar, sub-44px tap targets, hover-only critical paths, mobile
LCP/CLS/INP) **before merge**, on every UI/www change. This is the dedicated mobile counterpart to
`/browse` (generic responsive glance) and `/qa` (severity bug hunt); it goes deeper on the mobile
contract specifically.

**Normative mobile rules this skill enforces** (read the relevant one, do not preload all):
- The active **project profile** (`<cwd>/.claude/project-profile.md` else
  `~/skills/_shared/project-profile.default.md`; schema `~/skills/_shared/project-profile.md`)
  supplies the project's `code_paths` (route/UI globs, UI-token module) and `doc_paths`
  (mobile/UX and shell/layout specs). Read the mobile-relevant `doc_paths` for the project's own
  touch-target / responsive law, mobile redirect + drawer + bottom-tab-bar contract, and mobile
  token keys — then apply the generic passes below against them.
- *(Example — the example-monorepo profile: `docs/product/ui-ux-guidelines.md` §7.7 touch targets + §3 layout
  law; `docs/product/shell-redesign-ai-native.md` `<768px → /chat` redirect, hamburger drawer,
  bottom tab bar; mobile token keys `layout.appRouteSlot`, `layout.appTopBar`/`layout.topBarRow`,
  `layout.mobileNavTab*`, `layout.topBarControlTarget`. See
  `~/skills/_shared/project-profile.example-monorepo.md`.)*

Read-only by default. **No code edits unless the user says "self-heal"** — matches `/validate`.

## When to use

- **Standalone:** `/mobile-audit [route|all]` any time you want a mobile pass on the current branch.
- **After a design review:** run immediately after `/plan-design-review` (plan-time critique) or a
  live `/browse` visual pass — the design review decides *what* it should look like; this verifies
  the rendered result holds up on mobile.
- **Autonomously in the loop:** the Phase 4 pipeline tail runs this on `ui_scope` OR `www_scope`,
  sequenced right after `/browse`. See `~/skills/_shared/workflow-harness.md` Phase 4.

## Instructions

### 1. Route discovery + per-route fan-out

- Enumerate audit targets from the active profile's `code_paths`:
  - **App / UI (`ui_scope`):** the profile's app-route glob (e.g. `**/page.tsx` under the UI globs) —
    prioritise split-screen + shell-heavy routes and any routes that own the mobile nav contract.
  - **WWW (`www_scope`):** the profile's marketing-route glob — home, pricing, marketing routes.
  - When invoked with a specific route argument, scope to that route only.
  - In the Phase 4 tail, scope to routes whose files appear in the branch diff first; add the shell
    routes that own the mobile nav contract.
- **Fan out one parallel sub-agent per significant route** (the `/teams` answer). Use the Agent tool
  in a single parallel block (cap ~6–8 concurrent). Each sub-agent runs passes 2–5 **for its route
  only** and returns structured findings `{ route, findings: [{ tag, severity, file_line, note }] }`.
  The lead synthesises one numbered report — never interleave raw sub-agent output. Reuse the
  parallel-fan-out conventions in `~/skills/teams/SKILL.md` (file ownership, no clobber).
- **Server gating:** the live passes (3 + 4) need a running dev/preview server. If none is
  available, those passes degrade to **static-only** and each finding section says
  `live pass skipped — no server` (never block, never guess credentials).

### 2. Static anti-pattern scan (no server needed — always runs)

For each target `.tsx`, flag layout-token usage from the project's UI-token module (the profile's
`code_paths` UI-token module — e.g. `layout.*` keys) and cite `file:line`:

- **Layout / overflow:** fixed `px` or `w-[…]` widths with no responsive (`sm:`/`md:`) variant;
  `min-w` / wide flex rows that overflow at 375px; split-screen panes (`w-[55%]` / `w-[45%]`) that
  **do not collapse below `md`** (split layouts must stack or switch to a single pane on mobile).
- **Touch targets:** interactive elements smaller than ~44px; header controls missing the project's
  tap-target token (per the profile's UX docs); dense icon rows with no tap spacing.
- **Hover-only critical paths:** `hover:`-gated actions with **no** focus/tap/`active:` fallback on
  a primary flow (per the profile's "no hover-only critical paths" rule).
- **Shell contract:** route slot missing `max-md` bottom padding / `safe-area-inset-bottom`
  (content hidden behind the fixed tab bar); content not offset from the hamburger; use of a
  desktop sidebar-nav token on the main-canvas tab bar instead of the project's mobile-nav-tab
  tokens — the exact token/class names come from the profile's `doc_paths` shell/mobile spec.
- **Tokens, not hardcodes:** hardcoded colours/spacing where a token exists in the project's
  UI-token module (consistency with the rest of the audit + house rule).

### 3. Live mobile-viewport pass (when a server is available)

Drive **`/browse`** (self-contained — `~/skills/browse/SKILL.md`; fall back to
**`/agent-browser`** for auth-gated, file-upload, or complex-interaction flows). Reuse browse's
responsive verification — do not reinvent it. Per route, at **375×812** and **390×844**:

- Screenshot; detect **horizontal overflow** and **off-canvas** content.
- Tap-target overlaps / under-sized hit areas at real DPR.
- Mobile nav: hamburger drawer opens and is nav-only; bottom tab bar renders one row, no wrap.
- **Redirect contract:** verify the project's mobile/desktop landing-redirect rule from the profile's
  `doc_paths` shell/mobile spec (e.g. loading `/` below the mobile breakpoint lands on the mobile
  entry route; at/above it lands on the desktop entry route). Skip if the profile defines no such rule.
- Save screenshot paths in the report for each route.

### 4. Mobile performance

Reuse **`/benchmark`** at a **throttled mobile profile**: mobile Core Web Vitals (**LCP / CLS /
INP**) + bundle / image weight for the audited routes. Report regressions vs baseline. If benchmark
infra or a baseline isn't available, record `perf skipped — no benchmark baseline` and continue.

### 5. Mobile accessibility

- No `user-scalable=no` / `maximum-scale=1` (zoom must work); body text not below ~16px on mobile.
- Contrast holds at small sizes (token colours on mobile surfaces).
- Focus order is sane with the hamburger drawer / tab bar open; focus is trapped in the drawer
  while open and restored on close.

### 6. Red-team report + self-heal closeout (output)

Produce a **numbered list grouped by route**, brutal and direct. Each finding:
`[layout|touch|perf|a11y] (severity) file:line — issue`. Do not praise. Then end with the red-team
report + self-heal closeout per **`~/skills/_shared/red-team-closeout.md`** (`### REGRESSION!` +
`### Permission to self-heal`, top 1–3 fixes, regressions prioritised, in-loop pre-grant rule). Keep
the per-route findings above inline.

## Output template

### Scope
- **Routes audited**: <list> · **Server**: RUNNING / NONE (live passes skipped)
- **Viewports**: 375×812, 390×844

### Static scan
- **Status**: PASS / ISSUES
- **Notes**: <key anti-patterns with file:line>

### Live mobile pass
- **Status**: RUN / SKIPPED (reason)
- **Notes**: <overflow / tab bar / redirect findings; screenshot paths>

### Mobile performance
- **Status**: RUN / SKIPPED (reason)
- **Notes**: <LCP / CLS / INP vs baseline; bundle/image weight>

### Mobile accessibility
- **Status**: PASS / ISSUES
- **Notes**: <zoom / contrast / focus order>

### Mobile red-team report + self-heal closeout
Per-route findings inline (`1. [tag] (severity) file:line — <issue>` grouped by route), then the
red-team report + self-heal closeout per **`~/skills/_shared/red-team-closeout.md`** — the
**`### REGRESSION!`** section (state any mobile regression clearly) and the
**`### Permission to self-heal`** closeout (self-heal applies fixes regressions-first, then re-runs
`npm run build` and re-audits the affected routes; follow the in-loop pre-grant rule).
