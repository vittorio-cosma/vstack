---
name: ui-build
description: "UI build workflow for Next.js pages. Two modes: DESIGN (generates 4 standalone HTML prototypes, invoked by /design-shotgun after variant selection) and BUILD (implements approved design as Next.js code, invoked by /plan-design-review after design approval). Always asks questions before generating anything. Never one-shots code."
---

# UI Build

Two modes — detected automatically from context.

**DESIGN mode** is triggered when called from `/design-shotgun` (an `approved.json` exists from the current session). Generates 4 standalone HTML prototypes, each a different layout/typography/section-order treatment of the approved direction. User picks one before any Next.js code is written.

**BUILD mode** is triggered when called from `/plan-design-review` (design already approved and documented in a plan). Implements the chosen design as production Next.js code with shadcn/ui, GSAP, and the brand design system.

---

## Step 0: Detect Mode and Context

```bash
# Find the most recent approved design session for this project
SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)")
SLUG="${SLUG:-unknown}"
_APPROVED=$(find ~/.gstack/projects/$SLUG/designs/ -name "approved.json" -maxdepth 2 2>/dev/null | sort -r | head -1)
_APPROVED_AGE=""
if [ -n "$_APPROVED" ]; then
  _APPROVED_AGE=$(( $(date +%s) - $(stat -f %m "$_APPROVED" 2>/dev/null || echo 0) ))
  echo "APPROVED_DESIGN: $_APPROVED (age: ${_APPROVED_AGE}s)"
else
  echo "NO_APPROVED_DESIGN"
fi
echo "DESIGN_BRIEF: ${_DESIGN_BRIEF:-none}"
```

**Mode selection logic:**

- `$_DESIGN_BRIEF` is set → **DESIGN mode** (called directly from design-shotgun mid-session)
- `APPROVED_DESIGN` exists AND age < 7200 (2 hours) → **DESIGN mode** (design-shotgun just ran)
- Neither → **BUILD mode** (assume design was approved earlier, check for plan)
- If truly ambiguous, ask: "Are we choosing a design direction (I'll show you 4 HTML options) or building Next.js code from an already-approved design?"

---

## DESIGN MODE: 4 HTML Prototypes

### Step D1: Read the design brief and project design system

```bash
# Read what design-shotgun approved
cat "$_APPROVED" 2>/dev/null || echo "Brief: $_DESIGN_BRIEF"

# Read the project's authoritative design system
cat design-system/*/MASTER.md 2>/dev/null | head -100
```

### Step D2: Font choice (ALWAYS ask — colors are NOT a choice)

Query ui-ux-pro-max for font pairings suited to this brief:

```bash
python ~/skills/ui-ux-pro-max/scripts/search.py "<product type> <industry> <tone>" --domain typography
```

Then present the user with a side-by-side comparison:

> **Option A — Our design system fonts (always available):**
> - Display, body and mono fonts as listed in the project's `MASTER.md`
>
> **Option B — ui-ux-pro-max suggestions for this brief:**
> [paste tool output here]
>
> Which do you want for these prototypes? A / B / mix (tell me which roles to swap)?

**Colors are NOT a choice.** Use the brand tokens in the project's `MASTER.md`. Do not offer color alternatives.

**Logo is NOT a choice.** Use the logo files the project's `MASTER.md` names. Never typeset the logo as text.

### Step D3: Generate 4 complete standalone HTML files

The 4 options must vary on meaningful design axes — not just color shifts. Use these axes:

| Option | Layout | Visual weight | Hero treatment |
|--------|--------|---------------|----------------|
| A | Split-screen (50/50 text + photo) | Dense, information-rich | Photo-led |
| B | Centered, generous whitespace | Airy, editorial | Type-led (large headline) |
| C | Edge-to-edge sections, full bleed | Bold, graphic | Diagram-led |
| D | Asymmetric grid | Structured, systematic | Mixed (text + floating card) |

All 4 must share:
- Brand color tokens (no raw hex — use CSS custom properties defined in a `<style>` block)
- The real logo file, as named in the project's `MASTER.md` (adjust the relative path as needed)
- Brand facts copied from the project, never guessed
- Real copy (not lorem ipsum) — use actual service names, actual client quotes, actual steps
- Self-contained — no external dependencies except Google Fonts CDN link

Save to:

```bash
_OUT=~/.gstack/projects/$SLUG/designs/ui-build-$(date +%Y%m%d-%H%M)
mkdir -p "$_OUT"
# write option-a.html, option-b.html, option-c.html, option-d.html
open "$_OUT"/option-a.html "$_OUT"/option-b.html "$_OUT"/option-c.html "$_OUT"/option-d.html
```

Then ask:

> Four options are open in your browser. Which direction do you want to build? (A/B/C/D, or describe what to take from each)

Save the choice and any feedback to `$_OUT/approved.json`:

```json
{
  "chosen": "B",
  "feedback": "user's exact words",
  "font_choice": "design-system / suggested / mix",
  "timestamp": "..."
}
```

---

## BUILD MODE: Next.js Implementation

Only enter this mode after a design direction has been approved.

### Step B1: Verify there is an approved design

```bash
cat "$_APPROVED" 2>/dev/null || \
  find ~/.gstack/projects/$SLUG/designs/ -name "approved.json" -maxdepth 3 2>/dev/null | sort -r | head -1 | xargs cat 2>/dev/null
```

If no approved design exists, stop and say: "No approved design found. Run `/design-shotgun` first to choose a direction, then come back here to build it."

Also read the current state of the codebase:

```bash
cat design-system/*/MASTER.md 2>/dev/null
ls app/ components/ public/brand/ 2>/dev/null
```

### Step B2: Present a build plan and ask before writing

Before touching any file, present a complete build plan:

> Based on the approved design (Option [X]):
>
> Files I'll create or modify:
> - [list each file and what changes]
>
> Design decisions I'll apply:
> - [typography: chosen fonts]
> - [layout: the specific approach from the chosen HTML prototype]
> - [sections: order and structure]
>
> Assumptions:
> - [anything unclear I'm inferring]
>
> Ready to proceed? Or change anything?

Do NOT start writing until the user confirms.

### Step B3: Build with the following guardrails in order

**1. shadcn/ui for interactive elements**

Use pre-built components. Never raw `<div>` soup for buttons, cards, or navigation.

Check which components are already installed:
```bash
ls components/ui/ 2>/dev/null
```

Add missing ones:
```bash
npx shadcn@latest add button card badge separator navigation-menu
```

**2. Brand tokens — no raw hex anywhere in component files**

Every color must come from a CSS custom property. Map to shadcn CSS variables in `globals.css` if needed.

**3. Images via next/image only**

All images use `<Image>` with proper `alt`, and either explicit `width`/`height` or `fill` + `sizes`. Logo always from `public/brand/`. Never hardcode pixel dimensions for logo — use the file's natural proportions.

**4. Mobile-first layout**

Every section must render correctly at 375px. Add breakpoints after, not before, the mobile layout is right.

**5. UX check before adding any animation**

```bash
python ~/skills/ui-ux-pro-max/scripts/search.py "accessibility contrast touch targets keyboard focus" --domain ux
```

Fix all Priority 1 and Priority 2 issues before proceeding to Step 6.

**6. GSAP animations — only after layout passes UX check**

Rules that are non-negotiable:
- `useGSAP()` from `@gsap/react` — never `useEffect` for GSAP
- `gsap.matchMedia()` with `prefers-reduced-motion: no-preference` guard — always
- `once: true` on every ScrollTrigger entrance — never re-animate on scroll back
- Approved eases: `power2.out` (standard), `power3.out` (stronger). Never `elastic`, `bounce`, or `back`
- Duration limits: 900ms max (hero), 700ms standard reveals, 200ms micro-interactions

Animate only what the project's `MASTER.md` approves; with no list there, limit it to the hero entrance and section reveals.

### Step B4: Verify all three gates

```bash
npm run build && npm test && npm run lint
```

All three must be green before reporting the build as done.

---

## Brand constants (locked — never offer as choices)

Read them from the project's `design-system/*/MASTER.md`: colour tokens, dark surfaces, logo files for
dark and light backgrounds, brand facts, and any names that must stay off public pages. If the project
has no `MASTER.md`, run `/design-shotgun` first. Never hardcode URLs that the project keeps in env vars.
